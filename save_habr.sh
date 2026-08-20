#!/usr/bin/env bash
#
# save_habr.sh — обёртка для habr_to_md.py
#
# Использование:
#   ./save_habr.sh <URL>
#   ./save_habr.sh <URL> [имя_файла.md]
#   ./save_habr.sh <URL> [имя_файла.md] [папка]
#   ./save_habr.sh -o <URL>
#   ./save_habr.sh -o <URL> [имя_файла.md]
#
# Примеры:
#   ./save_habr.sh https://habr.com/ru/articles/123456/
#   ./save_habr.sh https://habr.com/ru/articles/123456/ myarticle.md
#   ./save_habr.sh https://habr.com/ru/articles/123456/ myarticle.md ~/habr-articles
#   ./save_habr.sh -o https://habr.com/ru/articles/123456/
#   ./save_habr.sh -o https://habr.com/ru/articles/123456/ myarticle.md

set -euo pipefail

# ──────────── Цвета ────────────
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# ──────────── Переменные ────────────
resolve_script_dir() {
    local source="${BASH_SOURCE[0]}"
    while [ -h "$source" ]; do
        local dir
        dir="$(cd -P "$(dirname "$source")" && pwd)"
        source="$(readlink "$source")"
        [[ "$source" != /* ]] && source="$dir/$source"
    done
    cd -P "$(dirname "$source")" && pwd
}

SCRIPT_DIR="$(resolve_script_dir)"
PYTHON_SCRIPT="${SCRIPT_DIR}/habr_to_md.py"
REQUIREMENTS="${SCRIPT_DIR}/requirements.txt"

VENV_DIR="${SCRIPT_DIR}/.venv"
OBSIDIAN_DIR="${OBSIDIAN_DIR:-$HOME/Documents/obsi_vault/habr}"

USE_OBSIDIAN=false
while [[ $# -gt 0 ]]; do
    case "$1" in
        -o|--obsidian)
            USE_OBSIDIAN=true
            shift
            ;;
        -h|--help)
            echo "Использование:"
            echo "  $0 <URL_СТАТЬИ> [имя_файла.md] [папка]"
            echo "  $0 -o <URL_СТАТЬИ> [имя_файла.md]"
            echo ""
            echo "Флаг -o сохраняет в: $OBSIDIAN_DIR"
            exit 0
            ;;
        --)
            shift
            break
            ;;
        -* )
            echo -e "${RED}[ОШИБКА]${NC} Неизвестный флаг: $1"
            exit 1
            ;;
        *)
            break
            ;;
    esac
done

if (( $# > 3 )); then
    echo -e "${RED}[ОШИБКА]${NC} Слишком много аргументов."
    exit 1
fi
if [[ "$USE_OBSIDIAN" == "true" && $# -gt 2 ]]; then
    echo -e "${RED}[ОШИБКА]${NC} В режиме Obsidian папка задаётся через OBSIDIAN_DIR."
    exit 1
fi

URL="${1:-}"
OUTPUT="${2:-}"
DIR="${3:-.}"

if [[ "$USE_OBSIDIAN" == "true" ]]; then
    DIR="$OBSIDIAN_DIR"
fi

# ──────────── Проверка аргументов ────────────
if [[ -z "$URL" ]]; then
    echo -e "${RED}[ОШИБКА]${NC} Укажите URL статьи."
    echo ""
    echo "Использование:"
    echo "  $0 <URL_СТАТЬИ> [имя_файла.md] [папка]"
    echo "  $0 -o <URL_СТАТЬИ> [имя_файла.md]"
    echo ""
    echo "Пример:"
    echo "  $0 https://habr.com/ru/articles/123456/"
    exit 1
fi

# ──────────── Проверка Python ────────────
if ! command -v python3 &>/dev/null; then
    echo -e "${RED}[ОШИБКА]${NC} Python 3 не найден. Установите его:"
    echo "  Ubuntu/Debian: sudo apt install python3 python3-pip python3-venv"
    echo "  macOS:         brew install python3"
    exit 1
fi

echo -e "${GREEN}[✓]${NC} Python 3 найден: $(python3 --version)"

# ──────────── Создание виртуального окружения (один раз) ────────────
PYTHON_BIN="${VENV_DIR}/bin/python"
if [[ ! -x "$PYTHON_BIN" ]]; then
    echo -e "${YELLOW}[*]${NC} Создаю виртуальное окружение..."
    python3 -m venv "$VENV_DIR"
fi

# ──────────── Установка зависимостей ────────────
if ! "$PYTHON_BIN" -c "import requests, bs4, html2text" &>/dev/null; then
    echo -e "${YELLOW}[*]${NC} Устанавливаю зависимости..."
    "$PYTHON_BIN" -m pip install --quiet --upgrade pip
    if [[ -f "$REQUIREMENTS" ]]; then
        "$PYTHON_BIN" -m pip install --quiet -r "$REQUIREMENTS"
    else
        "$PYTHON_BIN" -m pip install --quiet requests beautifulsoup4 html2text
    fi
    echo -e "${GREEN}[✓]${NC} Зависимости установлены."
fi

# ──────────── Запуск Python-скрипта ────────────
CMD=("$PYTHON_BIN" "$PYTHON_SCRIPT" "$URL" --dir "$DIR")

if [[ -n "$OUTPUT" ]]; then
    CMD+=(--output "$OUTPUT")
fi

echo -e "${YELLOW}[*]${NC} Запускаю парсер..."
"${CMD[@]}"

echo -e "${GREEN}[✓]${NC} Готово!"
