import json
from pathlib import Path

import moonlander
from ml_common import parse_frontmatter
from ml_templates import extract_job_steps


def _read_manifest(project_dir: Path) -> dict:
    return json.loads((project_dir / ".moonlander.json").read_text(encoding="utf-8"))


def test_new_full_omp_project(tmp_path: Path, capsys):
    rc = moonlander.main(
        [
            "new",
            "--name", "Demo App",
            "--description", "A demo application",
            "--job", "IT-Engineer/Software-Developer",
            "--agent", "omp",
            "--research", "yes",
            "--multi-model", "yes",
            "--models", "model-a,model-b",
            "--mode", "parallel",
            "--quiz", "yes",
            "--roast", "yes",
            "--answer", "language=rust",
            "--answer", "testing=thorough",
            "--answer", "formal_verification=yes",
            "--answer", "git_target=remote",
            "--answer", "remote_url=git@example.com:demo.git",
            "--out", str(tmp_path),
            "--yes",
        ]
    )
    assert rc == 0
    out = capsys.readouterr().out
    assert "Project scaffolded at" in out
    # Quiz runs after the multi-model merge
    assert out.index("Base draft") < out.index("Quiz (AFTER the merge/draft)")
    assert out.index("Quiz (AFTER the merge/draft)") < out.index("Roast (AFTER the plan is complete)")

    proj = tmp_path / "demo-app"
    readme = (proj / "README.md").read_text(encoding="utf-8")
    assert "# Demo App" in readme
    assert "A demo application" in readme
    assert "start" in readme
    assert "## Synopsis" in readme
    assert "## Start" in readme
    assert (proj / ".omp" / "AGENTS.md").is_file()
    assert "A demo application" in (proj / ".omp" / "AGENTS.md").read_text(encoding="utf-8")
    assert "rust" in (proj / ".omp" / "AGENTS.md").read_text(encoding="utf-8")
    assert (proj / ".omp" / "RULES.md").is_file()
    assert "Demo App" in (proj / ".omp" / "RULES.md").read_text(encoding="utf-8")
    assert not (proj / "AGENTS.md").exists()

    job_md = proj / "jobs" / "IT-Engineer" / "Software-Developer.md"
    assert job_md.is_file()
    job_meta, job_body = parse_frontmatter(job_md.read_text(encoding="utf-8"))
    assert job_meta["id"] == "software-developer"
    assert job_meta["category"] == "IT-Engineer"
    assert "## Project Answers" in job_body
    assert "language" in job_body and "rust" in job_body

    assert not (proj / "skills").exists()
    assert (proj / ".omp" / "skills" / "start" / "SKILL.md").is_file()
    assert (proj / ".omp" / "skills" / "roast" / "SKILL.md").is_file()
    assert (proj / ".omp" / "skills" / "maintenance" / "SKILL.md").is_file()
    assert (proj / ".omp" / "skills" / "import-job" / "SKILL.md").is_file()
    for script in ("ml_common.py", "ml_maintenance.py", "ml_import_job.py"):
        assert (proj / "scripts" / script).is_file()
    assert (proj / "logs").is_dir()
    assert (proj / "research.md").is_file()

    # One project output only: models contribute inside it, never scaffold their own
    assert [p.name for p in tmp_path.iterdir()] == ["demo-app"]
    brief_a = (proj / "iterations" / "model-a.prompt.md").read_text(encoding="utf-8")
    brief_b = (proj / "iterations" / "model-b.prompt.md").read_text(encoding="utf-8")
    assert "model-a" in brief_a and "iterations/model-a.md" in brief_a
    assert "Parallel mode" in brief_a
    assert "model-b" in brief_b
    assert "Do NOT create a new project directory" in brief_a
    assert "plan.md" in brief_a
    assert "## Critique of base" in brief_a
    assert "## Open questions for the user" in brief_a
    assert "merge-report.md" in brief_a

    comparison = (proj / "comparison.md").read_text(encoding="utf-8")
    assert "| Criterion | Base | model-a | model-b |" in comparison
    report = (proj / "merge-report.md").read_text(encoding="utf-8")
    assert "What other models added to the base" in report
    assert "### model-a" in report and "### model-b" in report
    assert "What the primary agent changed in the base" in report

    manifest = _read_manifest(proj)
    assert manifest["project_name"] == "Demo App"
    assert manifest["agent"] == "omp"
    assert manifest["job"]["ref"] == "IT-Engineer/Software-Developer"
    assert manifest["job_answers"] == {
        "language": "rust",
        "testing": "thorough",
        "formal_verification": "yes",
        "git_target": "remote",
        "remote_url": "git@example.com:demo.git",
    }
    assert manifest["research"] is True
    assert manifest["quiz"] is True
    assert manifest["roast"] is True
    assert manifest["multi_model"] == {"enabled": True, "models": ["model-a", "model-b"], "mode": "parallel"}
    assert manifest["agent_output"] == ".omp/AGENTS.md"
    assert manifest["rules_file"] == ".omp/RULES.md"
    assert manifest["skills_dir"] == ".omp/skills"


