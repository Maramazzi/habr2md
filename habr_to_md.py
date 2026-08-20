#!/usr/bin/env python3
"""
Скрипт для сохранения статьи с Хабра (habr.com) в Markdown-файл.

Использование:
    python3 habr_to_md.py <URL_СТАТЬИ> [--output <ИМЯ_ФАЙЛА.md>] [--dir <ПАПКА>] [-o]

Пример:
    python3 habr_to_md.py https://habr.com/ru/articles/123456/
    python3 habr_to_md.py https://habr.com/ru/articles/123456/ --output my_article.md
    python3 habr_to_md.py https://habr.com/ru/articles/123456/ -o
"""

import argparse
import json
import os
import re
import sys
from datetime import datetime
from typing import TypedDict
from urllib.parse import urljoin, urlparse

try:
    import html2text
    import requests
    from bs4 import BeautifulSoup
except ImportError as e:
    print(f"[ОШИБКА] Не установлена зависимость: {e.name}")
    print("Установите зависимости: pip install requests beautifulsoup4 html2text")
    sys.exit(1)


# ─────────────────────────── Настройки ───────────────────────────

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
}

DEFAULT_OBSIDIAN_DIR = "~/Documents/obsi_vault/habr"


class Article(TypedDict):
    url: str
    title: str
    author: str
    published: str
    hubs: list[str]
    tags: list[str]
    body_html: str


class ArticleParseError(ValueError):
    """Страница не содержит распознаваемую статью."""


class CliArgs(argparse.Namespace):
    url: str = ""
    output: str | None = None
    dir: str = "."
    obsidian: bool = False


# ─────────────────── Вспомогательные функции ─────────────────────


def validate_url(url: str) -> bool:
    """Проверяет, что URL использует HTTP(S) и ведёт на домен Habr."""
    try:
        parsed = urlparse(url)
        hostname = (parsed.hostname or "").lower().rstrip(".")
        _ = parsed.port
    except ValueError:
        return False

    return (
        parsed.scheme in ("http", "https")
        and (hostname == "habr.com" or hostname.endswith(".habr.com"))
        and not parsed.username
        and not parsed.password
    )


def unique_strings(values: list[str]) -> list[str]:
    """Удаляет пустые строки и дубликаты без изменения порядка."""
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        normalized = value.strip()
        key = normalized.casefold()
        if normalized and key not in seen:
            seen.add(key)
            result.append(normalized)
    return result


def yaml_quote(value: str) -> str:
    """Возвращает строку в JSON-кавычках, совместимых с YAML."""
    return json.dumps(value, ensure_ascii=False)


def slugify(text: str, max_len: int = 80) -> str:
    """Превращает строку в безопасное имя файла."""
    text = text.strip().lower()
    # Оставляем кириллицу, латиницу, цифры
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text)
    text = re.sub(r"-{2,}", "-", text).strip("-")
    text = text[:max_len].rstrip("-")
    return text or "habr-article"


def normalize_filename(filename: str) -> str:
    """Проверяет пользовательское имя и добавляет расширение `.md`."""
    filename = filename.strip()
    if (
        not filename
        or filename in {".", ".."}
        or "/" in filename
        or "\\" in filename
        or "\0" in filename
    ):
        raise ValueError("--output должен содержать только имя файла, без пути")
    return filename if filename.lower().endswith(".md") else f"{filename}.md"


def fetch_page(url: str) -> str:
    """Скачивает HTML страницы."""
    print(f"[*] Загружаю страницу: {url}")
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    return resp.text


# ─────────────────────── Парсинг статьи ─────────────────────────


def parse_article(html: str, url: str) -> Article:
    """
    Извлекает из HTML:
      - title, author, published, hubs, tags
      - body_html  (HTML-содержимое статьи)
    """
    soup = BeautifulSoup(html, "html.parser")

    # ── Заголовок ──
    title_tag = (
        soup.select_one("h1 .tm-title__text")
        or soup.select_one("h1.tm-title__text")
        or soup.select_one("h1.tm-article-snippet__title_h1")
        or soup.select_one("h1")
    )
    title = title_tag.get_text(" ", strip=True) if title_tag else "Без названия"

    # ── Автор ──
    author_tag = soup.select_one("a.tm-user-info__username") or soup.select_one(
        "span.tm-user-info__user"
    )
    author = author_tag.get_text(" ", strip=True) if author_tag else "—"

    # ── Дата публикации ──
    time_tag = soup.select_one("time")
    if time_tag and time_tag.get("datetime"):
        published = str(time_tag["datetime"])
    elif time_tag:
        published = time_tag.get_text(" ", strip=True)
    else:
        published = "—"

    # ── Хабы ──
    hub_links = soup.select(
        "a.tm-publication-hub__link, a.tm-article-snippet__hubs-item-link"
    )
    hubs: list[str] = []
    for link in hub_links:
        name = link.select_one("span:not(.tm-article-snippet__profiled-hub)")
        hubs.append((name or link).get_text(" ", strip=True))
    hubs = unique_strings(hubs)

    # ── Теги ──
    tag_links = soup.select("li.tm-tags-list__item a, a.tm-tags-list__link")
    tags = unique_strings([tag.get_text(" ", strip=True) for tag in tag_links])
    if not tags:
        keywords = soup.select_one('meta[name="keywords"]')
        content = keywords.get("content") if keywords else None
        if isinstance(content, str):
            tags = unique_strings(content.split(","))

    # ── Тело статьи (HTML) ──
    body = (
        soup.select_one("div.tm-article-body")
        or soup.select_one("div.article-formatted-body")
        or soup.select_one("div#post-content-body")
    )
    if body is None:
        body = soup.select_one("article")
    if body is None:
        raise ArticleParseError("не удалось найти тело статьи")

    # Служебные элементы Habr не относятся к содержимому и создают пустые ссылки.
    for element in body.select(".code-explainer, script, style, noscript"):
        element.decompose()

    # Сохраняем рабочими относительные ссылки и лениво загружаемые изображения.
    for element in body.select("[href]"):
        href = element.get("href")
        if isinstance(href, str):
            element["href"] = urljoin(url, href)
    for image in body.select("img"):
        src = image.get("src") or image.get("data-src")
        if isinstance(src, str):
            image["src"] = urljoin(url, src)

    return Article(
        url=url,
        title=title,
        author=author,
        published=published,
        hubs=hubs,
        tags=tags,
        body_html=str(body),
    )


