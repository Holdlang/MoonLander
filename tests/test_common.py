from pathlib import Path

import pytest

from ml_common import (
    TemplateError,
    dump_frontmatter,
    parse_frontmatter,
    placeholders_in,
    render,
    slugify,
    split_frontmatter,
)


def test_parse_frontmatter_scalars_and_inline_list():
    text = "---\nid: demo\nsupports_subagents: true\ncount: 3\ntriggers: [a, b, \"c, d\"]\n---\n# Body\n"
    meta, body = parse_frontmatter(text)
    assert meta == {"id": "demo", "supports_subagents": True, "count": 3, "triggers": ["a", "b", "c, d"]}
    assert body == "# Body\n"


def test_parse_frontmatter_questions_block():
    text = (
        "---\n"
        "questions:\n"
        "  - id: language\n"
        "    prompt: Primary language?\n"
        "    type: choice\n"
        "    choices: [python, rust, other]\n"
        "    default: python\n"
        "  - id: other\n"
        "    prompt: Which one?\n"
        "    type: text\n"
        "    default: \"\"\n"
        "    when: \"language=other\"\n"
        "  - id: lean\n"
        "    prompt: Formal verification?\n"
        "    type: bool\n"
        "    default: no\n"
        "---\n"
        "body\n"
    )
    meta, _ = parse_frontmatter(text)
    qs = meta["questions"]
    assert [q["id"] for q in qs] == ["language", "other", "lean"]
    assert qs[0]["choices"] == ["python", "rust", "other"]
    assert qs[1]["default"] == ""
    assert qs[1]["when"] == "language=other"
    assert qs[2]["default"] == "no"


def test_no_frontmatter_returns_empty_meta():
    meta, body = parse_frontmatter("# just markdown\n")
    assert meta == {}
    assert body == "# just markdown\n"


def test_unterminated_frontmatter_raises():
    with pytest.raises(TemplateError):
        split_frontmatter("---\nid: x\n")


def test_dump_frontmatter_roundtrip():
    meta = {
        "id": "demo",
        "category": "IT-Engineer",
        "name": "Demo Job",
        "triggers": ["a", "b"],
        "requires_research": False,
        "questions": [
            {
                "id": "language",
                "prompt": "Primary language?",
                "type": "choice",
                "choices": ["python", "rust", "other"],
                "default": "python",
            },
            {
                "id": "remote_url",
                "prompt": "Remote git URL?",
                "type": "text",
                "default": "",
                "when": "git_target=remote",
            },
            {"id": "lean", "prompt": "Formal verification?", "type": "bool", "default": "no"},
        ],
    }
    text = dump_frontmatter(meta) + "\n# Body\n"
    parsed, body = parse_frontmatter(text)
    assert parsed == meta
    assert body.lstrip("\n") == "# Body\n"


def test_dump_frontmatter_nested_map():
    meta = {"id": "x", "defaults": {"rules_file": "rules.md", "nested": {"k": "v"}}}
    parsed, _ = parse_frontmatter(dump_frontmatter(meta))
    assert parsed == meta


def test_render_replaces_known_and_rejects_unknown():
    out = render("Hello {{project_name}} ({{missing}})", {"project_name": "X"}, strict=False)
    assert out == "Hello X ({{missing}})"
    with pytest.raises(TemplateError):
        render("Hello {{project_name}} {{nope}}", {"project_name": "X"})


def test_placeholders_in():
    assert placeholders_in("{{a}} and {{ b }}") == {"a", "b"}


def test_slugify():
    assert slugify("My Cool Project!") == "my-cool-project"
    assert slugify("  ") == "project"
    assert slugify("A/B\\C") == "a-b-c"


def test_repo_job_templates_roundtrip(repo_root: Path):
    for path in sorted((repo_root / "templates" / "jobs").glob("*/*.md")):
        meta, body = parse_frontmatter(path.read_text(encoding="utf-8"))
        assert meta, f"{path} has no front-matter"
        parsed, parsed_body = parse_frontmatter(dump_frontmatter(meta) + body)
        assert parsed == meta, f"roundtrip mismatch for {path}"
        assert parsed_body == body