def test_new_general_agent_rejects_multi_model(tmp_path: Path, capsys):
    rc = moonlander.main(
        [
            "new",
            "--name", "Nope",
            "--description", "d",
            "--job", "IT-Engineer/Software-Developer",
            "--agent", "general",
            "--multi-model", "yes",
            "--models", "a",
            "--out", str(tmp_path),
            "--yes",
        ]
    )
    assert rc == 2
    assert "supports_subagents" in capsys.readouterr().err
    assert not (tmp_path / "nope").exists()


def test_new_general_agent_without_multi_model(tmp_path: Path):
    rc = moonlander.main(
        [
            "new",
            "--name", "Plain",
            "--description", "d",
            "--agent", "general",
            "--job", "IT-Engineer/Software-Developer",
            "--out", str(tmp_path),
            "--yes",
        ]
    )
    assert rc == 0
    proj = tmp_path / "plain"
    manifest = _read_manifest(proj)
    assert manifest["multi_model"] == {"enabled": False, "models": [], "mode": None}
    assert manifest["roast"] is False
    assert not (proj / "iterations").exists()
    assert (proj / "AGENTS.md").is_file()
    assert (proj / "skills" / "start" / "SKILL.md").is_file()
    assert (proj / "skills" / "roast" / "SKILL.md").is_file()
    assert (proj / "skills" / "maintenance" / "SKILL.md").is_file()
    assert (proj / "skills" / "import-job" / "SKILL.md").is_file()


def test_new_sequential_mode_brief(tmp_path: Path):
    rc = moonlander.main(
        [
            "new",
            "--name", "Seq",
            "--description", "d",
            "--agent", "omp",
            "--multi-model", "yes",
            "--models", "m1,m2",
            "--mode", "sequential",
            "--out", str(tmp_path),
            "--yes",
        ]
    )
    assert rc == 0
    proj = tmp_path / "seq"
    assert _read_manifest(proj)["multi_model"]["mode"] == "sequential"
    brief = (proj / "iterations" / "m2.prompt.md").read_text(encoding="utf-8")
    assert "Sequential mode" in brief
    assert "Parallel mode" not in brief
    assert "Earlier model iterations" in brief
    assert not (proj / "jobs").exists()
    assert (proj / "comparison.md").is_file()
    assert (proj / "merge-report.md").is_file()
    assert [p.name for p in tmp_path.iterdir()] == ["seq"]


