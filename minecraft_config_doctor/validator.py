from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import yaml


class DuplicateKeyError(yaml.YAMLError):
    def __init__(self, key: str, line: int):
        self.key = key
        self.line = line
        super().__init__(f"duplicate key {key!r} (line {line})")


class UniqueKeyLoader(yaml.SafeLoader):
    pass


def _construct_unique_mapping(loader: UniqueKeyLoader, node: yaml.MappingNode, deep: bool = False):
    seen: set[Any] = set()
    for key_node, _value_node in node.value:
        if key_node.tag == "tag:yaml.org,2002:merge":
            continue
        key = loader.construct_object(key_node, deep=deep)
        try:
            if key in seen:
                raise DuplicateKeyError(str(key), key_node.start_mark.line + 1)
            seen.add(key)
        except TypeError:
            continue
    return yaml.SafeLoader.construct_mapping(loader, node, deep=deep)


UniqueKeyLoader.add_constructor(
    "tag:yaml.org,2002:map", _construct_unique_mapping
)


@dataclass(slots=True)
class Issue:
    severity: str
    code: str
    message: str
    line: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class FileResult:
    path: str
    issues: list[Issue] = field(default_factory=list)

    @property
    def errors(self) -> int:
        return sum(issue.severity == "ERROR" for issue in self.issues)

    @property
    def warnings(self) -> int:
        return sum(issue.severity == "WARNING" for issue in self.issues)

    @property
    def valid(self) -> bool:
        return self.errors == 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "valid": self.valid,
            "errors": self.errors,
            "warnings": self.warnings,
            "issues": [issue.to_dict() for issue in self.issues],
        }


@dataclass(slots=True)
class ScanReport:
    files: list[FileResult]

    @property
    def errors(self) -> int:
        return sum(file.errors for file in self.files)

    @property
    def warnings(self) -> int:
        return sum(file.warnings for file in self.files)

    def to_dict(self) -> dict[str, Any]:
        return {
            "files_scanned": len(self.files),
            "errors": self.errors,
            "warnings": self.warnings,
            "files": [file.to_dict() for file in self.files],
        }


_SECRET_RE = re.compile(
    r"""^\s*(token|api[_-]?key|secret|password)\s*:\s*['"]?([^\s#'"]+)""",
    re.IGNORECASE,
)
_PLACEHOLDERS = {
    "change_me", "changeme", "your_token", "your-token", "example",
    "placeholder", "none", "null", "''", '""', "todo",
}


def inspect_file(path: str | Path, display_path: str | None = None) -> FileResult:
    source = Path(path)
    result = FileResult(display_path or source.as_posix())
    try:
        text = source.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        result.issues.append(Issue("ERROR", "ENCODING", "file is not valid UTF-8 text"))
        return result
    except OSError as exc:
        result.issues.append(Issue("ERROR", "READ_ERROR", f"could not read file: {exc}"))
        return result

    if not text.strip():
        result.issues.append(Issue("WARNING", "EMPTY_FILE", "file is empty"))
        return result

    for number, line in enumerate(text.splitlines(), start=1):
        leading = line[: len(line) - len(line.lstrip(" \t"))]
        if "\t" in leading:
            result.issues.append(
                Issue("ERROR", "TAB_INDENT", "tab character used in indentation", number)
            )
        if line.rstrip(" \t") != line:
            result.issues.append(
                Issue("WARNING", "TRAILING_WS", "trailing whitespace", number)
            )
        match = _SECRET_RE.match(line)
        if match:
            key, value = match.groups()
            normalized = value.strip().strip("'").strip('"').lower()
            if normalized not in _PLACEHOLDERS and not normalized.startswith(chr(36) + "{"):
                result.issues.append(
                    Issue(
                        "WARNING",
                        "POSSIBLE_SECRET",
                        f"key {key!r} may contain a non-placeholder credential; value hidden",
                        number,
                    )
                )

    try:
        document = yaml.load(text, Loader=UniqueKeyLoader)
    except DuplicateKeyError as exc:
        result.issues.append(
            Issue("ERROR", "DUPLICATE_KEY", f"duplicate key {exc.key!r}", exc.line)
        )
        return result
    except yaml.YAMLError as exc:
        mark = getattr(exc, "problem_mark", None) or getattr(exc, "context_mark", None)
        line = mark.line + 1 if mark is not None else None
        problem = getattr(exc, "problem", None) or str(exc).splitlines()[0]
        result.issues.append(Issue("ERROR", "YAML_SYNTAX", problem, line))
        return result

    if document is not None and not isinstance(document, dict):
        result.issues.append(
            Issue(
                "WARNING",
                "ROOT_TYPE",
                f"document root is {type(document).__name__}, expected a mapping for most plugin configs",
            )
        )
    return result


def scan_path(path: str | Path) -> ScanReport:
    target = Path(path)
    if not target.exists():
        raise FileNotFoundError(f"Path does not exist: {target}")
    if target.is_file():
        if target.suffix.lower() not in {".yml", ".yaml"}:
            raise ValueError("The input file must have a .yml or .yaml extension.")
        return ScanReport([inspect_file(target)])
    if not target.is_dir():
        raise ValueError("Input must be a YAML file or a directory.")

    files = sorted(
        file for file in target.rglob("*")
        if file.is_file() and file.suffix.lower() in {".yml", ".yaml"}
    )
    if not files:
        raise ValueError(f"No .yml or .yaml files found in {target}.")
    results = []
    for file in files:
        try:
            display = file.relative_to(target).as_posix()
        except ValueError:
            display = file.as_posix()
        results.append(inspect_file(file, display))
    return ScanReport(results)
