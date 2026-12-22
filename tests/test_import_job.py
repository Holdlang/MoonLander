from pathlib import Path

from ml_common import parse_frontmatter
from ml_import_job import discover_sources, import_command


def make_external_project(base: Path) -> Path:
    ext = base / "ext"
    (ext / "jobs" / "Finance").mkdir(parents=True)
    (ext / "jobs" / "Finance" / "Budget-Review.md").write_text(
        "---\n"
        "id: budget-review\n"
        "name: Budget Review\n"
        "description: Review a budget and flag risks.\n"
        "triggers: [budget, review]\n"
        "custom_field: keep-me\n"
        "---\n"
        "# Budget Review\n\n1. Collect the budget.\n2. Flag risks.\n",
        encoding="utf-8",
    )
    (ext / "skills" / "novel-writer").mkdir(parents=True)
    (ext / "skills" / "novel-writer" / "SKILL.md").write_text(
        "---\n"
        "name: novel-writer\n"
        "description: Draft a novel chapter.\n"
        "kind: job\n"
        "category: Creative-Writing\n"
        "questions:\n"
        "  - id: pov\n"
        "    prompt: Point of view?\n"
        "    type: choice\n"
        "    choices: [first, third]\n"
        "    default: first\n"
        "---\n"
        "# Novel Writer\n\n1. Outline.\n2. Draft.\n",
        encoding="utf-8",
    )
    # Not job-typed: must be ignored by discovery
    (ext / "skills" / "maintenance").mkdir(parents=True)
    (ext / "skills" / "maintenance" / "SKILL.md").write_text(
        "---\nname: maintenance\ndescription: not a job\n---\n# Maintenance\n",
        encoding="utf-8",
    )
    return ext


def test_discover_sources(tmp_path: Path):
    ext = make_external_project(tmp_path)
    sources = discover_sources(ext)
    ids = [(s.category, s.id) for s in sources]
    assert ids == [("Creative-Writing", "novel-writer"), ("Finance", "budget-review")]


def test_import_into_project(tmp_path: Path, capsys):
    ext = make_external_project(tmp_path)
    proj = tmp_path / "proj"
    rc = import_command(from_dir=ext, name="novel-writer", into=str(proj))
    assert rc == 0
    target = proj / "jobs" / "Creative-Writing" / "Novel-Writer.md"
    assert target.is_file()
    meta, body = parse_frontmatter(target.read_text(encoding="utf-8"))
    assert meta["id"] == "novel-writer"
    assert meta["category"] == "Creative-Writing"
    assert meta["description"] == "Draft a novel chapter."
    assert meta["questions"][0]["id"] == "pov"
    assert "1. Outline." in body
    assert "imported" in capsys.readouterr().out


def test_import_preserves_unknown_fields_and_body(tmp_path: Path):
    ext = make_external_project(tmp_path)
    proj = tmp_path / "proj"
    assert import_command(from_dir=ext, name="budget-review", into=str(proj)) == 0
    target = proj / "jobs" / "Finance" / "Budget-Review.md"
    meta, body = parse_frontmatter(target.read_text(encoding="utf-8"))
    assert meta["custom_field"] == "keep-me"
    assert meta["triggers"] == ["budget", "review"]
    assert meta["requires_research"] is False
    assert "1. Collect the budget.\n2. Flag risks." in body


def test_import_overwrite_guard_and_force(tmp_path: Path, capsys):
    ext = make_external_project(tmp_path)
    proj = tmp_path / "proj"
    assert import_command(from_dir=ext, name="budget-review", into=str(proj)) == 0
    capsys.readouterr()
    assert import_command(from_dir=ext, name="budget-review", into=str(proj)) == 2
    err = capsys.readouterr().out
    assert "already exists" in err or "target exists" in err
    assert import_command(from_dir=ext, name="budget-review", into=str(proj), force=True) == 0


def test_import_category_override(tmp_path: Path):
    ext = make_external_project(tmp_path)
    proj = tmp_path / "proj"
    assert import_command(from_dir=ext, name="budget-review", category="Money", into=str(proj)) == 0
    assert (proj / "jobs" / "Money" / "Budget-Review.md").is_file()
    meta, _ = parse_frontmatter((proj / "jobs" / "Money" / "Budget-Review.md").read_text(encoding="utf-8"))
    assert meta["category"] == "Money"


def test_import_multiple_requires_selector_or_all(tmp_path: Path, capsys):
    ext = make_external_project(tmp_path)
    proj = tmp_path / "proj"
    assert import_command(from_dir=ext, into=str(proj)) == 2
    assert "multiple job definitions" in capsys.readouterr().out
    assert import_command(from_dir=ext, into=str(proj), all_sources=True) == 0
    assert (proj / "jobs" / "Finance" / "Budget-Review.md").is_file()
    assert (proj / "jobs" / "Creative-Writing" / "Novel-Writer.md").is_file()


def test_import_list_only(tmp_path: Path, capsys):
    ext = make_external_project(tmp_path)
    proj = tmp_path / "proj"
    assert import_command(from_dir=ext, into=str(proj), list_only=True) == 0
    out = capsys.readouterr().out
    assert "Finance/Budget-Review" in out
    assert "Creative-Writing/Novel-Writer" in out
    assert not proj.exists()


def test_import_single_file(tmp_path: Path):
    ext = make_external_project(tmp_path)
    proj = tmp_path / "proj"
    rc = import_command(from_dir=ext, file="jobs/Finance/Budget-Review.md", into=str(proj))
    assert rc == 0
    assert (proj / "jobs" / "Finance" / "Budget-Review.md").is_file()


def test_import_into_templates_root(tmp_path: Path, root_copy: Path):
    ext = make_external_project(tmp_path)
    rc = import_command(from_dir=ext, name="novel-writer", root=root_copy)
    assert rc == 0
    target = root_copy / "templates" / "jobs" / "Creative-Writing" / "Novel-Writer.md"
    assert target.is_file()
    # Imported template is valid for MoonLander's own loader
    from ml_templates import get_job

    job = get_job(root_copy, "Creative-Writing/novel-writer")
    assert job.questions[0]["id"] == "pov"


def test_import_empty_source_errors(tmp_path: Path, capsys):
    empty = tmp_path / "empty"
    empty.mkdir()
    assert import_command(from_dir=empty, into=str(tmp_path / "proj")) == 2
    assert "no job definitions" in capsys.readouterr().out
    assert import_command(from_dir=tmp_path / "missing", into=str(tmp_path / "proj")) == 2
