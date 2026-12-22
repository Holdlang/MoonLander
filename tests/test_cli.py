import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / "scripts" / "moonlander.py"


def run_cli(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(CLI), *args],
        cwd=str(cwd or ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        stdin=subprocess.DEVNULL,
        timeout=60,
    )


def test_cli_doctor_and_list():
    res = run_cli("doctor")
    assert res.returncode == 0, res.stderr
    assert res.stdout.startswith("OK:")

    res = run_cli("list", "jobs")
    assert res.returncode == 0
    assert "IT-Engineer/Software-Developer" in res.stdout
    assert "Lean-Testing" not in res.stdout
    assert "No-Testing" not in res.stdout

    res = run_cli("list", "extensions")
    assert res.returncode == 0
    assert "Lean-Testing" in res.stdout
    assert "No-Testing" in res.stdout

    res = run_cli("list", "extensions", "--job", "IT-Engineer/Rust-Developer")
    assert res.returncode == 0
    assert "Lean-Testing" in res.stdout

    res = run_cli("list", "questions", "--job", "IT-Engineer/Software-Developer")
    assert res.returncode == 0
    assert "formal_verification" in res.stdout
    assert "git_target" in res.stdout

    res = run_cli("list", "questions", "--job", "IT-Engineer/Rust-Backend-Developer")
    assert res.returncode == 0, res.stderr
    assert "language\t" not in res.stdout
    assert "language_other" not in res.stdout
    assert "rust_toolchain" in res.stdout
    assert "backend_framework" in res.stdout

    res = run_cli(
        "list",
        "questions",
        "--job",
        "IT-Engineer/Rust-Developer",
    )
    assert res.returncode == 0, res.stderr
    assert "language\t" not in res.stdout
    assert "extensions\t" in res.stdout
    assert "choices=no-testing,lean-testing" in res.stdout
    assert "rust_toolchain" in res.stdout


def test_cli_new_non_interactive(tmp_path: Path):
    res = run_cli(
        "new",
        "--name", "Cli Demo",
        "--description", "cli test",
        "--job", "IT-Engineer/Software-Developer",
        "--agent", "omp",
        "--answer", "language=rust",
        "--answer", "git_target=local",
        "--out", str(tmp_path),
        "--yes",
    )
    assert res.returncode == 0, res.stderr
    proj = tmp_path / "cli-demo"
    manifest = json.loads((proj / ".moonlander.json").read_text(encoding="utf-8"))
    assert manifest["job_answers"]["language"] == "rust"
    assert (proj / ".omp" / "AGENTS.md").is_file()
    assert (proj / ".omp" / "RULES.md").is_file()
    assert (proj / ".omp" / "skills" / "start" / "SKILL.md").is_file()
    assert (proj / ".omp" / "skills" / "maintenance" / "SKILL.md").is_file()
    assert (proj / "jobs" / "IT-Engineer" / "Software-Developer.md").is_file()
    assert "Project scaffolded at" in res.stdout


def test_cli_new_defaults_to_repo_projects_dir(root_copy: Path):
    cli = root_copy / "scripts" / "moonlander.py"
    res = subprocess.run(
        [sys.executable, str(cli), "--root", str(root_copy), "new",
         "--name", "Cli Default", "--description", "d", "--agent", "general", "--yes"],
        capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=60,
    )
    assert res.returncode == 0, res.stderr
    assert (root_copy / "projects" / "cli-default" / ".moonlander.json").is_file()


def test_cli_import_and_learn(tmp_path: Path):
    ext = tmp_path / "ext"
    (ext / "jobs" / "Finance").mkdir(parents=True)
    (ext / "jobs" / "Finance" / "Advisor.md").write_text(
        "---\nid: advisor\nname: Advisor\ndescription: Give advice.\n---\n# Advisor\n\n1. Ask.\n",
        encoding="utf-8",
    )
    proj = tmp_path / "proj"
    res = run_cli("import-job", "--from", str(ext), "--into", str(proj))
    assert res.returncode == 0, res.stderr
    assert (proj / "jobs" / "Finance" / "Advisor.md").is_file()

    (proj / "logs").mkdir()
    (proj / "logs" / "a.log").write_text(
        "User: always run the tests\nUser: always run the tests\n", encoding="utf-8"
    )
    res = run_cli("learn", "--project", str(proj), "--json")
    assert res.returncode == 0, res.stderr
    cands = json.loads(res.stdout)
    assert cands and cands[0]["suggested_text"] == "always run the tests"


def test_copied_maintenance_script_runs_standalone(tmp_path: Path):
    """The maintenance script copied into a generated project works without MoonLander."""
    proj = tmp_path / "p"
    res = run_cli(
        "new",
        "--name", "Standalone",
        "--description", "d",
        "--agent", "general",
        "--out", str(tmp_path),
        "--yes",
    )
    assert res.returncode == 0, res.stderr
    proj = tmp_path / "standalone"
    (proj / "logs" / "s.log").write_text("User: always run tests\nUser: always run tests\n", encoding="utf-8")
    script = proj / "scripts" / "ml_maintenance.py"
    r = subprocess.run(
        [sys.executable, str(script), "learn", "--project", str(proj), "--apply", "all"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        stdin=subprocess.DEVNULL,
        timeout=60,
    )
    assert r.returncode == 0, r.stderr
    assert "always run tests" in (proj / "rules.md").read_text(encoding="utf-8")
