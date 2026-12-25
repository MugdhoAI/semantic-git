"""Tests for the semantic commit message parser."""

from semantic_git.parser import parse_message


def test_parses_type_scope_and_description():
    message = parse_message("feat(parser): reject messages with an unknown type")
    assert message.valid_syntax
    assert message.type == "feat"
    assert message.scope == "parser"
    assert message.description == "reject messages with an unknown type"
    assert message.breaking is False
    assert message.body == ""


def test_parses_message_without_scope():
    message = parse_message("fix: correct the depth control comment range")
    assert message.valid_syntax
    assert message.type == "fix"
    assert message.scope is None
    assert message.description == "correct the depth control comment range"


def test_parses_breaking_marker_with_scope():
    message = parse_message("feat(api)!: drop the old message format")
    assert message.valid_syntax
    assert message.breaking is True
    assert message.type == "feat"
    assert message.scope == "api"


def test_parses_breaking_marker_without_scope():
    message = parse_message("fix!: drop the old format")
    assert message.valid_syntax
    assert message.breaking is True
    assert message.scope is None


def test_parses_body_after_blank_line():
    message = parse_message(
        "fix: drop the old format\n\nBREAKING CHANGE: old messages no longer pass"
    )
    assert message.valid_syntax
    assert message.body == "BREAKING CHANGE: old messages no longer pass"


def test_trims_description_and_scope():
    message = parse_message("feat( parser ): add the parser   ")
    assert message.valid_syntax
    assert message.scope == "parser"
    assert message.description == "add the parser"


def test_empty_message_reports_an_error():
    message = parse_message("")
    assert not message.valid_syntax
    assert message.errors == ["message is empty"]


def test_whitespace_only_message_reports_an_error():
    message = parse_message("   \n  ")
    assert not message.valid_syntax
    assert message.errors == ["message is empty"]


def test_plain_words_do_not_match_the_header_shape():
    message = parse_message("just some words")
    assert not message.valid_syntax
    assert message.errors == [
        "header must look like '<type>(<scope>): <description>'"
    ]


def test_uppercase_type_does_not_match():
    message = parse_message("Feat: add the parser")
    assert not message.valid_syntax


def test_missing_space_after_colon_does_not_match():
    message = parse_message("feat:add the parser")
    assert not message.valid_syntax


def test_empty_scope_is_an_error():
    message = parse_message("feat(): add the parser")
    assert not message.valid_syntax
    assert message.errors == ["scope must not be empty"]


def test_empty_description_is_an_error():
    message = parse_message("feat: ")
    assert not message.valid_syntax
    assert message.errors == ["description must not be empty"]


def test_type_with_digits_does_not_match():
    message = parse_message("feat2: add the parser")
    assert not message.valid_syntax


def test_leading_blank_lines_are_ignored():
    message = parse_message("\n\n  \nfeat: add the parser")
    assert message.valid_syntax
    assert message.type == "feat"
    assert message.description == "add the parser"


def test_leading_blank_lines_do_not_hide_the_body():
    message = parse_message("\nfeat: add the parser\n\nwith a body line")
    assert message.valid_syntax
    assert message.body == "with a body line"

def test_git_comment_lines_are_ignored():
    message = parse_message(
        "# Please enter the commit message.\n"
        "feat(parser): add the parser\n"
        "\n"
        "# Lines starting with # will be ignored.\n"
        "Body text.\n"
    )
    assert message.valid_syntax
    assert message.type == "feat"
    assert message.body == "Body text."


def test_only_comment_lines_is_an_empty_message():
    message = parse_message("# template only\n# nothing written\n")
    assert not message.valid_syntax
    assert message.errors == ["message is empty"]


def test_hash_inside_the_description_is_kept():
    message = parse_message("fix: close issue #12 in the parser")
    assert message.valid_syntax
    assert message.description == "close issue #12 in the parser"

def test_merge_message_is_ignored_not_an_error():
    message = parse_message("Merge branch 'feature/parser' into main")
    assert message.valid_syntax
    assert message.ignored is True


def test_revert_and_autosquash_messages_are_ignored():
    for text in (
        'Revert "feat(parser): add the parser"',
        "fixup! feat(parser): add the parser",
        "squash! feat(parser): add the parser",
        "amend! feat(parser): add the parser",
    ):
        message = parse_message(text)
        assert message.valid_syntax, text
        assert message.ignored is True, text


def test_normal_message_is_not_ignored():
    assert parse_message("feat: add the parser").ignored is False

def test_breaking_change_footer_marks_the_message_breaking():
    message = parse_message(
        "feat(parser): change the message shape\n"
        "\n"
        "BREAKING CHANGE: old messages no longer pass"
    )
    assert message.valid_syntax
    assert message.breaking is True


def test_breaking_change_hyphen_footer_also_counts():
    message = parse_message(
        "feat: change the shape\n\nBREAKING-CHANGE: old shape is gone"
    )
    assert message.breaking is True


def test_breaking_words_in_prose_do_not_count():
    message = parse_message(
        "docs: explain the footer\n\nA BREAKING CHANGE: note is a footer."
    )
    assert message.breaking is False
