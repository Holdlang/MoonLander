import json
from pathlib import Path

import moonlander


def _set_settings(monkeypatch, tmp_path: Path) -> Path:
    settings = tmp_path / "settings.json"
    monkeypatch.setenv("MOONLANDER_SETTINGS", str(settings))
    return settings


def test_install_project_scope_and_dry_run(repo_root: Path, tmp_path: Path, monkeypatch, capsys):
    _set_settings(monkeypatch, tmp_path)
    project = tmp_path / "proj"

    rc = moonlander.main(
        [
            "--root", str(repo_root),
            "install", "--agent", "omp", "--scope", "project",
            "--project", str(project), "--skill", "start", "--dry-run",
        ]
    )
    assert rc == 0
    out = capsys.readouterr().out
    assert "Would install 1 skill" in out
    assert not (project / ".omp" / "skills").exists()

    rc = moonlander.main(
        [
            "--root", str(repo_root),
            "install", "--agent", "omp", "--scope", "project",
            "--project", str(project), "--skill", "start", "--skill", "maintenance",
        ]
    )
    assert rc == 0
    assert (project / ".omp" / "skills" / "start" / "SKILL.md").is_file()
    assert (project / ".omp" / "skills" / "maintenance" / "SKILL.md").is_file()
    assert not (project / ".omp" / "skills" / "catalog").exists()

    # Idempotent without --force, overwritten with --force.
    rc = moonlander.main(
        [
            "--root", str(repo_root),
            "install", "--agent", "omp", "--scope", "project",
            "--project", str(project), "--skill", "start",
        ]
    )
    assert rc == 0
    assert "skipped" in capsys.readouterr().out


def test_install_default_skips_project_only_skills(repo_root: Path, tmp_path: Path, monkeypatch, capsys):
    _set_settings(monkeypatch, tmp_path)
    project = tmp_path / "proj"

    rc = moonlander.main(
        [
            "--root", str(repo_root),
            "install", "--agent", "omp", "--scope", "project",
            "--project", str(project),
        ]
    )
    assert rc == 0
    assert (project / ".omp" / "skills" / "moonlander" / "SKILL.md").is_file()
    assert (project / ".omp" / "skills" / "catalog" / "SKILL.md").is_file()
    assert (project / ".omp" / "skills" / "convert-agent" / "SKILL.md").is_file()
    assert (project / ".omp" / "skills" / "record-example" / "SKILL.md").is_file()
    assert not (project / ".omp" / "skills" / "start").exists()
    assert not (project / ".omp" / "skills" / "roast").exists()
    assert not (project / ".omp" / "skills" / "maintenance").exists()
    assert not (project / ".omp" / "skills" / "import-job").exists()
    assert "Installed 4 skill(s)" in capsys.readouterr().out


def test_install_user_scope_uses_agent_template_target(repo_root: Path, tmp_path: Path, monkeypatch):
    _set_settings(monkeypatch, tmp_path)
    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))

    rc = moonlander.main(
        [
            "--root", str(repo_root),
            "install", "--agent", "hermes", "--scope", "user",
            "--skill", "start",
        ]
    )
    assert rc == 0
    assert (home / ".hermes" / "skills" / "start" / "SKILL.md").is_file()

    rc = moonlander.main(
        [
            "--root", str(repo_root),
            "install", "--agent", "opencode", "--scope", "user",
            "--skill", "start",
        ]
    )
    assert rc == 0
    assert (home / ".config" / "opencode" / "skills" / "start" / "SKILL.md").is_file()


def test_settings_command_and_install_defaults(repo_root: Path, tmp_path: Path, monkeypatch, capsys):
    settings = _set_settings(monkeypatch, tmp_path)

    rc = moonlander.main(["settings", "--json"])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert data == {"default_agent": "", "scope": "project", "link": False}

    rc = moonlander.main(
        ["settings", "--set", "default_agent=claude", "--set", "scope=user", "--set", "link=false"]
    )
    assert rc == 0
    assert settings.is_file()
    capsys.readouterr()

    rc = moonlander.main(["settings", "--json"])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert data["default_agent"] == "claude"
    assert data["scope"] == "user"
    assert data["link"] is False

    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    rc = moonlander.main(
        ["--root", str(repo_root), "install", "--skill", "start"]
    )
    assert rc == 0
    assert (home / ".claude" / "skills" / "start" / "SKILL.md").is_file()
    capsys.readouterr()

    rc = moonlander.main(["settings", "--reset"])
    assert rc == 0
    capsys.readouterr()
    assert json.loads(settings.read_text(encoding="utf-8")) == {
        "default_agent": "",
        "scope": "project",
        "link": False,
    }


def test_install_rejects_unknown_skill(repo_root: Path, tmp_path: Path, monkeypatch, capsys):
    _set_settings(monkeypatch, tmp_path)
    rc = moonlander.main(
        [
            "--root", str(repo_root),
            "install", "--agent", "omp", "--scope", "project",
            "--project", str(tmp_path), "--skill", "does-not-exist",
        ]
    )
    assert rc == 2
    assert "unknown skill" in capsys.readouterr().err


def test_hermes_and_opencode_projects(repo_root: Path, tmp_path: Path):
    for agent, guide, rules, skills in (
        ("hermes", ".hermes.md", ".hermes/RULES.md", ".hermes/skills"),
        ("opencode", "AGENTS.md", ".opencode/RULES.md", ".opencode/skills"),
    ):
        rc = moonlander.main(
            [
                "--root", str(repo_root),
                "new",
                "--name", f"{agent} Demo",
                "--description", "d",
                "--agent", agent,
                "--out", str(tmp_path),
                "--yes",
            ]
        )
        assert rc == 0
        proj = tmp_path / f"{agent}-demo"
        assert (proj / guide).is_file()
        assert (proj / rules).is_file()
        assert (proj / skills / "start" / "SKILL.md").is_file()
        assert (proj / skills / "roast" / "SKILL.md").is_file()
        assert (proj / skills / "maintenance" / "SKILL.md").is_file()
        assert (proj / skills / "import-job" / "SKILL.md").is_file()
        manifest = json.loads((proj / ".moonlander.json").read_text(encoding="utf-8"))
        assert manifest["agent"] == agent
        assert manifest["agent_output"] == guide
        assert manifest["rules_file"] == rules
        assert manifest["skills_dir"] == skills
