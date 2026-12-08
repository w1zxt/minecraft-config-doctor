from pathlib import Path

from minecraft_config_doctor.validator import inspect_file, scan_path


def test_valid_yaml_has_no_issues(tmp_path: Path):
    config = tmp_path / "config.yml"
    config.write_text("settings:\n  enabled: true\n  limit: 12\n", encoding="utf-8")
    result = inspect_file(config)
    assert result.valid
    assert result.issues == []


def test_duplicate_key_is_reported_with_line(tmp_path: Path):
    config = tmp_path / "duplicate.yml"
    config.write_text("messages:\n  prefix: '[A]'\nmessages:\n  prefix: '[B]'\n", encoding="utf-8")
    result = inspect_file(config)
    assert result.errors == 1
    assert result.issues[0].code == "DUPLICATE_KEY"
    assert result.issues[0].line == 3


def test_tabs_and_trailing_whitespace_are_reported(tmp_path: Path):
    config = tmp_path / "style.yml"
    config.write_text("settings:\n\tactive: true\nname: demo  \n", encoding="utf-8")
    result = inspect_file(config)
    codes = {issue.code for issue in result.issues}
    assert "TAB_INDENT" in codes
    assert "TRAILING_WS" in codes


def test_possible_secret_value_is_hidden(tmp_path: Path):
    config = tmp_path / "secret.yml"
    config.write_text("api-key: abc123-super-secret\n", encoding="utf-8")
    result = inspect_file(config)
    issue = next(issue for issue in result.issues if issue.code == "POSSIBLE_SECRET")
    assert "abc123" not in issue.message


def test_directory_scan_is_recursive_and_reports_relative_paths(tmp_path: Path):
    nested = tmp_path / "plugins" / "Example"
    nested.mkdir(parents=True)
    (nested / "config.yml").write_text("enabled: true\n", encoding="utf-8")
    report = scan_path(tmp_path / "plugins")
    assert len(report.files) == 1
    assert report.files[0].path == "Example/config.yml"


def test_empty_file_is_a_warning(tmp_path: Path):
    config = tmp_path / "empty.yml"
    config.write_text("", encoding="utf-8")
    result = inspect_file(config)
    assert result.warnings == 1
    assert result.issues[0].code == "EMPTY_FILE"
