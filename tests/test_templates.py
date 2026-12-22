from pathlib import Path

import pytest

from ml_common import TemplateError
from ml_templates import (
    apply_extensions,
    detect_agent,
    extract_job_steps,
    get_agent,
    get_job,
    get_jobs,
    job_ref,
    list_agents,
    list_extensions,
    list_jobs,
    select_agent,
)


def test_list_agents(repo_root: Path):
    agents = {a.id: a for a in list_agents(repo_root)}
    assert {"general", "omp", "claude", "hermes", "opencode"} <= set(agents)
    assert agents["general"].supports_subagents is False
    assert agents["omp"].supports_subagents is True
    assert agents["omp"].output == ".omp/AGENTS.md"
    assert agents["omp"].defaults["rules_file"] == ".omp/RULES.md"
    assert agents["omp"].skills_dir == ".omp/skills"
    assert agents["claude"].output == ".claude/CLAUDE.md"
    assert agents["claude"].defaults["rules_file"] == ".claude/rules/rules.md"
    assert agents["claude"].skills_dir == ".claude/skills"
    assert agents["hermes"].output == ".hermes.md"
    assert agents["hermes"].skills_dir == ".hermes/skills"
    assert agents["opencode"].output == "AGENTS.md"
    assert agents["opencode"].skills_dir == ".opencode/skills"


def test_select_agent_explicit_detect_and_fallback(repo_root: Path):
    assert select_agent(repo_root, "omp").id == "omp"
    assert select_agent(repo_root, env={"OMP_AGENT_ID": "1"}).id == "omp"
    assert select_agent(repo_root, env={"CLAUDECODE": "1"}).id == "claude"
    assert select_agent(repo_root, env={}).id == "general"
    assert detect_agent(repo_root, env={}) is None
    with pytest.raises(TemplateError, match="unknown agent"):
        get_agent(repo_root, "nope")


def test_list_jobs_and_categories(repo_root: Path):
    jobs = list_jobs(repo_root)
    refs = {job_ref(j) for j in jobs}
    assert "IT-Engineer/Software-Developer" in refs
    assert "Finance/Finance-Advisor" in refs
    assert "Creative-Writing/Short-Novel" in refs
    assert "Documentation/Technical-Writer" in refs
    assert "Lean-Testing" not in refs
    assert "No-Testing" not in refs
    assert {j.category for j in jobs} >= {"IT-Engineer", "Finance", "Creative-Writing", "Documentation"}
    for j in jobs:
        assert j.path.parent.name == j.category
        assert j.category == j.meta["category"]
    extensions = list_extensions(repo_root)
    assert {ext.path.stem for ext in extensions} == {"Lean-Testing", "No-Testing"}
    assert all(ext.kind == "extension" for ext in extensions)


def test_get_job_by_ref_and_bare_id(repo_root: Path):
    assert get_job(repo_root, "IT-Engineer/Software-Developer").id == "software-developer"
    assert get_job(repo_root, "software-developer").category == "IT-Engineer"
    with pytest.raises(TemplateError, match="unknown job"):
        get_job(repo_root, "IT-Engineer/does-not-exist")


def test_parent_job_chain_merges_steps_questions_and_presets(repo_root: Path):
    job = get_job(repo_root, "IT-Engineer/Rust-Backend-Developer")
    assert job.id == "rust-backend-developer"
    assert job.chain == [
        "IT-Engineer/Software-Developer",
        "IT-Engineer/Rust-Developer",
        "IT-Engineer/Rust-Backend-Developer",
    ]
    assert job.preset_answers == {"language": "rust"}
    qids = [q["id"] for q in job.questions]
    for expected in (
        "language",
        "testing",
        "formal_verification",
        "git_target",
        "rust_toolchain",
        "backend_framework",
        "backend_database",
    ):
        assert expected in qids
    steps = extract_job_steps(job.body)
    keys = [" ".join(step.split()).lower() for step in steps]
    assert len(keys) == len(set(keys))
    body = "\n".join(steps)
    assert "Clarify the scope" in body
    assert "Configure the `Cargo.toml`/workspace layout" in body
    assert "Define the HTTP/gRPC API contract" in body


def test_extensions_are_inherited_and_apply_to_jobs(repo_root: Path):
    job = get_job(repo_root, "IT-Engineer/Rust-Developer")
    assert job.available_extensions == ["No-Testing", "Lean-Testing"]
    assert job.questions[0]["id"] == "extensions"
    assert job.questions[0]["type"] == "multi"
    assert job.questions[0]["choices"] == ["no-testing", "lean-testing"]

    lean = apply_extensions(repo_root, job, "lean-testing")
    assert lean.selected_extensions == ["Lean-Testing"]
    assert lean.preset_answers == {"language": "rust", "formal_verification": "yes"}
    steps = extract_job_steps(lean.body)
    keys = [" ".join(step.split()).lower() for step in steps]
    assert len(keys) == len(set(keys))
    body = "\n".join(steps)
    assert "Configure the `Cargo.toml`/workspace layout" in body
    assert "Pin the Lean 4 toolchain" in body

    no_tests = apply_extensions(repo_root, job, "no-testing")
    assert no_tests.preset_answers == {"language": "rust", "testing": "none"}
    assert "when `testing` is not `none`" in no_tests.body

    backend = get_job(repo_root, "IT-Engineer/Rust-Backend-Developer")
    assert backend.available_extensions == job.available_extensions


