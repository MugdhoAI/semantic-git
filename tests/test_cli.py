"""Tests for the semantic-git check command."""

import subprocess
import sys

import pytest

from semantic_git.cli import main


def test_valid_message_passes_with_exit_zero(capsys):
    assert main(["check", "feat(parser): add the parser"]) == 0
    assert capsys.readouterr().out == "PASS: feat(parser): add the parser\n"


def test_invalid_message_fails_with_exit_one_and_reasons(capsys):
    assert main(["check", "random words"]) == 1
    assert capsys.readouterr().out == (
        "FAIL: random words\n"
        "  - header must look like '<type>(<scope>): <description>'\n"
    )


def test_unknown_type_is_reported(capsys):
    assert main(["check", "wip: something"]) == 1
    assert capsys.readouterr().out == (
        "FAIL: wip: something\n  - unknown type 'wip'\n"
    )


def test_config_flag_changes_the_rules(tmp_path, capsys):
    config = tmp_path / "semantic-git.toml"
    config.write_text('allowed_types = ["feat"]\n')
    assert main(["check", "fix: correct a bug", "--config", str(config)]) == 1
    assert "unknown type 'fix'" in capsys.readouterr().out
    assert main(["check", "feat: add a feature", "--config", str(config)]) == 0


def test_config_allowed_scopes_reject_an_unknown_scope(tmp_path, capsys):
    config = tmp_path / "semantic-git.toml"
    config.write_text('allowed_scopes = ["parser"]\n')
    assert (
        main(["check", "feat(docs): add the parser", "--config", str(config)])
        == 1
    )
    assert "unknown scope 'docs'" in capsys.readouterr().out
    assert (
        main(["check", "feat(parser): add the parser", "--config", str(config)])
        == 0
    )


def test_missing_config_file_is_a_usage_error(capsys):
    assert main(["check", "feat: add it", "--config", "no-such.toml"]) == 2
    assert "error:" in capsys.readouterr().err


def test_bad_config_is_a_usage_error(tmp_path, capsys):
    config = tmp_path / "semantic-git.toml"
    config.write_text("surprise = true\n")
    assert main(["check", "feat: add it", "--config", str(config)]) == 2
    assert "unknown config key 'surprise'" in capsys.readouterr().err


def test_missing_message_is_a_usage_error():
    with pytest.raises(SystemExit) as excinfo:
        main(["check"])
    assert excinfo.value.code == 2


