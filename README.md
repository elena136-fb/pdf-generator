# PDF Generator — Генератор чеков

CLI-скрипт на Python, который создаёт PDF-чеки из HTML-шаблона и данных в формате CSV или JSON.

## Что умеет
- Читает файлы данных из папки `data/` (CSV и JSON).
- Читает HTML-шаблоны из папки `templates/`.
- Показывает удобное меню выбора файла данных, шаблона и номера счёта (`invoice_id`).
- Подставляет данные в плейсхолдеры (`{{ invoice_id }}`, `{{ product }}`, `{{ price }}`, `{{ qty }}`, `{{ total }}`) и автоматически считает итог.
- Сохраняет готовый PDF в папку `output/` и сразу открывает его в системной программе.
- Поддерживает кириллицу и аккуратную таблицу с переносом длинных строк.

## Структура проекта
```text
pdf-generator/
├── data/
│   └── receipt_data.csv        # тестовые данные (5 чеков)
├── templates/
│   └── receipt_template.html   # HTML-шаблон чека
├── output/
│   └── receipt_INV-001.pdf     # пример готового PDF
├── pdf_generator.py            # основной скрипт
├── requirements.txt            # зависимости Python
├── prompt.txt                  # составной промпт для генерации кода
├── offer.txt                   # текст оффера для фриланс-биржи
└── .gitignore
```

## Установка и запуск

1. Создать виртуальное окружение:
   ```powershell
   python -m venv venv
   ```
2. Активировать его (Windows PowerShell):
   ```powershell
   .\venv\Scripts\activate.ps1
   ```
3. Установить зависимости:
   ```powershell
   pip install -r requirements.txt
   ```
   > Для Windows дополнительно нужен GTK3 Runtime (для работы WeasyPrint).
4. Запустить скрипт:
   ```powershell
   python .\pdf_generator.py
   ```
5. Выбрать цифрами в меню: файл данных → шаблон → номер счёта. PDF появится в папке `output/`.

## Автор
Елена Бариева (@elena136-fb)