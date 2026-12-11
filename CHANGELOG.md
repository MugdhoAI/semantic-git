# Changelog

## 0.3.0 (2026-12-11)

- Added `semantic-git --version`, which prints the installed version.
- Added `semantic-git check --file <path>`, which validates a commit
  message read from a file, such as the file git passes to a commit hook.
- Fixed config loading accepting an empty `allowed_types` or
  `allowed_scopes` list, or a list with blank entries. Those now raise a
  clear error; omit the key to use the default instead.

## 0.2.0 (2026-12-08)

- Added `semantic-git init`, which writes a starter `semantic-git.toml`
  with every rule shown and commented out. Use `--path` to choose where
  it is written and `--force` to overwrite an existing file.
- Added the `allowed_scopes` config rule, which rejects a scope that is
  not in the configured list while still allowing messages with no scope.
- Fixed the parser ignoring leading blank lines, so a message pasted with
  empty lines before the header now validates instead of failing.

## 0.1.0 (2026-11-26)

- First working version: `semantic-git check` validates one commit
  message against the semantic format.
- Type, description length, required scope, and breaking change rules,
  all configurable through `semantic-git.toml`.
