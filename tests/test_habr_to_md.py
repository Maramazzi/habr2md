import unittest
from typing import ClassVar

from habr_to_md import (
    Article,
    ArticleParseError,
    build_markdown,
    html_to_markdown,
    normalize_filename,
    parse_article,
    slugify,
    validate_url,
)


class UrlValidationTests(unittest.TestCase):
    def test_accepts_habr_hosts(self) -> None:
        self.assertTrue(validate_url("https://habr.com/ru/articles/123/"))
        self.assertTrue(validate_url("http://m.habr.com/article/123"))

    def test_rejects_lookalike_and_malformed_hosts(self) -> None:
        invalid_urls = (
            "https://evilhabr.com/article/123",
            "https://habr.com.evil.example/article/123",
            "https://user@habr.com/article/123",
            "ftp://habr.com/article/123",
            "https://habr.com:invalid/article/123",
        )
        for url in invalid_urls:
            with self.subTest(url=url):
                self.assertFalse(validate_url(url))


class FilenameTests(unittest.TestCase):
    def test_slugify_does_not_leave_trailing_separator(self) -> None:
        self.assertEqual(slugify("Очень длинный заголовок статьи", 6), "очень")
        self.assertEqual(slugify("!!!"), "habr-article")

    def test_normalizes_markdown_extension(self) -> None:
        self.assertEqual(normalize_filename("article"), "article.md")
        self.assertEqual(normalize_filename("article.MD"), "article.MD")

    def test_rejects_paths_as_output_names(self) -> None:
        for filename in ("", "../article", "folder/article.md", "folder\\article.md"):
            with self.subTest(filename=filename), self.assertRaises(ValueError):
                _ = normalize_filename(filename)


class ArticleParsingTests(unittest.TestCase):
    HTML: ClassVar[str] = """
    <html>
      <head><meta name="keywords" content="Python, Парсинг, python"></head>
      <body>
        <h1 class="tm-title__text">Тестовая статья</h1>
        <a class="tm-user-info__username">author</a>
        <time datetime="2026-08-21T10:00:00+03:00"></time>
        <a class="tm-publication-hub__link" href="/ru/hubs/python/">
          <span>Python</span>
          <span class="tm-article-snippet__profiled-hub">*</span>
        </a>
        <div class="tm-article-body">
          <p><a href="/ru/articles/42/">Ссылка</a></p>
          <img data-src="//habrastorage.org/image.png" alt="Схема">
          <div class="code-explainer">
            <a href="https://sourcecraft.dev/"><img></a>
          </div>
        </div>
      </body>
    </html>
    """

    def test_extracts_and_cleans_current_habr_markup(self) -> None:
        article = parse_article(self.HTML, "https://habr.com/ru/articles/1/")

        self.assertEqual(article["title"], "Тестовая статья")
        self.assertEqual(article["author"], "author")
        self.assertEqual(article["hubs"], ["Python"])
        self.assertEqual(article["tags"], ["Python", "Парсинг"])
        self.assertNotIn("sourcecraft.dev", article["body_html"])
        self.assertIn("https://habr.com/ru/articles/42/", article["body_html"])
        self.assertIn("https://habrastorage.org/image.png", article["body_html"])

        markdown = html_to_markdown(article["body_html"])
        self.assertIn("[Ссылка](<https://habr.com/ru/articles/42/>)", markdown)
        self.assertIn("![Схема](https://habrastorage.org/image.png)", markdown)
        self.assertNotIn("[](", markdown)

    def test_rejects_non_article_pages(self) -> None:
        with self.assertRaises(ArticleParseError):
            _ = parse_article("<html><h1>Ошибка</h1></html>", "https://habr.com/")


class MarkdownBuildingTests(unittest.TestCase):
    def test_front_matter_is_safe_and_uses_yaml_lists(self) -> None:
        article = Article(
            url="https://habr.com/ru/articles/1/",
            title='Заголовок: "пример"\nстрока',
            author='Автор "A"',
            published="2026-08-21T10:00:00+03:00",
            hubs=["C, C++", "Разработка: web"],
            tags=["Python", "python", 'tag "quoted"'],
            body_html="<p>Текст</p>",
        )

        markdown = build_markdown(article)

        self.assertIn('title: "Заголовок: \\"пример\\"\\nстрока"', markdown)
        self.assertIn('author: "Автор \\"A\\""', markdown)
        self.assertIn('  - "C, C++"', markdown)
        self.assertIn('  - "Разработка: web"', markdown)
        self.assertEqual(markdown.count('  - "Python"'), 1)
        self.assertIn('  - "tag \\"quoted\\""', markdown)
        self.assertIn("\n# Заголовок: \"пример\"\nстрока\n", markdown)


if __name__ == "__main__":
    _ = unittest.main()
