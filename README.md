# habr-saver

## Русский
CLI-инструменты для сохранения статей с Хабра (habr.com) в Markdown.

### Возможности
- Сохраняет статью Хабра в `.md`
- YAML front matter (title, author, published, hubs, tags, source, saved)
- Всегда добавляет `habr` в `tags`
- Автоматическое имя файла по заголовку статьи
- Можно указать имя файла и папку назначения
- Удаляет служебные элементы интерфейса Habr из результата
- Преобразует относительные ссылки и изображения в абсолютные

### Требования
- Python 3
- `pip` и `venv` (обёртка создаёт локальный `.venv` при первом запуске)

### Быстрый старт (без установки)
```bash
./save_habr.sh https://habr.com/ru/articles/123456/
```

Сохранение с именем и папкой:
```bash
./save_habr.sh https://habr.com/ru/articles/123456/ my_article.md downloads
```

Сохранение в Obsidian vault:
```bash
./save_habr.sh -o https://habr.com/ru/articles/123456/
./save_habr.sh -o https://habr.com/ru/articles/123456/ my_article.md
```

По умолчанию `-o` сохраняет в `~/Documents/obsi_vault/habr`. Путь можно переопределить как для обёртки, так и для прямого запуска Python:
```bash
OBSIDIAN_DIR=~/Documents/obsidian/habr ./save_habr.sh -o https://habr.com/ru/articles/123456/
```

### Установка
По умолчанию устанавливает в `~/.local` и создаёт симлинк `~/.local/bin/habr-saver`.

```bash
./install.sh
```

Произвольные пути установки:
```bash
PREFIX=/opt ./install.sh
# или
BIN_DIR=~/bin APP_DIR=~/apps/habr-saver ./install.sh
```

После установки:
```bash
habr-saver https://habr.com/ru/articles/123456/
```

Сохранение в Obsidian vault после установки:
```bash
habr-saver -o https://habr.com/ru/articles/123456/
```

### Запуск напрямую через Python
```bash
python3 habr_to_md.py https://habr.com/ru/articles/123456/ --output my_article.md
python3 habr_to_md.py https://habr.com/ru/articles/123456/ --dir downloads
python3 habr_to_md.py https://habr.com/ru/articles/123456/ -o
```

### Проверка проекта
```bash
python3 -m unittest discover -s tests -v
bash -n install.sh save_habr.sh
```

### Удаление
```bash
rm -f ~/.local/bin/habr-saver
rm -rf ~/.local/share/habr-saver
```

### Примечания
- Папка вывода по умолчанию — текущая директория.
- Если `--output` не указан, имя файла генерируется из заголовка статьи.

## English
CLI tools to save Habr articles (habr.com) as Markdown.

### Features
- Saves a Habr article to `.md`
- YAML front matter (title, author, published, hubs, tags, source, saved)
- Always adds `habr` to `tags`
- Auto filename from the article title
- Optional output name and target directory
- Removes Habr UI service elements from the result
- Converts relative links and image URLs to absolute URLs

### Requirements
- Python 3
- `pip` and `venv` (the wrapper creates a local `.venv` on first run)

### Quick start (no install)
```bash
./save_habr.sh https://habr.com/ru/articles/123456/
```

Save with custom name and directory:
```bash
./save_habr.sh https://habr.com/ru/articles/123456/ my_article.md downloads
```

Save to Obsidian vault:
```bash
./save_habr.sh -o https://habr.com/ru/articles/123456/
./save_habr.sh -o https://habr.com/ru/articles/123456/ my_article.md
```

By default `-o` saves to `~/Documents/obsi_vault/habr`. You can override it for both the wrapper and direct Python usage:
```bash
OBSIDIAN_DIR=~/Documents/obsidian/habr ./save_habr.sh -o https://habr.com/ru/articles/123456/
```

### Install
Installs to `~/.local` by default and creates `~/.local/bin/habr-saver`.

```bash
./install.sh
```

Custom install locations:
```bash
PREFIX=/opt ./install.sh
# or
BIN_DIR=~/bin APP_DIR=~/apps/habr-saver ./install.sh
```

After install:
```bash
habr-saver https://habr.com/ru/articles/123456/
```

Save to Obsidian vault after install:
```bash
habr-saver -o https://habr.com/ru/articles/123456/
```

### Direct Python usage
```bash
python3 habr_to_md.py https://habr.com/ru/articles/123456/ --output my_article.md
python3 habr_to_md.py https://habr.com/ru/articles/123456/ --dir downloads
python3 habr_to_md.py https://habr.com/ru/articles/123456/ -o
```

### Project checks
```bash
python3 -m unittest discover -s tests -v
bash -n install.sh save_habr.sh
```

### Uninstall
```bash
rm -f ~/.local/bin/habr-saver
rm -rf ~/.local/share/habr-saver
```

### Notes
- Default output directory is the current working directory.
- If `--output` is not provided, the filename is generated from the article title.
