"""Load validation rules from a TOML config file.

The config file is named ``semantic-git.toml`` or ``.semantic-git.toml``
and holds the rule settings as top level keys::

    allowed_types = ["feat", "fix", "docs"]
    max_description_length = 50
    require_scope = true
    allow_breaking = false

Any key can be left out, the default applies. With no config file found,
the defaults apply as well.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

from .validator import DEFAULT_MAX_DESCRIPTION_LENGTH, DEFAULT_TYPES, Rules

CONFIG_FILE_NAMES = ("semantic-git.toml", ".semantic-git.toml")
DEFAULT_CONFIG_PATH = Path("semantic-git.toml")

DEFAULT_CONFIG_TEXT = """\
# semantic-git starter configuration.
# Uncomment a line and edit it to change that rule. Defaults are shown.

# allowed_types = ["feat", "fix", "docs", "style", "refactor", "perf", "test", "build", "ci", "chore", "revert"]
# allowed_scopes = ["parser", "validator", "config", "cli"]
# max_description_length = 72
# require_scope = false
# allow_breaking = true
"""


def write_default_config(path: Path, force: bool = False) -> Path:
    """Write the starter config file to ``path``.

    Refuses to overwrite an existing file unless ``force`` is true.
    Raises ``FileExistsError`` when the file exists and ``force`` is false.
    """
    if path.exists() and not force:
        raise FileExistsError(f"{path} already exists, use --force to overwrite it")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(DEFAULT_CONFIG_TEXT, encoding="utf-8")
    return path

_KNOWN_KEYS = {
    "allowed_types",
    "allowed_scopes",
    "max_description_length",
    "require_scope",
    "allow_breaking",
}


def default_rules() -> Rules:
    """The rules used when no config file is found."""
    return Rules()


def find_config(start: Path | None = None) -> Path | None:
    """Find the nearest config file, searching upwards from ``start``."""
    current = (start or Path.cwd()).resolve()
    for directory in (current, *current.parents):
        for name in CONFIG_FILE_NAMES:
            candidate = directory / name
            if candidate.is_file():
                return candidate
    return None


def _check_bool(value: object, key: str, path: Path) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"'{key}' in {path} must be true or false")
    return value


def _string_list(
    value: object, key: str, path: Path, lower: bool = False
) -> tuple[str, ...] | None:
    """Read a config value as a tuple of strings, or None when absent."""
    if value is None:
        return None
    if isinstance(value, list):
        value = tuple(value)
    if not isinstance(value, tuple) or not all(
        isinstance(item, str) for item in value
    ):
        raise ValueError(f"'{key}' in {path} must be a list of strings")
    if not value:
        raise ValueError(
            f"'{key}' in {path} must not be empty, omit the key instead"
        )
    if any(not item.strip() for item in value):
        raise ValueError(f"'{key}' in {path} must not contain blank entries")
    # Types only ever parse lowercase, so "Feat" in a config could never
    # match. Trim, fold types to lowercase, and drop repeats so the
    # config means what its author plainly intended.
    cleaned = []
    for item in value:
        item = item.strip().lower() if lower else item.strip()
        if item not in cleaned:
            cleaned.append(item)
    return tuple(cleaned)


def load_rules(path: Path | str | None = None) -> Rules:
    """Load rules from ``path``, or from the nearest config file.

    Pass no path to search upwards from the working directory. Returns the
    defaults when no config file is found. Raises ``ValueError`` for an
    unknown key or a value of the wrong shape, and ``OSError`` when the
    named file cannot be read.
    """
    config_path = Path(path) if path is not None else find_config()
    if config_path is None:
        return Rules()
    with open(config_path, "rb") as handle:
        data = tomllib.load(handle)
    for key in data:
        if key not in _KNOWN_KEYS:
            raise ValueError(f"unknown config key '{key}' in {config_path}")

    allowed_types = _string_list(
        data.get("allowed_types", DEFAULT_TYPES),
        "allowed_types",
        config_path,
        lower=True,
    )

    allowed_scopes = _string_list(
        data.get("allowed_scopes"), "allowed_scopes", config_path
    )

    max_length = data.get(
        "max_description_length", DEFAULT_MAX_DESCRIPTION_LENGTH
    )
    if (
        not isinstance(max_length, int)
        or isinstance(max_length, bool)
        or max_length <= 0
    ):
        raise ValueError(
            f"'max_description_length' in {config_path} must be a "
            "positive whole number"
        )

    return Rules(
        allowed_types=allowed_types,
        allowed_scopes=allowed_scopes,
        max_description_length=max_length,
        require_scope=_check_bool(
            data.get("require_scope", False), "require_scope", config_path
        ),
        allow_breaking=_check_bool(
            data.get("allow_breaking", True), "allow_breaking", config_path
        ),
    )
