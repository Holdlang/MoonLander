import json
from pathlib import Path

import moonlander


def _manifest(project: Path) -> dict:
    return json.loads((project / ".moonlander.json").read_text(encoding="utf-8"))


def test_new_agent_only_initializes_current_directory(tmp_path: Path, repo_root: Path, monkeypatch, capsys):
    project = tmp_path / "kanban"
    project.mkdir()
    monkeypatch.chdir(project)

    assert moonlander.main(["--root", str(repo_root), "new", "--agent", "omp"]) == 0
    out = capsys.readouterr().out
    assert "Initialized empty project" in out

    manifest = _manifest(project)
    assert manifest["status"] == "initialized"
    assert manifest["job"] is None
    assert manifest["project_name"] == "kanban"
    assert (project / ".omp" / "AGENTS.md").is_file()
    assert (project / ".omp" / "RULES.md").is_file()
    for skill in ("moonlander", "catalog", "start", "roast", "maintenance", "import-job"):
        assert (project / ".omp" / "skills" / skill / "SKILL.md").is_file()
    assert not (project / "jobs").exists()
    assert "moonlander" in (project / "README.md").read_text(encoding="utf-8")
    assert "Project status" in (project / ".omp" / "AGENTS.md").read_text(encoding="utf-8")


def test_new_positional_agent_initializes_into_out_directory(tmp_path: Path, repo_root: Path):
    target = tmp_path / "empty-project"
    assert moonlander.main(["--root", str(repo_root), "new", "claude", "--out", str(target)]) == 0
    assert _manifest(target)["agent"] == "claude"
    assert (target / ".claude" / "CLAUDE.md").is_file()
    assert (target / ".claude" / "rules" / "rules.md").is_file()


def test_configure_initialized_project_in_place(tmp_path: Path, repo_root: Path, monkeypatch):
    project = tmp_path / "rust-app"
    project.mkdir()
    monkeypatch.chdir(project)
    assert moonlander.main(["--root", str(repo_root), "new", "--agent", "omp"]) == 0

    rules = project / ".omp" / "RULES.md"
    rules.write_text(rules.read_text(encoding="utf-8") + "\n- custom rule\n", encoding="utf-8")

    rc = moonlander.main(
        [
            "--root", str(repo_root),
            "configure",
            "--project", str(project),
            "--name", "Rust App",
            "--description", "A configured app",
            "--job", "IT-Engineer/Rust-Developer",
            "--answer", "testing=unit",
            "--answer", "git_target=local",
            "--research", "yes",
            "--quiz", "no",
            "--roast", "yes",
            "--yes",
        ]
    )
    assert rc == 0

    manifest = _manifest(project)
    assert manifest["status"] == "configured"
    assert manifest["project_name"] == "Rust App"
    assert manifest["job"]["ref"] == "IT-Engineer/Rust-Developer"
    assert manifest["job_answers"]["language"] == "rust"
    assert manifest["research"] is True
    assert manifest["roast"] is True
    assert (project / "jobs" / "IT-Engineer" / "Rust-Developer.md").is_file()
    assert (project / "research.md").is_file()
    assert "custom rule" in rules.read_text(encoding="utf-8")
    assert "A configured app" in (project / "README.md").read_text(encoding="utf-8")
    assert "Rust Developer" in (project / ".omp" / "AGENTS.md").read_text(encoding="utf-8")