def test_module_entry_point_reports_a_pass():
    result = subprocess.run(
        [sys.executable, "-m", "semantic_git", "check", "fix: correct a bug"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert result.stdout == "PASS: fix: correct a bug\n"


def test_init_writes_a_starter_config(tmp_path, capsys, monkeypatch):
    from semantic_git.config import DEFAULT_CONFIG_TEXT

    monkeypatch.chdir(tmp_path)
    assert main(["init"]) == 0
    written = tmp_path / "semantic-git.toml"
    assert written.read_text() == DEFAULT_CONFIG_TEXT
    assert capsys.readouterr().out == "Wrote semantic-git.toml\n"


def test_init_refuses_to_overwrite_without_force(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(tmp_path)
    existing = tmp_path / "semantic-git.toml"
    existing.write_text("allowed_types = [\"feat\"]\n")
    assert main(["init"]) == 1
    assert "already exists" in capsys.readouterr().err
    assert existing.read_text() == "allowed_types = [\"feat\"]\n"


def test_init_force_overwrites_an_existing_config(tmp_path, monkeypatch):
    from semantic_git.config import DEFAULT_CONFIG_TEXT

    monkeypatch.chdir(tmp_path)
    existing = tmp_path / "semantic-git.toml"
    existing.write_text("allowed_types = [\"feat\"]\n")
    assert main(["init", "--force"]) == 0
    assert existing.read_text() == DEFAULT_CONFIG_TEXT


def test_init_writes_to_a_custom_path(tmp_path, capsys):
    from semantic_git.config import DEFAULT_CONFIG_TEXT

    target = tmp_path / "custom.toml"
    assert main(["init", "--path", str(target)]) == 0
    assert target.read_text() == DEFAULT_CONFIG_TEXT
    assert capsys.readouterr().out == f"Wrote {target}\n"


def test_init_output_is_a_usable_config(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert main(["init"]) == 0
    capsys.readouterr()
    assert main(["check", "fix: correct a bug"]) == 0


def test_version_flag_prints_the_package_version(capsys):
    from semantic_git import __version__

    with pytest.raises(SystemExit) as excinfo:
        main(["--version"])
    assert excinfo.value.code == 0
    assert capsys.readouterr().out == f"semantic-git {__version__}\n"


def test_check_reads_the_message_from_a_file(tmp_path, capsys):
    message_file = tmp_path / "COMMIT_EDITMSG"
    message_file.write_text("feat(parser): add the parser\n\nBody text.\n")
    assert main(["check", "--file", str(message_file)]) == 0
    assert capsys.readouterr().out == "PASS: feat(parser): add the parser\n"


def test_check_file_reports_a_bad_message(tmp_path, capsys):
    message_file = tmp_path / "COMMIT_EDITMSG"
    message_file.write_text("random words\n")
    assert main(["check", "--file", str(message_file)]) == 1
    assert "FAIL: random words" in capsys.readouterr().out


def test_check_missing_file_is_a_usage_error(capsys):
    assert main(["check", "--file", "no-such-message.txt"]) == 2
    assert "error:" in capsys.readouterr().err


def test_check_rejects_both_a_message_and_a_file(tmp_path):
    message_file = tmp_path / "COMMIT_EDITMSG"
    message_file.write_text("feat: add it\n")
    with pytest.raises(SystemExit) as excinfo:
        main(["check", "feat: add it", "--file", str(message_file)])
    assert excinfo.value.code == 2

def test_check_file_ignores_git_template_comments(tmp_path, capsys):
    message_file = tmp_path / "COMMIT_EDITMSG"
    message_file.write_text(
        "# Please enter the commit message.\n"
        "feat(parser): add the parser\n"
        "# Lines starting with # will be ignored.\n"
    )
    assert main(["check", "--file", str(message_file)]) == 0
    assert capsys.readouterr().out == "PASS: feat(parser): add the parser\n"

def test_check_reads_the_message_from_stdin(monkeypatch, capsys):
    import io

    monkeypatch.setattr(
        "sys.stdin", io.StringIO("feat(parser): add the parser\n")
    )
    assert main(["check", "--stdin"]) == 0
    assert capsys.readouterr().out == "PASS: feat(parser): add the parser\n"


def test_check_stdin_reports_a_bad_message(monkeypatch, capsys):
    import io

    monkeypatch.setattr("sys.stdin", io.StringIO("random words\n"))
    assert main(["check", "--stdin"]) == 1
    assert "FAIL: random words" in capsys.readouterr().out


def test_check_rejects_a_message_and_stdin_together(monkeypatch):
    import io

    monkeypatch.setattr("sys.stdin", io.StringIO("feat: add it\n"))
    with pytest.raises(SystemExit) as excinfo:
        main(["check", "feat: add it", "--stdin"])
    assert excinfo.value.code == 2

def test_check_quiet_prints_nothing_on_a_pass(capsys):
    assert main(["check", "--quiet", "feat(parser): add the parser"]) == 0
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""


def test_check_quiet_prints_nothing_on_a_fail(capsys):
    assert main(["check", "--quiet", "random words"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""

def test_init_creates_missing_parent_folders(tmp_path, capsys):
    from semantic_git.config import DEFAULT_CONFIG_TEXT

    target = tmp_path / "config" / "nested" / "semantic-git.toml"
    assert main(["init", "--path", str(target)]) == 0
    assert target.read_text() == DEFAULT_CONFIG_TEXT
    assert capsys.readouterr().out == f"Wrote {target}\n"
