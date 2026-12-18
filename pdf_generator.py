"""
PDF-генератор чеков.

Читает CSV/JSON из data/, HTML-шаблоны из templates/, рендерит PDF
через WeasyPrint + Jinja2 и сохраняет в output/receipt_<invoice_id>.pdf.
"""

import os
import sys
import json
import csv
import subprocess
import platform
from pathlib import Path

from jinja2 import Template
from weasyprint import HTML

# pandas опционален: если установлен — используем, иначе встроенный csv
try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False

# ---- Пути (относительно корня проекта) ----
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
TEMPLATES_DIR = BASE_DIR / "templates"
OUTPUT_DIR = BASE_DIR / "output"

# Обязательные колонки в данных
REQUIRED_COLUMNS = {"invoice_id", "product", "price", "qty"}


# ------------------------------------------------------------------ #
# Утилиты для файлов
# ------------------------------------------------------------------ #
def list_files(directory: Path, extensions: set[str]) -> list[Path]:
    """Вернуть отсортированный список файлов с заданными расширениями."""
    if not directory.exists():
        return []
    return sorted(
        (f for f in directory.iterdir()
         if f.is_file() and f.suffix.lower() in extensions),
        key=lambda f: f.name.lower()
    )


def read_csv_file(path: Path) -> list[dict]:
    """Прочитать CSV в список словарей."""
    if HAS_PANDAS:
        df = pd.read_csv(path, dtype=str)
        return df.to_dict(orient="records")
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def read_json_file(path: Path) -> list[dict]:
    """Прочитать JSON и нормализовать к списку словарей."""
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        return [data]
    raise ValueError("JSON должен быть списком или объектом")


def read_data_file(path: Path) -> list[dict]:
    """Определить формат по расширению и прочитать."""
    ext = path.suffix.lower()
    if ext == ".csv":
        return read_csv_file(path)
    if ext == ".json":
        return read_json_file(path)
    raise ValueError(f"Неподдерживаемый формат: {ext}")


# ------------------------------------------------------------------ #
# Консольное меню
# ------------------------------------------------------------------ #
def choose(prompt: str, options: list):
    """Показать нумерованное меню и вернуть выбранный элемент."""
    print(f"\n{prompt}")
    for i, opt in enumerate(options, 1):
        label = opt.name if isinstance(opt, Path) else str(opt)
        print(f"  {i}. {label}")
    while True:
        try:
            raw = input("Введите номер: ").strip()
            idx = int(raw) - 1
            if 0 <= idx < len(options):
                return options[idx]
            print(f"Ошибка: введите число от 1 до {len(options)}.")
        except ValueError:
            print("Ошибка: нужно ввести целое число.")
        except (KeyboardInterrupt, EOFError):
            print("\nОтмена.")
            sys.exit(1)


# ------------------------------------------------------------------ #
# Рендер и открытие PDF
# ------------------------------------------------------------------ #
def render_pdf(template_text: str, context: dict, output_path: Path) -> None:
    """Подставить данные в шаблон и сгенерировать PDF."""
    html_str = Template(template_text).render(**context)
    HTML(string=html_str, base_url=str(BASE_DIR)).write_pdf(str(output_path))


def open_pdf(path: Path) -> None:
    """Открыть PDF в системной программе."""
    system = platform.system()
    if system == "Windows":
        os.startfile(str(path))  # type: ignore[attr-defined]
    elif system == "Darwin":
        subprocess.run(["open", str(path)], check=False)
    else:
        subprocess.run(["xdg-open", str(path)], check=False)


# ------------------------------------------------------------------ #
# Главная логика
# ------------------------------------------------------------------ #
def main() -> None:
    print("=" * 60)
    print("  PDF-генератор чеков")
    print("=" * 60)

    # 1. Найти файлы данных и шаблоны
    data_files = list_files(DATA_DIR, {".csv", ".json"})
    if not data_files:
        print(f"Ошибка: в «{DATA_DIR}» не найдено CSV или JSON файлов.")
        sys.exit(1)

    template_files = list_files(TEMPLATES_DIR, {".html", ".htm"})
    if not template_files:
        print(f"Ошибка: в «{TEMPLATES_DIR}» не найдено HTML-шаблонов.")
        sys.exit(1)

    # 2. Выбор файла данных и шаблона
    data_file = choose("Доступные файлы с данными:", data_files)
    template_file = choose("Доступные шаблоны:", template_files)

    # 3. Чтение данных
    try:
        rows = read_data_file(data_file)
    except Exception as e:
        print(f"Ошибка чтения «{data_file.name}»: {e}")
        sys.exit(1)

    if not rows:
        print(f"Ошибка: файл «{data_file.name}» пустой.")
        sys.exit(1)

    missing = REQUIRED_COLUMNS - set(rows[0].keys())
    if missing:
        print(f"Ошибка: в файле нет колонок: {', '.join(sorted(missing))}.")
        sys.exit(1)

    # 4. Уникальные invoice_id
    invoice_ids = sorted({
        str(r["invoice_id"]) for r in rows
        if str(r.get("invoice_id", "")).strip()
    })
    if not invoice_ids:
        print("Ошибка: не найдено ни одного invoice_id.")
        sys.exit(1)

    invoice_id = choose("Доступные счета (invoice_id):", invoice_ids)

    # 5. Найти строку(и) для выбранного счёта
    matching = [r for r in rows if str(r["invoice_id"]) == invoice_id]
    if not matching:
        print(f"Ошибка: данные для invoice_id={invoice_id} не найдены.")
        sys.exit(1)
    if len(matching) > 1:
        print(f"Предупреждение: для invoice_id={invoice_id} найдено "
              f"{len(matching)} строк, используется первая.")

    row = matching[0]

    # 6. Рассчитать total = price * qty
    try:
        price = float(row["price"])
        qty = float(row["qty"])
        total = price * qty
    except (ValueError, TypeError) as e:
        print(f"Ошибка: не удалось вычислить total ({e}).")
        sys.exit(1)

    context = {
        "invoice_id": row["invoice_id"],
        "product": row["product"],
        "price": row["price"],
        "qty": row["qty"],
        "total": f"{total:.2f}",
    }

    # 7. Прочитать шаблон
    try:
        template_text = template_file.read_text(encoding="utf-8")
    except Exception as e:
        print(f"Ошибка чтения шаблона «{template_file.name}»: {e}")
        sys.exit(1)

    # 8. Сгенерировать PDF
    OUTPUT_DIR.mkdir(exist_ok=True)
    output_path = OUTPUT_DIR / f"receipt_{invoice_id}.pdf"

    try:
        render_pdf(template_text, context, output_path)
    except Exception as e:
        print(f"Ошибка генерации PDF: {e}")
        sys.exit(1)

    print(f"\n✓ PDF успешно создан: {output_path}")

    # 9. Открыть PDF
    try:
        open_pdf(output_path)
        print("PDF открыт в системной программе.")
    except Exception as e:
        print(f"Предупреждение: не удалось открыть PDF: {e}")


if __name__ == "__main__":
    main()