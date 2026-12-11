# Changelog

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
