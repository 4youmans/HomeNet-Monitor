<p align="center">
  <img src="assets/banner.svg" alt="HomeNet Monitor router spider web banner" width="100%">
</p>

# SpiderNet

HomeNet Monitor — дашборд безопасности домашней сети,сканирует локальную сеть (ARP), запоминает устройства, показывает новые/подозрительные, шлёт уведомление в Telegram при появлении нового MAC/IP, строит график активности.
## Этап 1

Готовы каркас Python-пакета, конфигурация, журналирование, загрузка и проверка JSON. Пока доступен просмотр списка в терминале. Окно Qt, история SQLite и паутина запланированы на следующих этапах.

## Запуск

Нужен Python 3.12 или новее. Из корня репозитория в PowerShell выполни команды ниже.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
Copy-Item examples/devices.json devices.json
python -m app.main
```

Файл `examples/devices.json` содержит вымышленные устройства. Замени записи в локальной копии `devices.json` своими данными. Файл в корне исключён из Git.

Для разового чтения другого файла используй аргумент `--devices`.

```powershell
python -m app.main --devices "C:\Users\Name\Documents\devices.json"
```

Аргумент `--config` позволяет выбрать другой файл настроек. При первом запуске настройки создаются в `%LOCALAPPDATA%\SpiderNet\config.json`, журнал записывается в `%LOCALAPPDATA%\SpiderNet\log\spidernet.log`. На других системах используется пользовательский каталог данных.

## Формат данных

Корень JSON — массив объектов. Для каждой записи обязательны `ip`, `mac`, `type`, `first_seen` и `last_seen`. Поля `vendor` и `hostname` могут быть пустыми или равны `null`.

```json
[
  {
    "ip": "192.0.2.10",
    "mac": "02:00:00:00:00:10",
    "vendor": "Example",
    "hostname": "work-laptop",
    "type": "laptop",
    "first_seen": "2026-01-10T09:10:00Z",
    "last_seen": "2026-01-10T12:00:00Z"
  }
]
```

Поддерживаются типы `router`, `pc`, `laptop`, `phone`, `iot`, `access_point` и `other`. MAC можно записать через двоеточия, дефисы или без разделителей. Даты и время задаются в формате ISO 8601. Время без часового пояса считается UTC. Повторяющиеся MAC и даты, у которых последнее появление раньше первого, считаются ошибкой.

Настройки `theme` и `animations` сохраняются для будущего интерфейса. Относительный путь `devices_file` отсчитывается от папки конфигурации.

## Структура

```text
app/
  main.py                 запуск и вывод списка
  core/
    config.py             загрузка и сохранение настроек
    loader.py             чтение и проверка устройств
    logging_setup.py      локальный журнал
assets/
  banner.svg              баннер README
  logo.svg                логотип
examples/
  devices.json            пример данных
tests/
  test_config.py          тесты настроек
  test_loader.py          тесты загрузчика
```

## Проверки

```powershell
python -m unittest discover -s tests -v
```

## Дальнейшие этапы

1. Каркас, конфигурация и загрузчик JSON — готово.
2. SQLite и история изменений.
3. Окно PyQt6, таблица и настройки.
4. Паутина, обновление при изменении файла и анимация узлов.
5. Экспорт CSV/JSON и локальные уведомления.
6. Дополнительные тесты, документация и снимки интерфейса.

Для будущего интерфейса предусмотрена дополнительная зависимость `PyQt6`, которую можно установить командой `python -m pip install -e ".[gui]"`. На первом этапе она не требуется.
