import json
from pathlib import Path

from ml_maintenance import (
    apply_candidate,
    find_candidates,
    learn_command,
    resolve_apply_ids,
)

LONG_SKILL_TEXT = (
    "when refactoring the parser, always update the golden fixtures, run the full parser "
    "test suite, regenerate the snapshots, then commit the fixture changes together with "
    "the code change and mention the snapshot diff in the commit message"
)


def write_logs(base: Path) -> Path:
    logs = base / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    (logs / "session.log").write_text(
        "\n".join(
            [
                "User: Always run the tests before claiming done",
                "Error: ENOENT missing config.json",
                "Fix: create config.json from config.example.json",
                "User: Always run the tests before claiming done",
                "Error: ENOENT missing config.json",
                "Fix: create config.json from config.example.json",
                "User: never use tabs for indentation",
                "User: never use tabs for indentation",
                f"User: {LONG_SKILL_TEXT}",
                f"User: {LONG_SKILL_TEXT}",
                "Error: permission denied writing to C:/Program Files",
                "Error: permission denied writing to C:/Program Files",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    return logs


def write_project(base: Path) -> Path:
    proj = base / "proj"
    proj.mkdir(parents=True, exist_ok=True)
    (proj / "rules.md").write_text("# Rules — Proj\n\n## Core\n- Keep changes scoped.\n", encoding="utf-8")
    write_logs(proj)
    return proj


def test_find_candidates_kinds_and_counts(tmp_path: Path):
    proj = write_project(tmp_path)
    cands = find_candidates(proj / "logs", min_count=2)
    by_kind = {}
    for c in cands:
        by_kind.setdefault(c["kind"], []).append(c)
    assert any("always run the tests before claiming done" in c["suggested_text"] for c in by_kind["repeated-user-message"])
    assert any("never use tabs" in c["suggested_text"] for c in by_kind["repeated-user-message"])
    fix = by_kind["repeated-fix"][0]
    assert fix["count"] == 2
    assert "config.json" in fix["suggested_text"]
    assert fix["evidence"] == ["session.log:2", "session.log:5"]
    # Errors that are part of a fix pair are not duplicated as standalone error candidates
    err_texts = [c["suggested_text"] for c in by_kind["repeated-error"]]
    assert all("missing config.json" not in t for t in err_texts)
    assert any("permission denied" in t for t in err_texts)
    # Long procedural text is suggested as a skill, short ones as rules
    long_c = next(c for c in cands if LONG_SKILL_TEXT in c["suggested_text"])
    assert long_c["suggested_target"] == "skill"
    short_c = next(c for c in cands if "never use tabs" in c["suggested_text"])
    assert short_c["suggested_target"] == "rule"


def test_find_candidates_respects_min_count(tmp_path: Path):
    proj = write_project(tmp_path)
    assert find_candidates(proj / "logs", min_count=3) == []


def test_find_candidates_jsonl_user_messages(tmp_path: Path):
    logs = tmp_path / "logs"
    logs.mkdir()
    lines = [
        {"role": "user", "content": "Always use uv instead of pip in this repo"},
        {"role": "assistant", "content": "ok"},
        {"message": {"role": "user", "content": [{"type": "text", "text": "Always use uv instead of pip in this repo"}]}},
    ]
    (logs / "transcript.jsonl").write_text("\n".join(json.dumps(x) for x in lines) + "\n", encoding="utf-8")
    cands = find_candidates(logs, min_count=2)
    assert len(cands) == 1
    assert cands[0]["kind"] == "repeated-user-message"
    assert cands[0]["count"] == 2
    assert cands[0]["evidence"] == ["transcript.jsonl:1", "transcript.jsonl:3"]


def test_apply_rule_appends_once(tmp_path: Path):
    proj = write_project(tmp_path)
    cand = next(c for c in find_candidates(proj / "logs") if "never use tabs" in c["suggested_text"])
    msg = apply_candidate(proj, cand)
    assert "added rule" in msg
    rules = (proj / "rules.md").read_text(encoding="utf-8")
    assert "## Learned Rules" in rules
    assert "never use tabs for indentation (seen 2x)" in rules
    assert rules.index("## Core") < rules.index("## Learned Rules")
    # Applying again is idempotent
    assert "already in rules.md" in apply_candidate(proj, cand)
    assert (proj / "rules.md").read_text(encoding="utf-8").count("never use tabs") == 1


def test_apply_uses_moonlander_manifest_layout(tmp_path: Path):
    proj = write_project(tmp_path)
    manifest = {
        "agent": "omp",
        "rules_file": ".omp/RULES.md",
        "skills_dir": ".omp/skills",
    }
    (proj / ".moonlander.json").write_text(json.dumps(manifest), encoding="utf-8")
    (proj / ".omp").mkdir()
    (proj / ".omp" / "RULES.md").write_text("# Rules\n", encoding="utf-8")
    root_rules_before = (proj / "rules.md").read_text(encoding="utf-8")

    rule_msg = apply_candidate(
        proj,
        {"suggested_text": "always check the manifest paths", "count": 2, "suggested_target": "rule"},
    )
    assert ".omp/RULES.md" in rule_msg
    assert "always check the manifest paths" in (proj / ".omp" / "RULES.md").read_text(encoding="utf-8")
    assert (proj / "rules.md").read_text(encoding="utf-8") == root_rules_before

    skill_msg = apply_candidate(
        proj,
        {"suggested_text": "a long repeated skill pattern that should live in omp skills", "count": 2, "suggested_target": "skill"},
        force=True,
    )
    assert skill_msg.startswith("added skill: .omp/skills/")
    learned = list((proj / ".omp" / "skills").glob("*/SKILL.md"))
    assert len(learned) == 1


def test_apply_skill_creates_skill_file_and_respects_force(tmp_path: Path):
    proj = write_project(tmp_path)
    cand = next(c for c in find_candidates(proj / "logs") if LONG_SKILL_TEXT in c["suggested_text"])
    assert cand["suggested_target"] == "skill"
    msg = apply_candidate(proj, cand)
    assert "added skill" in msg
    skill_files = list((proj / "skills").glob("learned-*/SKILL.md"))
    assert len(skill_files) == 1
    text = skill_files[0].read_text(encoding="utf-8")
    assert text.startswith("---\n")
    assert "## When this applies" in text
    assert LONG_SKILL_TEXT in text
    assert "## Evidence" in text
    assert "already exists" in apply_candidate(proj, cand)
    assert "added skill" in apply_candidate(proj, cand, force=True)


def test_resolve_apply_ids(tmp_path: Path):
    proj = write_project(tmp_path)
    cands = find_candidates(proj / "logs")
    assert resolve_apply_ids(cands, "1,2") == cands[:2]
    assert resolve_apply_ids(cands, cands[0]["id"]) == [cands[0]]
    assert resolve_apply_ids(cands, "all") == cands
    try:
        resolve_apply_ids(cands, "99")
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError")


def test_learn_command_apply_and_json(tmp_path: Path, capsys):
    proj = write_project(tmp_path)
    assert learn_command(proj, json_out=True) == 0
    data = json.loads(capsys.readouterr().out)
    assert isinstance(data, list) and data
    assert learn_command(proj, apply="1", interactive=False) == 0
    out = capsys.readouterr().out
    assert "added rule" in out or "added skill" in out


def test_learn_command_dry_run_does_not_modify(tmp_path: Path, capsys):
    proj = write_project(tmp_path)
    before = (proj / "rules.md").read_text(encoding="utf-8")
    assert learn_command(proj, dry_run=True, interactive=False) == 0
    assert "[dry-run]" in capsys.readouterr().out
    assert (proj / "rules.md").read_text(encoding="utf-8") == before
    assert not (proj / "skills").exists()


def test_learn_command_interactive_eof_is_safe(tmp_path: Path, capsys):
    proj = write_project(tmp_path)
    before = (proj / "rules.md").read_text(encoding="utf-8")

    def eof_input(_prompt):
        raise EOFError

    assert learn_command(proj, interactive=True, input_fn=eof_input, out=lambda s: None) == 0
    assert (proj / "rules.md").read_text(encoding="utf-8") == before


def test_learn_command_missing_logs(tmp_path: Path, capsys):
    assert learn_command(tmp_path / "nope") == 2
    assert "logs directory not found" in capsys.readouterr().out