def test_new_rust_backend_merges_parent_job_and_skips_preset_question(tmp_path: Path):
    rc = moonlander.main(
        [
            "new",
            "--name", "Rust API",
            "--description", "d",
            "--agent", "general",
            "--job", "IT-Engineer/Rust-Backend-Developer",
            "--out", str(tmp_path),
            "--yes",
        ]
    )
    assert rc == 0
    proj = tmp_path / "rust-api"
    manifest = _read_manifest(proj)
    assert manifest["job"]["ref"] == "IT-Engineer/Rust-Backend-Developer"
    assert manifest["job"]["parents"] == [
        "IT-Engineer/Software-Developer",
        "IT-Engineer/Rust-Developer",
    ]
    answers = manifest["job_answers"]
    assert answers["language"] == "rust"
    assert answers["rust_toolchain"] == "stable"
    assert answers["backend_framework"] == "axum"
    assert answers["backend_database"] == "postgres"
    assert answers["testing"] == "unit"
    assert "language_other" not in answers

    job_md = proj / "jobs" / "IT-Engineer" / "Rust-Backend-Developer.md"
    meta, body = parse_frontmatter(job_md.read_text(encoding="utf-8"))
    assert meta["id"] == "rust-backend-developer"
    assert "parent" not in meta
    assert "answers" not in meta
    assert {q["id"] for q in meta["questions"]} >= {
        "language",
        "rust_toolchain",
        "backend_framework",
        "backend_database",
    }
    steps = extract_job_steps(body)
    keys = [" ".join(step.split()).lower() for step in steps]
    assert len(keys) == len(set(keys))
    assert "Clarify the scope" in "\n".join(steps)
    assert "Configure the `Cargo.toml`/workspace layout" in "\n".join(steps)
    assert "Define the HTTP/gRPC API contract" in "\n".join(steps)
    assert "## Project Answers" in body
    assert "language" in body and "rust" in body


def test_new_extensions_selection_merges_and_presets(tmp_path: Path):
    rc = moonlander.main(
        [
            "new",
            "--name", "Rust Lean",
            "--description", "d",
            "--agent", "general",
            "--job", "IT-Engineer/Rust-Developer",
            "--answer", "extensions=lean-testing",
            "--out", str(tmp_path),
            "--yes",
        ]
    )
    assert rc == 0
    proj = tmp_path / "rust-lean"
    manifest = _read_manifest(proj)
    assert manifest["job"]["ref"] == "IT-Engineer/Rust-Developer"
    assert manifest["job"]["refs"] == ["IT-Engineer/Rust-Developer"]
    assert manifest["job"]["parents"] == ["IT-Engineer/Software-Developer"]
    assert manifest["job"]["extensions"] == ["Lean-Testing"]
    answers = manifest["job_answers"]
    assert answers["language"] == "rust"
    assert answers["formal_verification"] == "yes"
    assert answers["rust_toolchain"] == "stable"
    assert answers["extensions"] == "lean-testing"
    job_md = proj / "jobs" / "IT-Engineer" / "Rust-Developer.md"
    meta, body = parse_frontmatter(job_md.read_text(encoding="utf-8"))
    assert meta["name"] == "Rust Developer"
    assert "extensions" not in meta
    assert {q["id"] for q in meta["questions"]} >= {"extensions", "language"}
    steps = extract_job_steps(body)
    keys = [" ".join(step.split()).lower() for step in steps]
    assert len(keys) == len(set(keys))
    assert "Pin the Lean 4 toolchain" in "\n".join(steps)
    assert "Configure the `Cargo.toml`/workspace layout" in "\n".join(steps)

    rc = moonlander.main(
        [
            "new",
            "--name", "Rust No Tests",
            "--description", "d",
            "--agent", "general",
            "--job", "IT-Engineer/Rust-Developer",
            "--answer", "extensions=no-testing",
            "--out", str(tmp_path),
            "--yes",
        ]
    )
    assert rc == 0
    no_tests = _read_manifest(tmp_path / "rust-no-tests")
    assert no_tests["job_answers"]["testing"] == "none"
    assert no_tests["job_answers"]["language"] == "rust"
    assert no_tests["job_answers"]["extensions"] == "no-testing"
    assert no_tests["job"]["extensions"] == ["No-Testing"]
    assert no_tests["job"]["refs"] == ["IT-Engineer/Rust-Developer"]


