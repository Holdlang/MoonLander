"""Generate a project tree from MoonLander templates."""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from ml_common import (
    VERSION,
    TemplateError,
    dump_frontmatter,
    render,
    scripts_source_dir,
    slugify,
    template_root,
    today,
    write_text,
)
from ml_templates import AgentTemplate, JobTemplate, get_jobs, job_ref

SKILLS_COPIED = ("moonlander", "catalog", "start", "roast", "maintenance", "import-job")
SCRIPTS_COPIED = ("ml_common.py", "ml_maintenance.py", "ml_import_job.py")

DEFAULT_RULES = """# Rules — {{project_name}}

These rules are persistent. Learned rules are appended here by `skills/maintenance`.

## Core
- Keep changes scoped to the task; do not rewrite unrelated code.
- Verify before claiming done: run the checks that cover the change.
- Never fabricate output; mark unverified claims.
- Record recurring corrections here so they are not repeated.
"""


def compact_questions(questions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Drop empty/False question fields so generated job front-matter stays readable."""
    out: list[dict[str, Any]] = []
    for q in questions:
        d: dict[str, Any] = {"id": q["id"], "prompt": q["prompt"], "type": q["type"]}
        if q.get("choices"):
            d["choices"] = q["choices"]
        if q.get("default") not in (None, ""):
            d["default"] = q["default"]
        if q.get("required"):
            d["required"] = True
        if q.get("when"):
            d["when"] = q["when"]
        out.append(d)
    return out


def format_job_answers(job: JobTemplate | None, answers: dict[str, str]) -> str:
    """Render the job answers as a markdown block (empty string when none)."""
    if not job or not answers:
        return ""
    qmap = {q["id"]: q for q in job.questions}
    lines = ["## Project Answers", ""]
    for key, value in answers.items():
        prompt = str(qmap.get(key, {}).get("prompt") or key)
        if value == "":
            lines.append(f"- **{key}** — {prompt}: _(empty)_")
        else:
            lines.append(f"- **{key}** — {prompt}: `{value}`")
    return "\n".join(lines) + "\n"


def build_render_values(
    *,
    project_name: str,
    description: str,
    agent: AgentTemplate,
    job: JobTemplate | None,
    job_answers: dict[str, str] | None,
    configured: bool = True,
) -> dict[str, str]:
    if job:
        job_steps_line = f"Job steps live in `jobs/{job.category}/{job.path.stem}.md`."
    elif configured:
        job_steps_line = "No job is selected; use the `moonlander` skill to configure this project."
    else:
        job_steps_line = "No job is configured yet; run the `moonlander` skill to configure this project."
    project_state = ""
    if not configured:
        project_state = (
            "## Project status\n\n"
            "This project is initialized but not configured yet. Run the `moonlander` skill "
            "(for OMP: `/skill:moonlander`) to choose the job, answer the project questions, "
            "and create the job file, rules, and plan. Do not implement the project before "
            "configuration.\n\n"
        )
    return {
        "project_name": project_name,
        "project_slug": slugify(project_name),
        "project_description": description,
        "date": today(),
        "agent_id": agent.id,
        "agent_output": agent.output,
        "skills_dir": agent.skills_dir,
        "job_id": job.id if job else "none",
        "job_type": job.path.stem if job else "none",
        "job_name": job.name if job else "Not configured yet",
        "job_category": job.category if job else "none",
        "rules_ref": str(agent.defaults.get("rules_file", "rules.md")),
        "job_answers_block": format_job_answers(job, job_answers or {}),
        "project_state": project_state,
        "job_steps_line": job_steps_line,
    }


def project_readme_text(values: dict[str, str], *, initialized: bool = False) -> str:
    """Short project synopsis plus how to start/configure it with skills."""
    if initialized:
        description = values["project_description"] or "No description yet."
        return (
            f"# {values['project_name']}\n\n"
            "## Synopsis\n\n"
            f"{description}\n\n"
            f"**Agent guide:** `{values['agent_output']}`\n"
            f"**Rules:** `{values['rules_ref']}`\n\n"
            "## Configure\n\n"
            "Open this directory in your agent and run the `moonlander` skill:\n\n"
            "- OMP: `/skill:moonlander`\n"
            "- Claude: `/moonlander`\n"
            "- Hermes: use the `moonlander` skill\n"
            "- OpenCode: use the `moonlander` skill\n"
            "- Other agents: ask to use the `moonlander` skill\n\n"
            "The skill asks the project and job questions, then creates the job file, rules,\n"
            "and plan. After configuration, type `start` to execute the project.\n"
        )
    return (
        f"# {values['project_name']}\n\n"
        "## Synopsis\n\n"
        f"{values['project_description']}\n\n"
        f"**Job:** {values['job_name']} (`{values['job_category']}` / `{values['job_type']}`)\n"
        f"**Agent guide:** `{values['agent_output']}`\n"
        f"**Rules:** `{values['rules_ref']}`\n\n"
        "## Start\n\n"
        "Open this directory in your agent and type:\n\n"
        "```text\n"
        "start\n"
        "```\n\n"
        "Or invoke the `start` skill directly:\n\n"
        "- OMP: `/skill:start`\n"
        "- Claude: `/start`\n"
        "- Hermes: use the installed `start` skill\n"
        "- OpenCode: use the `start` skill\n"
        "- Other agents: ask to use the `start` skill\n\n"
        "The `start` skill reads `.moonlander.json`, rules, the job file, and `plan.md`\n"
        "when present, then produces the project deliverable.\n"
    )


def _write_agent_guide(out_dir: Path, agent: AgentTemplate, values: dict[str, str]) -> None:
    agent_text = render(agent.body, values).lstrip("\n")
    if not agent_text.endswith("\n"):
        agent_text += "\n"
    write_text(out_dir / agent.output, agent_text)


def _write_rules(root: Path, out_dir: Path, values: dict[str, str], *, overwrite: bool = False) -> bool:
    rules_path = out_dir / values["rules_ref"]
    if rules_path.exists() and not overwrite:
        return False
    base_rules = root / "templates" / "rules" / "base.md"
    rules_text = base_rules.read_text(encoding="utf-8") if base_rules.is_file() else DEFAULT_RULES
    rules_text = render(rules_text, values)
    if not rules_text.endswith("\n"):
        rules_text += "\n"
    write_text(rules_path, rules_text)
    return True


def _copy_assets(
    root: Path,
    out_dir: Path,
    agent: AgentTemplate,
    values: dict[str, str],
    *,
    force: bool = False,
) -> None:
    for skill in SKILLS_COPIED:
        src = root / "skills" / skill / "SKILL.md"
        if not src.is_file():
            continue
        dst = out_dir / values["skills_dir"] / skill / "SKILL.md"
        if force or not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)

    script_source = scripts_source_dir(root)
    for script in SCRIPTS_COPIED:
        src = script_source / script
        if not src.is_file():
            continue
        dst = out_dir / "scripts" / script
        if force or not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)

    (out_dir / "logs").mkdir(parents=True, exist_ok=True)
    gitkeep = out_dir / "logs" / ".gitkeep"
    if force or not gitkeep.exists():
        write_text(gitkeep, "")


def _write_job_file(
    out_dir: Path,
    job: JobTemplate | None,
    values: dict[str, str],
    job_answers: dict[str, str],
) -> None:
    if not job:
        return
    job_body = render(job.body, values).lstrip("\n")
    answers_block = format_job_answers(job, job_answers)
    if answers_block:
        job_body = job_body.rstrip() + "\n\n" + answers_block
    if not job_body.endswith("\n"):
        job_body += "\n"
    meta = dict(job.meta)
    meta.pop("extensions", None)
    meta.pop("has_extensions", None)
    meta["id"] = job.id
    meta["category"] = job.category
    meta["name"] = job.name
    if not meta.get("description"):
        meta["description"] = job.description
    if not meta.get("triggers"):
        meta["triggers"] = job.triggers
    if "requires_research" not in meta:
        meta["requires_research"] = job.requires_research
    if job.questions:
        meta["questions"] = compact_questions(job.questions)
    write_text(
        out_dir / "jobs" / job.category / f"{job.path.stem}.md",
        dump_frontmatter(meta) + job_body,
    )


def _manifest_base(
    *,
    name: str,
    description: str,
    description_source: str,
    agent: AgentTemplate,
    values: dict[str, str],
    status: str,
) -> dict[str, Any]:
    return {
        "moonlander_version": VERSION,
        "project_name": name,
        "project_slug": slugify(name),
        "project_description": description,
        "description_source": description_source,
        "agent": agent.id,
        "agent_output": agent.output,
        "agent_supports_subagents": agent.supports_subagents,
        "job": None,
        "job_answers": {},
        "research": False,
        "multi_model": {"enabled": False, "models": [], "mode": None},
        "quiz": False,
        "roast": False,
        "rules_file": values["rules_ref"],
        "skills_dir": values["skills_dir"],
        "status": status,
        "created_at": today(),
    }


def _write_multi_model_artifacts(
    out_dir: Path,
    *,
    name: str,
    values: dict[str, str],
    job: JobTemplate | None,
    job_answers: dict[str, str],
    research: bool,
    multi_model: dict[str, Any],
) -> None:
    if not multi_model.get("enabled"):
        return
    iterations = out_dir / "iterations"
    iterations.mkdir(parents=True, exist_ok=True)
    brief_values = dict(values)
    brief_values["research"] = "yes" if research else "no"
    for model in multi_model.get("models") or []:
        mslug = slugify(model)
        brief = _multi_model_brief(
            model=model,
            values=brief_values,
            job=job,
            job_answers=job_answers,
            mode=str(multi_model.get("mode")),
            out_slug=mslug,
        )
        write_text(iterations / f"{mslug}.prompt.md", brief)
    models = list(multi_model.get("models") or [])
    header = "| Criterion | Base | " + " | ".join(str(m).replace("|", "\\|") for m in models) + " |"
    sep = "|---|" + "---|" * (len(models) + 1)
    rows = [
        "| Scope | | " + " | ".join("" for _ in models) + " |",
        "| Architecture / approach | | " + " | ".join("" for _ in models) + " |",
        "| Step-by-step plan | | " + " | ".join("" for _ in models) + " |",
        "| Risks | | " + " | ".join("" for _ in models) + " |",
        "| Verification | | " + " | ".join("" for _ in models) + " |",
    ]
    write_text(
        out_dir / "comparison.md",
        f"# Comparison — {name}\n\n"
        "Criteria matrix of the base `plan.md` against each `iterations/<model>.md`.\n"
        "All models contribute to the SAME project; no per-model project directories.\n\n"
        + "\n".join([header, sep, *rows])
        + "\n",
    )
    report = [
        f"# Merge Report — {name}",
        "",
        "Base: `plan.md` (primary agent draft). Final: `plan.md` (best merged, single project).",
        f"Models: {', '.join(str(m) for m in models)}.",
        "",
        "## What other models added to the base",
        "",
    ]
    for m in models:
        report += [
            f"### {m}",
            "- Added:",
            "- Adopted into plan.md:",
            "- Rejected / not merged (reason):",
            "",
        ]
    report += [
        "## What the primary agent changed in the base",
        "-",
        "",
        "## Final merge checklist",
        "- [ ] plan.md is the single merged plan (no per-model project directories)",
        "- [ ] comparison.md matrix filled",
        "- [ ] merge-report.md explains every adopted/rejected contribution",
        "",
    ]
    write_text(out_dir / "merge-report.md", "\n".join(report))


def init_project(
    *,
    root: Path | None = None,
    project_dir: Path | str,
    name: str,
    description: str = "",
    description_source: str = "text",
    agent: AgentTemplate,
    force: bool = False,
) -> tuple[Path, dict[str, Any]]:
    """Initialize an empty MoonLander project shell with agent configuration."""
    root = Path(root) if root else template_root()
    out_dir = Path(project_dir)
    if out_dir.exists():
        entries = [p for p in out_dir.iterdir() if p.name not in {".git", ".gitkeep"}]
        if entries and not force:
            raise FileExistsError(
                f"target project directory is not empty: {out_dir} (use --force to overwrite)"
            )
    out_dir.mkdir(parents=True, exist_ok=True)
    values = build_render_values(
        project_name=name,
        description=description,
        agent=agent,
        job=None,
        job_answers={},
        configured=False,
    )
    write_text(out_dir / "README.md", project_readme_text(values, initialized=True))
    _write_agent_guide(out_dir, agent, values)
    _write_rules(root, out_dir, values, overwrite=force)
    _copy_assets(root, out_dir, agent, values, force=force)
    manifest = _manifest_base(
        name=name,
        description=description,
        description_source=description_source,
        agent=agent,
        values=values,
        status="initialized",
    )
    write_text(out_dir / ".moonlander.json", json.dumps(manifest, indent=2) + "\n")
    return out_dir, manifest


def configure_project(
    *,
    root: Path | None = None,
    project_dir: Path | str,
    name: str | None = None,
    description: str | None = None,
    description_source: str | None = None,
    agent: AgentTemplate,
    job: JobTemplate | None = None,
    job_answers: dict[str, str] | None = None,
    research: bool = False,
    multi_model: dict[str, Any] | None = None,
    quiz: bool = False,
    roast: bool = False,
    force: bool = False,
) -> tuple[Path, dict[str, Any]]:
    """Configure an initialized project in place with job, answers, and planning stubs."""
    root = Path(root) if root else template_root()
    project = Path(project_dir)
    manifest_path = project / ".moonlander.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(
            f"not a MoonLander project (missing .moonlander.json): {project}"
        )
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    name = str(name or manifest.get("project_name") or project.name)
    if description is None:
        description = str(manifest.get("project_description") or "")
    if description_source is None:
        description_source = str(manifest.get("description_source") or "text")
    job_answers = dict(job_answers or {})
    multi_model = multi_model or {"enabled": False, "models": [], "mode": None}
    values = build_render_values(
        project_name=name,
        description=description,
        agent=agent,
        job=job,
        job_answers=job_answers,
        configured=True,
    )
    write_text(project / "README.md", project_readme_text(values))
    _write_agent_guide(project, agent, values)
    _write_rules(root, project, values, overwrite=False)
    _write_job_file(project, job, values, job_answers)
    _copy_assets(root, project, agent, values, force=force)

    manifest.update(
        {
            "project_name": name,
            "project_slug": slugify(name),
            "project_description": description,
            "description_source": description_source,
            "agent": agent.id,
            "agent_output": agent.output,
            "agent_supports_subagents": agent.supports_subagents,
            "job": (
                {
                    "category": job.category,
                    "id": job.id,
                    "type": job.path.stem,
                    "name": job.name,
                    "ref": job_ref(job),
                    "refs": list(job.refs) if job.refs else [job_ref(job)],
                    "parents": list(job.parents) if job.parents else [],
                    "extensions": list(job.selected_extensions) if job.selected_extensions else [],
                }
                if job
                else None
            ),
            "job_answers": job_answers,
            "research": bool(research),
            "multi_model": {
                "enabled": bool(multi_model.get("enabled")),
                "models": list(multi_model.get("models") or []),
                "mode": multi_model.get("mode") if multi_model.get("enabled") else None,
            },
            "quiz": bool(quiz),
            "roast": bool(roast),
            "rules_file": values["rules_ref"],
            "skills_dir": values["skills_dir"],
            "status": "configured",
        }
    )
    write_text(manifest_path, json.dumps(manifest, indent=2) + "\n")

    if research:
        write_text(
            project / "research.md",
            f"# Research — {name}\n\n"
            f"{description}\n\n"
            "> Filled by the agent's research step (web_search / read) before drafting.\n"
            "> Keep sources as links and separate facts from assumptions.\n",
        )
    _write_multi_model_artifacts(
        project,
        name=name,
        values=values,
        job=job,
        job_answers=job_answers,
        research=research,
        multi_model=multi_model,
    )
    return project, manifest


def _multi_model_brief(
    *,
    model: str,
    values: dict[str, str],
    job: JobTemplate | None,
    job_answers: dict[str, str],
    mode: str,
    out_slug: str,
) -> str:
    lines = [
        f"# Contribution brief — {values['project_name']} (model: {model})",
        "",
        "You are contributing to ONE existing project. Do NOT create a new project directory,",
        "do NOT run `moonlander.py new`, and do NOT edit any file except your own output:",
        f"`iterations/{out_slug}.md`.",
        "",
        "Read these files first:",
        "- `plan.md` — the base draft written by the primary agent (the merge target)",
        f"- `{values['rules_ref']}`",
        "- `.moonlander.json` (`agent_output` names the agent rules file)",
    ]
    if job:
        lines.append(f"- `jobs/{job.category}/{job.path.stem}.md` (job steps + project answers)")
    if values.get("research") == "yes":
        lines.append("- `research.md` (filled by the research step)")
    lines += [
        "",
        "## Project",
        f"Name: {values['project_name']}",
        f"Description: {values['project_description']}",
        "",
        "## Job",
        f"{values['job_category']}/{values['job_type']} — {values['job_name']}",
        "",
    ]
    if job_answers:
        lines.append("## Job answers")
        for k, v in job_answers.items():
            lines.append(f"- {k}: {v}")
        lines.append("")
    lines += [
        "## Your output",
        f"Write `iterations/{out_slug}.md` with exactly these sections:",
        "",
        "1. `## Critique of base` — errors, gaps and weak choices in `plan.md` (cite sections)",
        "2. `## Proposed additions` — concrete improvements the base lacks",
        "3. `## Concrete changes` — file-level edits you recommend for the merged project",
        "4. `## Risks` — what could go wrong with your suggestions",
        "5. `## Open questions for the user` — questions worth asking the user after the merge",
        "",
        "Be additive and specific. The primary agent merges the best of all iterations into the",
        "single `plan.md`, records your contribution in `merge-report.md`, and only then runs the",
        "in-depth quiz (drawing question ideas from `iterations/*.md` and `comparison.md`).",
        "",
    ]
    if mode == "sequential":
        lines += [
            "## Sequential mode",
            "Earlier model iterations in `iterations/` (ordered by filename) were written before yours.",
            "Read them, then critique, correct, and extend the base and those iterations.",
            "",
        ]
    else:
        lines += [
            "## Parallel mode",
            "Review the base `plan.md` independently; do not read other `iterations/*.md` files.",
            "",
        ]
    return "\n".join(lines)


def scaffold(
    *,
    root: Path | None = None,
    out_root: Path | str = ".",
    name: str,
    description: str,
    description_source: str = "text",
    agent: AgentTemplate,
    job: JobTemplate | None = None,
    job_answers: dict[str, str] | None = None,
    research: bool = False,
    multi_model: dict[str, Any] | None = None,
    quiz: bool = False,
    roast: bool = False,
    force: bool = False,
) -> tuple[Path, dict[str, Any]]:
    """Write the generated project tree and return (project_dir, manifest)."""
    root = Path(root) if root else template_root()
    job_answers = dict(job_answers or {})
    multi_model = multi_model or {"enabled": False, "models": [], "mode": None}
    slug = slugify(name)
    out_dir = Path(out_root) / slug

    if out_dir.exists() and any(out_dir.iterdir()) and not force:
        raise FileExistsError(f"target project directory already exists: {out_dir} (use --force to overwrite)")
    out_dir.mkdir(parents=True, exist_ok=True)

    values = build_render_values(
        project_name=name,
        description=description,
        agent=agent,
        job=job,
        job_answers=job_answers,
    )

    # Project README: short synopsis + how to start
    write_text(out_dir / "README.md", project_readme_text(values))

    # Agent rules file (AGENTS.md / CLAUDE.md / ...)
    agent_text = render(agent.body, values).lstrip("\n")
    if not agent_text.endswith("\n"):
        agent_text += "\n"
    write_text(out_dir / agent.output, agent_text)

    # rules.md
    base_rules = root / "templates" / "rules" / "base.md"
    rules_text = base_rules.read_text(encoding="utf-8") if base_rules.is_file() else DEFAULT_RULES
    rules_text = render(rules_text, values)
    if not rules_text.endswith("\n"):
        rules_text += "\n"
    write_text(out_dir / values["rules_ref"], rules_text)

    # Job definition under jobs/<Category>/<JobType>.md
    if job:
        job_body = render(job.body, values).lstrip("\n")
        answers_block = format_job_answers(job, job_answers)
        if answers_block:
            job_body = job_body.rstrip() + "\n\n" + answers_block
        if not job_body.endswith("\n"):
            job_body += "\n"
        meta = dict(job.meta)
        meta.pop("extensions", None)
        meta.pop("has_extensions", None)
        meta["id"] = job.id
        meta["category"] = job.category
        meta["name"] = job.name
        if not meta.get("description"):
            meta["description"] = job.description
        if not meta.get("triggers"):
            meta["triggers"] = job.triggers
        if "requires_research" not in meta:
            meta["requires_research"] = job.requires_research
        if job.questions:
            meta["questions"] = compact_questions(job.questions)
        write_text(
            out_dir / "jobs" / job.category / f"{job.path.stem}.md",
            dump_frontmatter(meta) + job_body,
        )

    # Skills copied into the agent's template-declared skills_dir
    # (e.g. `.omp/skills` for OMP, `skills/` for general/claude).
    for skill in SKILLS_COPIED:
        src = root / "skills" / skill / "SKILL.md"
        if src.is_file():
            dst = out_dir / values["skills_dir"] / skill / "SKILL.md"
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)

    # Released scripts needed by the copied skills
    script_source = scripts_source_dir(root)
    for script in SCRIPTS_COPIED:
        src = script_source / script
        if src.is_file():
            dst = out_dir / "scripts" / script
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)

    # Maintenance input directory
    (out_dir / "logs").mkdir(parents=True, exist_ok=True)
    write_text(out_dir / "logs" / ".gitkeep", "")

    manifest: dict[str, Any] = {
        "moonlander_version": VERSION,
        "project_name": name,
        "project_slug": slug,
        "project_description": description,
        "description_source": description_source,
        "agent": agent.id,
        "agent_output": agent.output,
        "agent_supports_subagents": agent.supports_subagents,
        "job": (
            {
                "category": job.category,
                "id": job.id,
                "type": job.path.stem,
                "name": job.name,
                "ref": job_ref(job),
                "refs": list(job.refs) if job.refs else [job_ref(job)],
                "parents": list(job.parents) if job.parents else [],
                "extensions": list(job.selected_extensions) if job.selected_extensions else [],
            }
            if job
            else None
        ),
        "job_answers": job_answers,
        "research": bool(research),
        "multi_model": {
            "enabled": bool(multi_model.get("enabled")),
            "models": list(multi_model.get("models") or []),
            "mode": multi_model.get("mode") if multi_model.get("enabled") else None,
        },
        "quiz": bool(quiz),
        "roast": bool(roast),
        "rules_file": values["rules_ref"],
        "skills_dir": values["skills_dir"],
        "status": "configured",
        "created_at": today(),
    }
    write_text(out_dir / ".moonlander.json", json.dumps(manifest, indent=2) + "\n")

    # Research stub
    if research:
        write_text(
            out_dir / "research.md",
            f"# Research — {name}\n\n"
            f"{description}\n\n"
            "> Filled by the agent's research step (web_search / read) before drafting.\n"
            "> Keep sources as links and separate facts from assumptions.\n",
        )

    # Multi-model briefs
    if manifest["multi_model"]["enabled"]:
        iterations = out_dir / "iterations"
        iterations.mkdir(parents=True, exist_ok=True)
        brief_values = dict(values)
        brief_values["research"] = "yes" if research else "no"
        for model in manifest["multi_model"]["models"]:
            mslug = slugify(model)
            brief = _multi_model_brief(
                model=model,
                values=brief_values,
                job=job,
                job_answers=job_answers,
                mode=str(manifest["multi_model"]["mode"]),
                out_slug=mslug,
            )
            write_text(iterations / f"{mslug}.prompt.md", brief)

        models = manifest["multi_model"]["models"]
        header = "| Criterion | Base | " + " | ".join(str(m).replace("|", "\\|") for m in models) + " |"
        sep = "|---|" + "---|" * (len(models) + 1)
        rows = [
            "| Scope | | " + " | ".join("" for _ in models) + " |",
            "| Architecture / approach | | " + " | ".join("" for _ in models) + " |",
            "| Step-by-step plan | | " + " | ".join("" for _ in models) + " |",
            "| Risks | | " + " | ".join("" for _ in models) + " |",
            "| Verification | | " + " | ".join("" for _ in models) + " |",
        ]
        write_text(
            out_dir / "comparison.md",
            f"# Comparison — {name}\n\n"
            "Criteria matrix of the base `plan.md` against each `iterations/<model>.md`.\n"
            "All models contribute to the SAME project; no per-model project directories.\n\n"
            + "\n".join([header, sep, *rows])
            + "\n",
        )
        report = [
            f"# Merge Report — {name}",
            "",
            "Base: `plan.md` (primary agent draft). Final: `plan.md` (best merged, single project).",
            f"Models: {', '.join(str(m) for m in models)}.",
            "",
            "## What other models added to the base",
            "",
        ]
        for m in models:
            report += [
                f"### {m}",
                "- Added:",
                "- Adopted into plan.md:",
                "- Rejected / not merged (reason):",
                "",
            ]
        report += [
            "## What the primary agent changed in the base",
            "-",
            "",
            "## Final merge checklist",
            "- [ ] plan.md is the single merged plan (no per-model project directories)",
            "- [ ] comparison.md matrix filled",
            "- [ ] merge-report.md explains every adopted/rejected contribution",
            "",
        ]
        write_text(out_dir / "merge-report.md", "\n".join(report))

    return out_dir, manifest


def apply_agent(
    *,
    root: Path | None = None,
    project_dir: Path | str,
    agent: AgentTemplate,
    force: bool = False,
) -> dict[str, Any]:
    """Apply an agent template layout to an existing project.

    Lets a project created with one agent template gain another agent's directory
    layout (for example `.omp/AGENTS.md`, `.omp/RULES.md`, `.omp/skills/` for OMP).
    Existing files are preserved unless `force=True`; rules are seeded from an
    existing root `rules.md` when present.
    """
    root = Path(root) if root else template_root()
    project = Path(project_dir)
    manifest_path = project / ".moonlander.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(
            f"not a MoonLander project (missing .moonlander.json): {project}"
        )
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    job: JobTemplate | None = None
    job_info = manifest.get("job")
    if isinstance(job_info, dict):
        refs = job_info.get("refs")
        if not isinstance(refs, list) or not refs:
            refs = [job_info["ref"]] if isinstance(job_info.get("ref"), str) else []
        try:
            if refs:
                job = get_jobs(root, [str(ref) for ref in refs])
        except TemplateError:
            job = None
    raw_answers = manifest.get("job_answers")
    job_answers = (
        {str(k): str(v) for k, v in raw_answers.items()}
        if isinstance(raw_answers, dict)
        else {}
    )
    initialized = manifest.get("status") == "initialized"
    values = build_render_values(
        project_name=str(manifest.get("project_name") or project.name),
        description=str(manifest.get("project_description") or ""),
        agent=agent,
        job=job,
        job_answers=job_answers,
        configured=not initialized,
    )

    written: list[str] = []
    skipped: list[str] = []

    readme_path = project / "README.md"
    if force or not readme_path.exists():
        write_text(readme_path, project_readme_text(values, initialized=initialized))
        written.append("README.md")
    else:
        skipped.append("README.md")

    agent_path = project / agent.output
    if force or not agent_path.exists():
        agent_text = render(agent.body, values).lstrip("\n")
        if not agent_text.endswith("\n"):
            agent_text += "\n"
        write_text(agent_path, agent_text)
        written.append(agent.output)
    else:
        skipped.append(agent.output)

    rules_rel = values["rules_ref"]
    rules_path = project / rules_rel
    if not rules_path.exists():
        existing_rules: Path | None = None
        old_rules_rel = manifest.get("rules_file")
        if isinstance(old_rules_rel, str) and old_rules_rel and old_rules_rel != rules_rel:
            candidate = project / old_rules_rel
            if candidate.is_file():
                existing_rules = candidate
        if existing_rules is None and rules_rel != "rules.md":
            candidate = project / "rules.md"
            if candidate.is_file():
                existing_rules = candidate
        if existing_rules is not None:
            rules_text = existing_rules.read_text(encoding="utf-8")
        else:
            base_rules = root / "templates" / "rules" / "base.md"
            rules_text = (
                base_rules.read_text(encoding="utf-8") if base_rules.is_file() else DEFAULT_RULES
            )
            rules_text = render(rules_text, values)
        if not rules_text.endswith("\n"):
            rules_text += "\n"
        write_text(rules_path, rules_text)
        written.append(rules_rel)
    else:
        skipped.append(rules_rel)

    for skill in SKILLS_COPIED:
        src = root / "skills" / skill / "SKILL.md"
        if not src.is_file():
            continue
        dst = project / agent.skills_dir / skill / "SKILL.md"
        rel = (Path(agent.skills_dir) / skill / "SKILL.md").as_posix()
        if force or not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            written.append(rel)
        else:
            skipped.append(rel)

    script_source = scripts_source_dir(root)
    for script in SCRIPTS_COPIED:
        src = script_source / script
        if not src.is_file():
            continue
        dst = project / "scripts" / script
        rel = f"scripts/{script}"
        if force or not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            written.append(rel)
        else:
            skipped.append(rel)

    logs = project / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    if not (logs / ".gitkeep").exists():
        write_text(logs / ".gitkeep", "")

    manifest["agent"] = agent.id
    manifest["agent_output"] = agent.output
    manifest["agent_supports_subagents"] = agent.supports_subagents
    manifest["rules_file"] = rules_rel
    manifest["skills_dir"] = values["skills_dir"]
    write_text(manifest_path, json.dumps(manifest, indent=2) + "\n")
    return {
        "project": str(project),
        "written": written,
        "skipped": skipped,
        "manifest": manifest,
    }


def runbook(manifest: dict[str, Any], out_dir: Path | str) -> list[str]:
    """Human/agent-readable next steps after scaffolding."""
    out_dir = Path(out_dir)
    steps: list[str] = [f"Project scaffolded at: {out_dir}"]
    n = 0
    if manifest["research"]:
        n += 1
        steps.append(f"{n}. Research: use web_search/read, write findings + sources to research.md")
    n += 1
    if manifest["multi_model"]["enabled"]:
        mm = manifest["multi_model"]
        mode = mm["mode"]
        prompts = ", ".join(f"iterations/{slugify(m)}.prompt.md" for m in mm["models"])
        steps.append(
            f"{n}. Base draft: write plan.md first (primary agent, single project). "
            f"Multi-model ({mode}): spawn one subagent per model using {prompts}; "
            "each writes ONLY iterations/<model>.md (adds to the base, no new project dirs). "
            "Then merge the best contributions into the single plan.md, fill comparison.md, "
            "and write merge-report.md (what each model added to the base, adopted/rejected, what you changed)."
        )
    else:
        steps.append(f"{n}. Draft: write plan.md following the job steps and rules")
    if manifest["quiz"]:
        n += 1
        steps.append(
            f"{n}. Quiz (AFTER the merge/draft): write questions.md with in-depth questions drawn from "
            "plan.md, comparison.md and iterations/*.md (open questions, risks, disagreements from other "
            "models), ask the user, then fold the answers into plan.md"
        )
    if manifest.get("roast"):
        n += 1
        steps.append(
            f"{n}. Roast (AFTER the plan is complete): run the roast skill on plan.md, "
            "write findings and user decisions to roast.md"
        )
    if manifest["job_answers"]:
        n += 1
        steps.append(
            f"{n}. Record job answers in plan.md/rules.md for the worker agent "
            "(do not implement the project here): "
            + ", ".join(f"{k}={v}" for k, v in manifest["job_answers"].items())
        )
    return steps