# ───────────────────── Конвертация в Markdown ────────────────────


def html_to_markdown(body_html: str) -> str:
    """Конвертирует HTML тела статьи в Markdown."""
    converter = html2text.HTML2Text()
    converter.body_width = 0  # не переносить строки
    converter.protect_links = True
    converter.wrap_links = False
    converter.unicode_snob = True  # юникод вместо HTML-entities
    converter.skip_internal_links = False
    converter.inline_links = True
    converter.images_as_html = False
    converter.default_image_alt = "image"
    return converter.handle(body_html).strip()


def build_markdown(article: Article) -> str:
    """Собирает итоговый .md-файл с мета-шапкой и телом."""
    lines: list[str] = []

    # YAML front matter (удобно для Obsidian / Jekyll).
    lines.append("---")
    lines.append(f"title: {yaml_quote(article['title'])}")
    lines.append(f"author: {yaml_quote(article['author'])}")
    lines.append(f"published: {yaml_quote(article['published'])}")
    if article["hubs"]:
        lines.append("hubs:")
        for hub in article["hubs"]:
            lines.append(f"  - {yaml_quote(hub)}")

    tags = unique_strings(["habr", *article["tags"]])
    lines.append("tags:")
    for tag in tags:
        lines.append(f"  - {yaml_quote(tag)}")
    lines.append(f"source: {yaml_quote(article['url'])}")
    saved = datetime.now().astimezone().isoformat(timespec="seconds")
    lines.append(f"saved: {yaml_quote(saved)}")
    lines.append("---")
    lines.append("")

    # Заголовок
    lines.append(f"# {article['title']}")
    lines.append("")
    lines.append(f"> **Автор:** {article['author']}  ")
    lines.append(f"> **Дата:** {article['published']}  ")
    lines.append(f"> **Источник:** <{article['url']}>")
    lines.append("")

    if article["hubs"]:
        lines.append(f"**Хабы:** {', '.join(article['hubs'])}  ")
    if article["tags"]:
        lines.append(f"**Теги:** {', '.join(article['tags'])}")
    lines.append("")
    lines.append("---")
    lines.append("")

    # Тело
    body_md = html_to_markdown(article["body_html"])
    lines.append(body_md)

    return "\n".join(lines) + "\n"


# ─────────────────────── Сохранение файла ────────────────────────


def save_markdown(content: str, filepath: str) -> None:
    """Записывает строку в файл."""
    os.makedirs(os.path.dirname(filepath) or ".", exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as f:
        _ = f.write(content)
    print(f"[✓] Статья сохранена: {filepath}")


# ───────────────────────────── CLI ───────────────────────────────


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Сохраняет статью с Хабра в Markdown-файл."
    )
    _ = parser.add_argument("url", help="URL статьи на habr.com")
    _ = parser.add_argument(
        "--output",
        help="Имя выходного .md файла (по умолчанию генерируется из заголовка)",
        default=None,
    )
    _ = parser.add_argument(
        "-d",
        "--dir",
        help="Папка для сохранения (по умолчанию — текущая)",
        default=".",
    )
    _ = parser.add_argument(
        "-o",
        "--obsidian",
        help="Сохранить в ~/Documents/obsi_vault/habr",
        action="store_true",
    )
    args = parser.parse_args(namespace=CliArgs())

    # Валидация URL
    if not validate_url(args.url):
        print("[ОШИБКА] URL должен вести на habr.com", file=sys.stderr)
        return 2

    custom_filename: str | None = None
    if args.output is not None:
        try:
            custom_filename = normalize_filename(args.output)
        except ValueError as error:
            print(f"[ОШИБКА] {error}", file=sys.stderr)
            return 2

    # Загрузка и парсинг
    try:
        html = fetch_page(args.url)
    except requests.exceptions.RequestException as error:
        print(f"[ОШИБКА] Не удалось загрузить страницу: {error}", file=sys.stderr)
        return 1

    try:
        article = parse_article(html, args.url)
    except ArticleParseError as error:
        print(f"[ОШИБКА] Не удалось разобрать страницу: {error}", file=sys.stderr)
        return 1
    markdown = build_markdown(article)

    filename = custom_filename or f"{slugify(article['title'])}.md"

    target_dir = args.dir
    if args.obsidian:
        obsidian_dir = os.environ.get("OBSIDIAN_DIR", DEFAULT_OBSIDIAN_DIR)
        target_dir = os.path.expanduser(obsidian_dir)

    filepath = os.path.join(target_dir, filename)
    try:
        save_markdown(markdown, filepath)
    except OSError as error:
        print(f"[ОШИБКА] Не удалось сохранить файл: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
