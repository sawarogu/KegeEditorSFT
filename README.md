# Редактор списка программ КЕГЭ

![Иконка приложения](assets/app.png)

Десктоп-приложение для просмотра и редактирования списка зарегистрированного
программного обеспечения для КЕГЭ. Написано на Python 3.12, интерфейс — на
Flet (Material Design).

## Возможности

- открытие и сохранение файлов `.sft`;
- добавление, изменение и удаление записей;
- выбор одной строки для редактирования;
- фильтрация по типу ПО: среды разработки, текстовые процессоры, редакторы таблиц;
- поиск по названию и версии;
- выбор языков программирования для сред разработки;
- светлая и тёмная темы;
- карточки со статистикой по типам ПО.

## Запуск из исходников

Требуется Python 3.12.

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python main.py
```

## Сборка

### Исполняемый файл (PyInstaller)

```bash
.venv/bin/pip install pyinstaller
.venv/bin/pyinstaller --clean --noconfirm sft_my.spec
```

Результат: `dist/sft_my`.

### AppImage (Linux x86_64)

```bash
./scripts/build_appimage.sh
```

Скрипт собирает бинарник через PyInstaller (если не указан флаг
`--skip-pyinstaller`), формирует AppDir, при необходимости скачивает
`linuxdeploy` и упаковывает `dist/sft_my-<версия>-x86_64.AppImage`.

Для сборки нужны `curl`, Python 3.12 с зависимостями из `requirements.txt`
и PyInstaller.

## Формат `.sft`

Файл `.sft` — это Base64-строка, внутри которой находится XML в формате,
совместимом с .NET `XmlSerializer`:

```xml
<?xml version="1.0" encoding="utf-16"?>
<ArrayOfRegisteredSoftware xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <RegisteredSoftware>
    <Id>1</Id>
    <RegisterType>Dictionary</RegisterType>
    <SoftwareType>IDE</SoftwareType>
    <Name>Code Blocks</Name>
    <Version>25.03</Version>
    <ProgrammingLanguage>CPlusPlus</ProgrammingLanguage>
  </RegisteredSoftware>
</ArrayOfRegisteredSoftware>
```

| Поле | Описание |
|---|---|
| `Id` | Номер записи; при сохранении перенумеровывается подряд |
| `RegisterType` | Тип реестра (`Dictionary`, `Other` и т. п.) |
| `SoftwareType` | `IDE`, `TextEditor` или `Spreadsheet` |
| `Name` | Название программы |
| `Version` | Версия |
| `ProgrammingLanguage` | Языки через пробел: `CSharp`, `CPlusPlus`, `Java`, `Python`, `Pascal` |

## Структура проекта

| Путь | Назначение |
|---|---|
| `main.py` | Главное окно, список, фильтры, файловые операции |
| `dialogs.py` | Диалоги добавления/редактирования и подтверждения удаления |
| `sft_io.py` | Чтение и атомарная запись `.sft` |
| `models.py` | Модель записи `RegisteredSoftware` |
| `constants.py` | Справочники типов ПО и языков |
| `assets/` | Иконки приложения |
| `packaging/sft_my.desktop` | Desktop-файл для AppImage |
| `scripts/build_appimage.sh` | Сборка AppImage |
| `sft_my.spec` | Конфигурация PyInstaller |
| `.github/workflows/build.yml` | CI-сборка AppImage |

## Лицензия

MIT — см. [LICENSE](LICENSE).
