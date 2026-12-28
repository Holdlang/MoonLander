import json
from pathlib import Path

import moonlander
from ml_common import parse_frontmatter


def _read_manifest(project_dir: Path) -> dict:
    return json.loads((project_dir / ".moonlander.json").read_text(encoding="utf-8"))


def _create_general_project(tmp_path: Path) -> Path:
    rc = moonlander.main(
        [
            "new",
            "--name", "Claude Made",
            "--description", "Made by another agent",
            "--agent", "claude",
            "--job", "IT-Engineer/Web-Frontend",
            "--answer", "framework=react",
            "--answer", "styling=tailwind",
            "--answer", "tests=unit",
            "--answer", "git_target=local",
            "--out", str(tmp_path),
            "--yes",
        ]
    )
    assert rc == 0
    return tmp_path / "claude-made"


def test_apply_omp_to_existing_project(tmp_path: Path, capsys):
    proj = _create_general_project(tmp_path)
    assert (proj / ".claude" / "CLAUDE.md").is_file()
    assert (proj / ".claude" / "rules" / "rules.md").is_file()
    assert not (proj / ".omp").exists()
    # Simulate learned rules in the existing project rules file.
    rules_path = proj / ".claude" / "rules" / "rules.md"
    rules_path.write_text(
        rules_path.read_text(encoding="utf-8") + "\n## Learned Rules\n\n- keep custom rule\n",
        encoding="utf-8",
    )

    rc = moonlander.main(["apply-agent", "--project", str(proj), "--agent", "omp"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "Applied agent omp" in out

    assert (proj / "README.md").is_file()
    assert "start" in (proj / "README.md").read_text(encoding="utf-8")
    assert (proj / ".omp" / "AGENTS.md").is_file()
    assert (proj / ".omp" / "RULES.md").is_file()
    assert "keep custom rule" in (proj / ".omp" / "RULES.md").read_text(encoding="utf-8")
    assert (proj / ".omp" / "skills" / "start" / "SKILL.md").is_file()
    assert (proj / ".omp" / "skills" / "roast" / "SKILL.md").is_file()
    assert (proj / ".omp" / "skills" / "maintenance" / "SKILL.md").is_file()
    assert (proj / ".omp" / "skills" / "import-job" / "SKILL.md").is_file()
    assert (proj / ".claude" / "skills" / "start" / "SKILL.md").is_file()
    assert (proj / ".claude" / "skills" / "roast" / "SKILL.md").is_file()
    assert (proj / ".claude" / "skills" / "maintenance" / "SKILL.md").is_file()
    for script in ("ml_common.py", "ml_maintenance.py", "ml_import_job.py"):
        assert (proj / "scripts" / script).is_file()

    agent_text = (proj / ".omp" / "AGENTS.md").read_text(encoding="utf-8")
    assert "Claude Made" in agent_text
    assert "Made by another agent" in agent_text
    assert "framework" in agent_text and "react" in agent_text
    assert ".omp/RULES.md" in agent_text
    assert ".omp/skills" in agent_text

    manifest = _read_manifest(proj)
    assert manifest["agent"] == "omp"
    assert manifest["agent_output"] == ".omp/AGENTS.md"
    assert manifest["rules_file"] == ".omp/RULES.md"
    assert manifest["skills_dir"] == ".omp/skills"
    # Existing agent files are left alone.
    assert (proj / ".claude" / "CLAUDE.md").is_file()


def test_apply_agent_skips_existing_unless_force(tmp_path: Path):
    proj = _create_general_project(tmp_path)
    assert moonlander.main(["apply-agent", "--project", str(proj), "--agent", "omp"]) == 0
    agent_path = proj / ".omp" / "AGENTS.md"
    agent_path.write_text("# hand edited\n", encoding="utf-8")

    assert moonlander.main(["apply-agent", "--project", str(proj), "--agent", "omp"]) == 0
    assert agent_path.read_text(encoding="utf-8") == "# hand edited\n"

    assert (
        moonlander.main(["apply-agent", "--project", str(proj), "--agent", "omp", "--force"])
        == 0
    )
    assert "Claude Made" in agent_path.read_text(encoding="utf-8")


def test_apply_agent_missing_manifest(tmp_path: Path, capsys):
    rc = moonlander.main(["apply-agent", "--project", str(tmp_path), "--agent", "omp"])
    assert rc == 2
    assert ".moonlander.json" in capsys.readouterr().err


def test_apply_agent_unknown_agent(tmp_path: Path, capsys):
    proj = _create_general_project(tmp_path)
    rc = moonlander.main(["apply-agent", "--project", str(proj), "--agent", "nope"])
    assert rc == 2
    assert "unknown agent" in capsys.readouterr().err


def test_new_claude_project_uses_claude_directory(tmp_path: Path):
    proj = _create_general_project(tmp_path)
    assert (proj / ".claude" / "CLAUDE.md").is_file()
    assert (proj / ".claude" / "rules" / "rules.md").is_file()
    assert (proj / ".claude" / "skills" / "start" / "SKILL.md").is_file()
    assert (proj / ".claude" / "skills" / "roast" / "SKILL.md").is_file()
    assert (proj / ".claude" / "skills" / "maintenance" / "SKILL.md").is_file()
    assert (proj / ".claude" / "skills" / "import-job" / "SKILL.md").is_file()
    assert not (proj / "CLAUDE.md").exists()
    assert not (proj / "rules.md").exists()
    assert not (proj / "skills").exists()
    assert not (proj / ".omp").exists()
    manifest = _read_manifest(proj)
    assert manifest["agent_output"] == ".claude/CLAUDE.md"
    assert manifest["rules_file"] == ".claude/rules/rules.md"
    assert manifest["skills_dir"] == ".claude/skills"
    agent_text = (proj / ".claude" / "CLAUDE.md").read_text(encoding="utf-8")
    assert ".claude/rules/rules.md" in agent_text
    assert ".claude/skills" in agent_text
    meta, body = parse_frontmatter((proj / "jobs" / "IT-Engineer" / "Web-Frontend.md").read_text(encoding="utf-8"))
    assert meta["id"] == "web-frontend"
    assert "react" in body