def test_multiple_jobs_still_merge(repo_root: Path):
    job = get_jobs(repo_root, ["IT-Engineer/Rust-Developer", "IT-Engineer/Code-Reviewer"])
    assert job.refs == ["IT-Engineer/Rust-Developer", "IT-Engineer/Code-Reviewer"]
    assert job.name == "Rust Developer + Code Reviewer"
    assert job.parents == ["IT-Engineer/Software-Developer"]
    assert job.available_extensions == ["No-Testing", "Lean-Testing"]
    body = "\n".join(extract_job_steps(job.body))
    assert "Configure the `Cargo.toml`/workspace layout" in body
    assert "Do not modify the reviewed code unless asked." in body


def test_parent_job_cycle_and_duplicate_step_dedupe(root_copy: Path):
    jobs_dir = root_copy / "templates" / "jobs" / "IT-Engineer"
    (jobs_dir / "Cycle-A.md").write_text(
        "---\nid: cycle-a\ncategory: IT-Engineer\nname: Cycle A\nparent: IT-Engineer/Cycle-B\n---\n"
        "# Cycle A\n\n## Steps\n1. A step.\n",
        encoding="utf-8",
    )
    (jobs_dir / "Cycle-B.md").write_text(
        "---\nid: cycle-b\ncategory: IT-Engineer\nname: Cycle B\nparent: IT-Engineer/Cycle-A\n---\n"
        "# Cycle B\n\n## Steps\n1. B step.\n",
        encoding="utf-8",
    )
    with pytest.raises(TemplateError, match="parent cycle"):
        get_job(root_copy, "IT-Engineer/Cycle-A")

    (jobs_dir / "Parent-Repeat.md").write_text(
        "---\nid: parent-repeat\ncategory: IT-Engineer\nname: Parent Repeat\n---\n"
        "# Parent Repeat\n\n## Steps\n1. Shared step.\n2. Parent only.\n",
        encoding="utf-8",
    )
    (jobs_dir / "Child-Repeat.md").write_text(
        "---\nid: child-repeat\ncategory: IT-Engineer\nname: Child Repeat\n"
        "parent: IT-Engineer/Parent-Repeat\n---\n"
        "# Child Repeat\n\n## Steps\n1. Shared step.\n2. Child only.\n",
        encoding="utf-8",
    )
    merged = get_job(root_copy, "IT-Engineer/Child-Repeat")
    assert extract_job_steps(merged.body) == ["Shared step.", "Parent only.", "Child only."]


def test_code_reviewer_job_is_standalone_and_lightweight(repo_root: Path):
    job = get_job(repo_root, "IT-Engineer/Code-Reviewer")
    assert job.parent is None
    assert job.parents == []
    assert [q["id"] for q in job.questions] == [
        "review_target",
        "target_path",
        "base_ref",
        "focus",
        "depth",
        "spec_path",
        "report_format",
    ]
    by_id = {q["id"]: q for q in job.questions}
    assert by_id["base_ref"]["when"] == "review_target=diff"
    assert by_id["report_format"]["choices"] == ["markdown", "json"]
    steps = extract_job_steps(job.body)
    assert len(steps) == 8
    assert "Do not modify the reviewed code unless asked." in steps[-1]


def test_software_developer_questions(repo_root: Path):
    job = get_job(repo_root, "IT-Engineer/Software-Developer")
    qids = [q["id"] for q in job.questions]
    assert qids == [
        "extensions",
        "language",
        "language_other",
        "testing",
        "formal_verification",
        "git_target",
        "remote_url",
    ]
    assert job.questions[0]["type"] == "multi"
    assert job.questions[0]["choices"] == ["no-testing", "lean-testing"]
    q = {q["id"]: q for q in job.questions}
    assert "other" in q["language"]["choices"]
    assert q["formal_verification"]["type"] == "bool"
    assert q["git_target"]["choices"] == ["local", "remote", "none"]
    assert q["remote_url"]["when"] == "git_target=remote"


def test_doctor_ok(repo_root: Path, capsys):
    import moonlander

    assert moonlander.main(["--root", str(repo_root), "doctor"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("OK:")


def test_doctor_rejects_unknown_extension_in_mapping(root_copy: Path, capsys):
    import moonlander

    mapping = (
        root_copy / "templates" / "jobs" / "IT-Engineer" / "Software-Developer-Extensions.md"
    )
    mapping.write_text(
        mapping.read_text(encoding="utf-8").replace("Lean-Testing", "Missing"),
        encoding="utf-8",
    )
    assert moonlander.main(["--root", str(root_copy), "doctor"]) == 1
    out = capsys.readouterr().out
    assert "unknown extension template 'Missing'" in out


def test_doctor_rejects_nonstandard_job_names(root_copy: Path, capsys):
    import moonlander

    jobs_dir = root_copy / "templates" / "jobs" / "IT-Engineer"
    (jobs_dir / "bad-name.md").write_text(
        "---\nid: bad-name\ncategory: IT-Engineer\nname: Bad name\n"
        "description: x\n---\n# Bad\n\n## Steps\n1. x\n",
        encoding="utf-8",
    )
    assert moonlander.main(["--root", str(root_copy), "doctor"]) == 1
    out = capsys.readouterr().out
    assert "filename must be Title-Case-Hyphen" in out
    assert "name 'Bad name' must be 'Bad Name'" in out
