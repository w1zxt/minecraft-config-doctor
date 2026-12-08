# Minecraft Config Doctor

**Project guide:** [https://w1zxt.github.io/minecraft-yaml-check.html](https://w1zxt.github.io/minecraft-yaml-check.html)

**Offline diagnostics for Minecraft server plugin YAML files.**

![Minecraft Config Doctor preview illustration](docs/preview.svg)

Minecraft Config Doctor scans one YAML file or a directory of plugin configuration files and reports syntax errors, duplicate keys, indentation tabs, trailing whitespace, suspicious secret-like values and other common configuration hygiene issues.

## Features

- Recursively scan `.yml` and `.yaml` files.
- Parse YAML with PyYAML's SafeLoader (no arbitrary Python object construction).
- Detect duplicate mapping keys with line numbers instead of silently accepting the last value.
- Detect YAML syntax errors, tabs used for indentation, trailing whitespace and empty files.
- Warn about non-mapping document roots and values that look like embedded credentials.
- Human-readable terminal output and JSON reports.
- Non-zero exit code on errors; optional strict mode also fails on warnings.
- Runs offline and never connects to a Minecraft server.

## Quick start

Python 3.11 or newer.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -e .
mc-config-doctor ./plugins --json report.json
```

Scan a single file:

```bash
mc-config-doctor plugins/Essentials/config.yml
```

Fail the command when warnings are present:

```bash
mc-config-doctor ./plugins --strict
```

## Example output

```text
ERROR   DUPLICATE_KEY  plugins/example/config.yml:18  duplicate key 'messages'
WARNING TRAILING_WS   plugins/example/config.yml:24  trailing whitespace
SUMMARY  2 files scanned · 1 error · 1 warning
```

## Development

```bash
pip install -e ".[dev]"
pytest
```

## Safety and limitations

- The tool reads files locally and does not execute plugin code or contact a server.
- YAML is parsed using SafeLoader. Unknown custom plugin tags are reported as parse errors; they are not executed.
- This is a general YAML/configuration hygiene checker, not a complete schema validator for every plugin version.
- A clean report does not guarantee that a plugin's settings are semantically correct or compatible with your server.
- Review warnings manually before editing production configs. Keep backups.

## Русский

Minecraft Config Doctor — офлайн-проверка YAML-конфигураций плагинов Minecraft. Умеет рекурсивно находить файлы `.yml` и `.yaml`, проверять синтаксис, повторяющиеся ключи, табы в отступах, пробелы в конце строк, пустые файлы и подозрительные значения, похожие на секреты.

Установка: `pip install -e .`. Проверка папки: `mc-config-doctor ./plugins --json report.json`. Проверка одного файла: `mc-config-doctor plugins/Essentials/config.yml`. Ключ `--strict` завершает работу с ошибкой также при наличии предупреждений.

Инструмент не подключается к серверу и не запускает код плагинов. Это общий валидатор YAML, а не полная проверка схем всех версий плагинов. Перед изменением рабочих конфигураций делайте резервную копию.

## License

MIT — see [LICENSE](LICENSE).