def test_new_conditional_questions(tmp_path: Path):
    rc = moonlander.main(
        [
            "new",
            "--name", "Local Only",
            "--description", "d",
            "--agent", "general",
            "--job", "IT-Engineer/Software-Developer",
            "--answer", "git_target=local",
            "--answer", "language=python",
            "--out", str(tmp_path),
            "--yes",
        ]
    )
    assert rc == 0
    answers = _read_manifest(tmp_path / "local-only")["job_answers"]
    assert answers["git_target"] == "local"
    assert "remote_url" not in answers
    assert "language_other" not in answers

    rc = moonlander.main(
        [
            "new",
            "--name", "Other Lang",
            "--description", "d",
            "--agent", "general",
            "--job", "IT-Engineer/Software-Developer",
            "--answer", "language=other",
            "--answer", "language_other=haskell",
            "--out", str(tmp_path),
            "--yes",
        ]
    )
    assert rc == 0
    answers = _read_manifest(tmp_path / "other-lang")["job_answers"]
    assert answers["language"] == "other"
    assert answers["language_other"] == "haskell"


def test_new_answers_json_file_and_bool_normalization(tmp_path: Path):
    answers_file = tmp_path / "answers.json"
    answers_file.write_text(
        json.dumps({"language": "go", "formal_verification": True, "testing": "thorough"}),
        encoding="utf-8",
    )
    rc = moonlander.main(
        [
            "new",
            "--name", "Json Answers",
            "--description", "d",
            "--agent", "general",
            "--job", "IT-Engineer/Software-Developer",
            "--answers-json", str(answers_file),
            "--out", str(tmp_path),
            "--yes",
        ]
    )
    assert rc == 0
    answers = _read_manifest(tmp_path / "json-answers")["job_answers"]
    assert answers["language"] == "go"
    assert answers["formal_verification"] == "yes"
    assert answers["testing"] == "thorough"


def test_new_choice_validation_error(tmp_path: Path, capsys):
    rc = moonlander.main(
        [
            "new",
            "--name", "Bad",
            "--description", "d",
            "--agent", "general",
            "--job", "IT-Engineer/Software-Developer",
            "--answer", "testing=extreme",
            "--out", str(tmp_path),
            "--yes",
        ]
    )
    assert rc == 2
    err = capsys.readouterr().err
    assert "testing" in err and "extreme" in err
    assert not (tmp_path / "bad").exists()


def test_new_required_job_question(tmp_path: Path, capsys):
    argv = [
        "new",
        "--name", "Dbg",
        "--description", "d",
        "--agent", "general",
        "--job", "IT-Engineer/Windows-Binary-Debugger",
        "--out", str(tmp_path),
        "--yes",
    ]
    assert moonlander.main(argv) == 2
    assert "binary_path" in capsys.readouterr().err
    assert moonlander.main(argv + ["--answer", "binary_path=C:/x.exe"]) == 0
    assert _read_manifest(tmp_path / "dbg")["job_answers"]["binary_path"] == "C:/x.exe"


def test_new_description_from_file_path(tmp_path: Path):
    desc_file = tmp_path / "brief.txt"
    desc_file.write_text("Description loaded from a file.\n", encoding="utf-8")
    rc = moonlander.main(
        [
            "new",
            "--name", "From File",
            "--description", str(desc_file),
            "--agent", "general",
            "--out", str(tmp_path / "out"),
            "--yes",
        ]
    )
    assert rc == 0
    proj = tmp_path / "out" / "from-file"
    manifest = _read_manifest(proj)
    assert manifest["project_description"] == "Description loaded from a file."
    assert manifest["description_source"] == "file"
    assert "Description loaded from a file." in (proj / "AGENTS.md").read_text(encoding="utf-8")


def test_new_description_file_flag(tmp_path: Path):
    desc_file = tmp_path / "brief.md"
    desc_file.write_text("Flagged file description.", encoding="utf-8")
    rc = moonlander.main(
        [
            "new",
            "--name", "Flagged",
            "--description-file", str(desc_file),
            "--agent", "general",
            "--out", str(tmp_path),
            "--yes",
        ]
    )
    assert rc == 0
    assert _read_manifest(tmp_path / "flagged")["description_source"] == "file"


def test_new_existing_dir_requires_force(tmp_path: Path, capsys):
    argv = [
        "new",
        "--name", "Twice",
        "--description", "d",
        "--agent", "general",
        "--out", str(tmp_path),
        "--yes",
    ]
    assert moonlander.main(argv) == 0
    assert moonlander.main(argv) == 2
    assert "already exists" in capsys.readouterr().err
    assert moonlander.main(argv + ["--force"]) == 0


def test_new_defaults_output_to_projects_dir(root_copy: Path):
    rc = moonlander.main(
        [
            "--root", str(root_copy),
            "new",
            "--name", "Default Out",
            "--description", "d",
            "--agent", "general",
            "--yes",
        ]
    )
    assert rc == 0
    assert (root_copy / "projects" / "default-out" / ".moonlander.json").is_file()
    assert not (Path.cwd() / "default-out").exists()


def test_new_creates_custom_category_directory(tmp_path: Path, root_copy: Path):
    cat_dir = root_copy / "templates" / "jobs" / "Custom-Category"
    cat_dir.mkdir(parents=True)
    (cat_dir / "My-Job.md").write_text(
        "---\n"
        "id: my-job\n"
        "category: Custom-Category\n"
        "name: My Job\n"
        "description: A custom job.\n"
        "questions:\n"
        "  - id: mode\n"
        "    prompt: Mode?\n"
        "    type: choice\n"
        "    choices: [fast, safe]\n"
        "    default: safe\n"
        "---\n"
        "# My Job\n\n1. Do the thing for {{project_name}}.\n",
        encoding="utf-8",
    )
    rc = moonlander.main(
        [
            "--root", str(root_copy),
            "new",
            "--name", "Custom",
            "--description", "d",
            "--agent", "general",
            "--job", "Custom-Category/My-Job",
            "--answer", "mode=fast",
            "--out", str(tmp_path),
            "--yes",
        ]
    )
    assert rc == 0
    job_md = tmp_path / "custom" / "jobs" / "Custom-Category" / "My-Job.md"
    assert job_md.is_file()
    text = job_md.read_text(encoding="utf-8")
    assert "Do the thing for Custom." in text
    assert "`fast`" in text


def test_new_missing_name_and_description_errors(tmp_path: Path, capsys):
    assert moonlander.main(["new", "--description", "d", "--out", str(tmp_path), "--yes"]) == 2
    assert "--name" in capsys.readouterr().err
    assert moonlander.main(["new", "--name", "X", "--out", str(tmp_path), "--yes"]) == 2
    assert "--description" in capsys.readouterr().err


class _EofStdin:
    def isatty(self):
        return True

    def readline(self):
        return ""

    def read(self):
        return ""


def test_new_interactive_flow_with_scripted_stdin(tmp_path: Path, monkeypatch, capsys):
    # PTY-like session whose stdin hits EOF: prompts degrade to defaults.
    monkeypatch.setattr("sys.stdin", _EofStdin())
    rc = moonlander.main(
        [
            "new",
            "--name", "Eof Flow",
            "--description", "d",
            "--job", "IT-Engineer/Software-Developer",
            "--agent", "general",
            "--out", str(tmp_path),
        ]
    )
    assert rc == 0
    manifest = _read_manifest(tmp_path / "eof-flow")
    assert manifest["job_answers"]["testing"] == "unit"
    assert manifest["research"] is False
