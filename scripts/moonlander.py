#!/usr/bin/env python3
"""MoonLander CLI — template-driven LLM agent project creator.

Subcommands:
    new         create a project from templates (interactive or fully flagged)
    list        agents | jobs | categories | questions --job Category/JobType
    install     install MoonLander skills into an agent's skills directory
    settings    show or update user install defaults
    apply-agent apply an agent template layout to an existing project
    import-job  import a job definition from an external agent project directory
    learn       mine logs for repeated patterns and promote to rules/skills
    doctor      validate templates, skills and scripts
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

# Allow running as `python scripts/moonlander.py` from any cwd.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from ml_common import (  # noqa: E402
    RENDER_KEYS,
    TITLE_CASE_HYPHEN_RE,
    QuestionError,
    TemplateError,
    placeholders_in,
    read_text,
    scripts_source_dir,
    template_root,
    title_case_hyphen,
)
from ml_import_job import import_command  # noqa: E402
from ml_install import install_skills  # noqa: E402
from ml_maintenance import learn_command  # noqa: E402
from ml_questions import (  # noqa: E402
    Questioner,
    condition_holds,
    load_answers_json,
    normalize_answer,
    parse_answer_pairs,
    resolve_job_questions,
)
from ml_scaffold import (  # noqa: E402
    apply_agent,
    configure_project,
    init_project,
    runbook,
    scaffold,
)
from ml_settings import (  # noqa: E402
    DEFAULT_SETTINGS,
    load_settings,
    reset_settings,
    settings_path,
    update_settings,
)
from ml_templates import (  # noqa: E402
    apply_extensions,
    extension_ref,
    extensions_file_for,
    get_agent,
    get_jobs,
    job_ref,
    jobs_dir,
    list_agents,
    list_extensions,
    list_jobs,
    load_job_extensions,
    parse_when,
    resolve_job,
    select_agent,
)


def _err(msg: str) -> None:
    print(f"error: {msg}", file=sys.stderr)


def _parse_yes_no(value: str) -> bool:
    low = value.strip().lower()
    if low in ("yes", "y", "true", "1", "on"):
        return True
    if low in ("no", "n", "false", "0", "off"):
        return False
    raise argparse.ArgumentTypeError(f"expected yes/no, got {value!r}")


def _split_job_refs(values: list[str] | None) -> list[str]:
    refs: list[str] = []
    for value in values or []:
        for part in str(value).split(","):
            part = part.strip()
            if part and part.lower() not in ("none", "no"):
                refs.append(part)
    return refs


def _read_description(args: argparse.Namespace, qr: Questioner) -> tuple[str, str]:
    """Return (description, source). Supports text, file path, or --description-file."""
    if args.description_file:
        path = Path(args.description_file)
        if not path.is_file():
            raise QuestionError(f"description file not found: {path}")
        return read_text(path).strip(), "file"
    if args.description is not None:
        raw = args.description.strip()
        try:
            path = Path(raw)
            if raw and "\n" not in raw and len(raw) < 260 and path.is_file():
                return read_text(path).strip(), "file"
        except OSError:
            pass
        return raw, "text"
    if not qr.interactive:
        raise QuestionError("--description or --description-file is required")
    raw = qr.text(
        "Simple description of the project (text, or path to a file to read from):",
        required=True,
    )
    try:
        path = Path(raw)
        if "\n" not in raw and len(raw) < 260 and path.is_file():
            return read_text(path).strip(), "file"
    except OSError:
        pass
    return raw, "text"


def _collect_planning(
    args: argparse.Namespace,
    root: Path,
    qr: Questioner,
    agent: Any,
) -> tuple[Any, dict[str, str], bool, dict[str, Any], bool, bool]:
    """Collect job/planning answers (job, job_answers, research, multi_model, quiz, roast)."""
    # Job type(s)
    if args.job is None:
        raw_jobs = qr.text(
            "Job type(s) (Category/JobType, comma-separated, or 'none')?",
            default="none",
        )
        job_refs = _split_job_refs([raw_jobs])
    else:
        job_refs = _split_job_refs(args.job)
    job = get_jobs(root, job_refs) if job_refs else None

    # Multi-model approach decision (round 1, only when the agent supports subagents)
    multi_model: dict[str, Any] = {"enabled": False, "models": [], "mode": None}
    mm_choice = False
    if agent.supports_subagents:
        mm_choice = args.multi_model
        if mm_choice is None:
            mm_choice = qr.yes_no(
                "Use other models to create the project too and compare them?", default=False
            )
    elif args.multi_model:
        raise QuestionError(
            f"--multi-model is not supported by agent template {agent.id!r} "
            "(supports_subagents: false)"
        )

    # Research (round 2)
    if args.research is not None:
        research = args.research
    else:
        research = qr.yes_no(
            "Research the topic on the internet before creating the project?", default=False
        )

    # Multi-model details (round 2, only if round 1 chose multi-model)
    if agent.supports_subagents and mm_choice:
        models = [m.strip() for m in (args.models or "").split(",") if m.strip()]
        if not models:
            if not qr.interactive:
                raise QuestionError("--models is required when --multi-model yes")
            raw_models = qr.text("Which models? (comma-separated)", required=True)
            models = [m.strip() for m in raw_models.split(",") if m.strip()]
            if not models:
                raise QuestionError("at least one model is required")
        if args.mode is not None:
            mode = args.mode
        else:
            mode = qr.choice(
                "Run the models parallel or one after the other?",
                ["parallel", "sequential"],
                "parallel",
            )
        multi_model = {"enabled": True, "models": models, "mode": mode}

    # Quiz after first iteration (round 2)
    if args.quiz is not None:
        quiz = args.quiz
    else:
        quiz = qr.yes_no(
            "After the first iteration, do you want to be quizzed about the project more in-depth?",
            default=False,
        )

    # Technical plan roast after the plan is created (round 2)
    if args.roast is not None:
        roast = args.roast
    else:
        roast = qr.yes_no(
            "After the plan is created, run the roast skill to technically review it?",
            default=False,
        )

    # Job-specific questions (extension selection first, then job/extension questions)
    explicit: dict[str, str] = {}
    if args.answers_json:
        explicit.update(load_answers_json(args.answers_json))
    explicit.update(parse_answer_pairs(args.answer or []))
    job_answers: dict[str, str] = {}
    if job:
        ext_question = next((q for q in job.questions if q["id"] == "extensions"), None)
        selected_extensions = ""
        if ext_question is not None:
            ext_answers = resolve_job_questions(
                [ext_question],
                explicit,
                questioner=qr,
            )
            selected_extensions = ext_answers.get("extensions", "")
            if selected_extensions:
                explicit["extensions"] = selected_extensions
            job = apply_extensions(root, job, selected_extensions)
        merged_provided = dict(job.preset_answers)
        merged_provided.update(explicit)
        questions = [
            q
            for q in job.questions
            if not (ext_question is not None and q["id"] == "extensions")
        ]
        job_answers = resolve_job_questions(
            questions,
            merged_provided,
            questioner=qr,
        )
        if selected_extensions:
            job_answers["extensions"] = selected_extensions
    else:
        job_answers = {}
    return job, job_answers, research, multi_model, quiz, roast


def cmd_new(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve() if args.root else template_root()
    qr = Questioner(interactive=sys.stdin.isatty(), assume_yes=args.yes)
    agent_id = args.agent or getattr(args, "agent_name", None)

    # Simple init mode: `moonlander new --agent omp` (or `moonlander new omp`)
    # initializes the current directory as an empty MoonLander project. The agent
    # then runs the moonlander skill to ask the project questions and configure it.
    if not (args.name or "").strip():
        if (
            args.description is not None
            or args.description_file
            or args.job
            or args.multi_model is not None
            or args.research is not None
            or args.quiz is not None
            or args.roast is not None
            or args.answer
            or args.answers_json
            or args.models
            or args.mode
        ):
            raise QuestionError(
                "--name is required when using description/job/planning options; "
                "run `moonlander new --agent <id>` in an empty directory to initialize a project"
            )
        agent = select_agent(root, agent_id)
        target = Path(args.out).resolve() if args.out else Path.cwd().resolve()
        name = target.name or "project"
        description, description_source = "", "text"
        try:
            out_dir, _manifest = init_project(
                root=root,
                project_dir=target,
                name=name,
                description=description,
                description_source=description_source,
                agent=agent,
                force=args.force,
            )
        except FileExistsError as exc:
            _err(str(exc))
            return 2
        print(f"Initialized empty project at: {out_dir}")
        print(f"Agent: {agent.id}")
        print("Next: open this directory in your agent and run the moonlander skill (OMP: /skill:moonlander).")
        return 0

    agent = select_agent(root, agent_id)
    name = (args.name or "").strip()
    description, description_source = _read_description(args, qr)
    job, job_answers, research, multi_model, quiz, roast = _collect_planning(args, root, qr, agent)

    out_root = Path(args.out).resolve() if args.out else root / "projects"
    try:
        out_dir, manifest = scaffold(
            root=root,
            out_root=out_root,
            name=name,
            description=description,
            description_source=description_source,
            agent=agent,
            job=job,
            job_answers=job_answers,
            research=research,
            multi_model=multi_model,
            quiz=quiz,
            roast=roast,
            force=args.force,
        )
    except FileExistsError as exc:
        _err(str(exc))
        return 2

    for line in runbook(manifest, out_dir):
        print(line)
    return 0


def cmd_configure(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve() if args.root else template_root()
    qr = Questioner(interactive=sys.stdin.isatty(), assume_yes=args.yes)
    project = Path(args.project).resolve() if args.project else Path.cwd().resolve()
    manifest_path = project / ".moonlander.json"
    if not manifest_path.is_file():
        _err(f"not a MoonLander project (missing .moonlander.json): {project}")
        return 2
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    agent_id = args.agent or manifest.get("agent")
    if agent_id:
        agent = get_agent(root, str(agent_id))
    else:
        agent = select_agent(root, None)
    name = (args.name or "").strip() or str(manifest.get("project_name") or project.name)
    existing_description = str(manifest.get("project_description") or "")
    description_source = str(manifest.get("description_source") or "text")
    if args.description_file or args.description is not None:
        description, description_source = _read_description(args, qr)
    else:
        description = existing_description
        if not description and qr.interactive:
            description, description_source = _read_description(args, qr)
    job, job_answers, research, multi_model, quiz, roast = _collect_planning(args, root, qr, agent)
    try:
        out_dir, manifest = configure_project(
            root=root,
            project_dir=project,
            name=name,
            description=description,
            description_source=description_source,
            agent=agent,
            job=job,
            job_answers=job_answers,
            research=research,
            multi_model=multi_model,
            quiz=quiz,
            roast=roast,
            force=args.force,
        )
    except (FileNotFoundError, FileExistsError) as exc:
        _err(str(exc))
        return 2
    for line in runbook(manifest, out_dir):
        print(line)
    return 0


def cmd_install(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve() if args.root else template_root()
    settings = load_settings()
    agent_id = args.agent or settings.get("default_agent") or None
    if agent_id:
        agent = get_agent(root, agent_id)
    else:
        agent = select_agent(root, None)
    scope = args.scope or settings.get("scope") or "project"
    link = settings.get("link", False) if args.link is None else args.link
    project = Path(args.project).resolve() if args.project else Path.cwd()
    try:
        result = install_skills(
            root=root,
            agent=agent,
            scope=scope,
            project_dir=project,
            skills_dir=args.skills_dir,
            skills=args.skill,
            link=bool(link),
            force=args.force,
            dry_run=args.dry_run,
        )
    except (TemplateError, OSError) as exc:
        _err(str(exc))
        return 2
    verb = "Would install" if result["dry_run"] else "Installed"
    print(
        f"{verb} {len(result['written'])} skill(s) into {result['skills_dir']} "
        f"(agent={result['agent']}, scope={result['scope']}, "
        f"mode={'link' if result['link'] else 'copy'})"
    )
    for rel in result["written"]:
        print(f"  {'would write' if result['dry_run'] else 'wrote'} {rel}")
    for rel in result["skipped"]:
        print(f"  skipped {rel} (exists; use --force to overwrite)")
    return 0


def cmd_settings(args: argparse.Namespace) -> int:
    path = settings_path()
    if args.reset:
        path, data = reset_settings(path)
        if not args.json:
            print(f"Reset settings: {path}")
    elif args.set:
        try:
            for pair in args.set:
                if "=" in pair:
                    key, value = pair.split("=", 1)
                    if key.strip() == "default_agent" and value.strip():
                        root = Path(args.root).resolve() if args.root else template_root()
                        get_agent(root, value.strip())
            path, data = update_settings(args.set, path)
        except TemplateError as exc:
            _err(str(exc))
            return 2
        if not args.json:
            print(f"Updated settings: {path}")
    else:
        try:
            data = load_settings(path)
        except TemplateError as exc:
            _err(str(exc))
            return 2
    if args.json:
        print(json.dumps(data, indent=2))
        return 0
    print(f"settings: {path}")
    for key in DEFAULT_SETTINGS:
        value = data.get(key, DEFAULT_SETTINGS[key])
        if isinstance(value, bool):
            value = "true" if value else "false"
        print(f"{key}: {value if value != '' else '(auto)'}")
    return 0


def cmd_apply_agent(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve() if args.root else template_root()
    agent = get_agent(root, args.agent)
    project = Path(args.project).resolve()
    try:
        result = apply_agent(
            root=root,
            project_dir=project,
            agent=agent,
            force=args.force,
        )
    except (FileNotFoundError, TemplateError) as exc:
        _err(str(exc))
        return 2
    print(f"Applied agent {agent.id} to {project}")
    for rel in result["written"]:
        print(f"  wrote {rel}")
    for rel in result["skipped"]:
        print(f"  skipped {rel} (exists; use --force to overwrite)")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve() if args.root else template_root()
    what = args.what
    if what == "agents":
        for a in list_agents(root):
            flags = []
            flags.append("subagents" if a.supports_subagents else "no-subagents")
            if a.detect_env:
                flags.append("env=" + ",".join(a.detect_env))
            print(f"{a.id}\t{a.output}\t{' '.join(flags)}")
    elif what == "jobs":
        for j in list_jobs(root):
            parent = f"\tparent={j.parent}" if j.parent else ""
            print(f"{job_ref(j)}\t{j.name}\t{j.description}{parent}")
    elif what == "extensions":
        if args.job:
            job_refs = _split_job_refs(args.job)
            if not job_refs:
                raise QuestionError("list extensions --job requires at least one job ref")
            job = get_jobs(root, job_refs)
            if not job.available_extensions:
                print(f"{job_ref(job)}: (no extensions)")
                return 0
            by_ref = {extension_ref(ext): ext for ext in list_extensions(root)}
            for ref in job.available_extensions:
                ext = by_ref.get(ref)
                if ext:
                    print(f"{ref}\t{ext.id}\t{ext.name}\t{ext.description}")
            return 0
        for ext in list_extensions(root):
            print(f"{extension_ref(ext)}\t{ext.id}\t{ext.name}\t{ext.description}")
    elif what == "categories":
        seen: set[str] = set()
        for j in list_jobs(root):
            if j.category not in seen:
                seen.add(j.category)
                print(j.category)
    elif what == "questions":
        job_refs = _split_job_refs(args.job)
        if not job_refs:
            raise QuestionError("list questions requires --job Category/JobType")
        job = get_jobs(root, job_refs)
        if not job.questions:
            print(f"{job_ref(job)}: (no job-specific questions)")
            return 0
        for q in job.questions:
            if q["id"] in job.preset_answers:
                continue
            when = q.get("when")
            if when:
                parsed = parse_when(str(when))
                if parsed and parsed[0] in job.preset_answers:
                    if not condition_holds(str(when), job.preset_answers):
                        continue
            meta = [f"type={q['type']}"]
            if q["choices"]:
                meta.append("choices=" + ",".join(q["choices"]))
            if q.get("default") not in (None, ""):
                meta.append(f"default={q['default']}")
            if q.get("when"):
                meta.append(f"when={q['when']}")
            if q.get("required"):
                meta.append("required")
            print(f"{q['id']}\t{q['prompt']}\t{' '.join(meta)}")
    else:
        raise QuestionError(f"unknown list target {what!r}")
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve() if args.root else template_root()
    problems: list[str] = []
    allowed = set(RENDER_KEYS)

    agents = list_agents(root)
    if not agents:
        problems.append("no agent templates in templates/agents/")
    ids: set[str] = set()
    for a in agents:
        if a.id in ids:
            problems.append(f"duplicate agent id {a.id!r}")
        ids.add(a.id)
        if not a.output:
            problems.append(f"agent {a.id}: empty output filename")
        if not a.skills_dir:
            problems.append(f"agent {a.id}: empty skills_dir")
        install = a.meta.get("install")
        if install is not None:
            if not isinstance(install, dict):
                problems.append(f"agent {a.id}: `install` must be a mapping")
            else:
                for key in ("project_skills_dir", "user_skills_dir"):
                    if key in install and not str(install.get(key) or "").strip():
                        problems.append(f"agent {a.id}: install.{key} must be non-empty")
        for ph in sorted(placeholders_in(a.body) - allowed):
            problems.append(f"agent {a.id}: unknown placeholder {{{{{ph}}}}}")
    if "general" not in ids:
        problems.append("templates/agents/general.md (fallback) is missing")

    jobs = list_jobs(root)
    if not jobs:
        problems.append("no job templates in templates/jobs/")
    for j in jobs:
        if j.path.parent.name != j.category:
            problems.append(f"job {j.path}: category {j.category!r} does not match directory {j.path.parent.name!r}")
        stem = j.path.stem
        expected_type = title_case_hyphen(stem)
        if not TITLE_CASE_HYPHEN_RE.match(stem):
            problems.append(
                f"job {j.path}: filename must be Title-Case-Hyphen (e.g. Code-Reviewer.md)"
            )
        if j.id != expected_type.lower():
            problems.append(f"job {stem}: id {j.id!r} must be {expected_type.lower()!r}")
        expected_name = expected_type.replace("-", " ")
        if j.name != expected_name:
            problems.append(f"job {stem}: name {j.name!r} must be {expected_name!r}")
        for ph in sorted(placeholders_in(j.body) - allowed):
            problems.append(f"job {job_ref(j)}: unknown placeholder {{{{{ph}}}}}")
        try:
            effective = resolve_job(jobs, j, root=root)
        except TemplateError as exc:
            problems.append(f"job {job_ref(j)}: {exc}")
            continue
        for q in effective.questions:
            if q["id"] not in effective.preset_answers:
                continue
            try:
                normalize_answer(q, effective.preset_answers[q["id"]])
            except QuestionError as exc:
                problems.append(f"job {job_ref(j)}: preset answer {exc}")

    extensions: list = []
    try:
        extensions = list_extensions(root)
    except TemplateError as exc:
        problems.append(f"extensions: {exc}")
    ext_ids: set[str] = set()
    for ext in extensions:
        stem = ext.path.stem
        expected_type = title_case_hyphen(stem)
        if not TITLE_CASE_HYPHEN_RE.match(stem):
            problems.append(
                f"extension {ext.path}: filename must be Title-Case-Hyphen (e.g. Lean-Testing.md)"
            )
        if ext.id != expected_type.lower():
            problems.append(f"extension {stem}: id {ext.id!r} must be {expected_type.lower()!r}")
        expected_name = expected_type.replace("-", " ")
        if ext.name != expected_name:
            problems.append(f"extension {stem}: name {ext.name!r} must be {expected_name!r}")
        if ext.id in ext_ids:
            problems.append(f"duplicate extension id {ext.id!r}")
        ext_ids.add(ext.id)
        if ext.parent:
            problems.append(f"extension {extension_ref(ext)}: extensions cannot declare a parent")
        for ph in sorted(placeholders_in(ext.body) - allowed):
            problems.append(f"extension {extension_ref(ext)}: unknown placeholder {{{{{ph}}}}}")

    ext_by_ref = {extension_ref(ext): ext for ext in extensions}
    for j in jobs:
        try:
            effective = resolve_job(jobs, j, root=root)
        except TemplateError:
            continue
        for ext_ref in effective.available_extensions:
            ext = ext_by_ref.get(ext_ref)
            if ext is None:
                continue
            try:
                apply_extensions(root, effective, ext.id)
            except TemplateError as exc:
                problems.append(f"job {job_ref(j)} extension {ext_ref}: {exc}")

    for j in jobs:
        ext_path = extensions_file_for(j)
        if j.extensions_enabled:
            try:
                load_job_extensions(root, j)
            except TemplateError as exc:
                problems.append(f"job {job_ref(j)}: {exc}")
        elif ext_path.exists():
            problems.append(
                f"job {job_ref(j)}: {ext_path.name} exists but job does not declare `extensions: true`"
            )
    if jobs_dir(root).is_dir():
        for cat_dir in sorted(p for p in jobs_dir(root).iterdir() if p.is_dir()):
            for p in sorted(cat_dir.glob("*-Extensions.md")):
                base_name = p.name[: -len("-Extensions.md")]
                if not p.with_name(f"{base_name}.md").is_file():
                    problems.append(
                        f"extension file {p}: no matching job template {base_name}.md"
                    )

    for skill in (
        "moonlander",
        "catalog",
        "convert-agent",
        "record-example",
        "start",
        "roast",
        "maintenance",
        "import-job",
    ):
        if not (root / "skills" / skill / "SKILL.md").is_file():
            problems.append(f"missing skills/{skill}/SKILL.md")
    script_source = scripts_source_dir(root)
    for script in (
        "ml_common.py",
        "ml_templates.py",
        "ml_questions.py",
        "ml_scaffold.py",
        "ml_maintenance.py",
        "ml_import_job.py",
        "ml_settings.py",
        "ml_install.py",
        "moonlander.py",
    ):
        if not (script_source / script).is_file():
            problems.append(f"missing scripts/{script}")
    if not (root / "templates" / "rules" / "base.md").is_file():
        problems.append("missing templates/rules/base.md")

    if problems:
        for p in problems:
            print(f"FAIL: {p}")
        return 1
    print(
        f"OK: {len(agents)} agents, {len(jobs)} jobs, "
        f"{len(extensions)} extensions, skills and scripts present"
    )
    return 0


def cmd_import(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve() if args.root else template_root()
    return import_command(
        from_dir=args.from_dir,
        file=args.file,
        category=args.category,
        name=args.name,
        into=args.into,
        root=root,
        force=args.force,
        list_only=args.list,
        all_sources=args.all_sources,
    )


def cmd_learn(args: argparse.Namespace) -> int:
    return learn_command(
        args.project,
        args.logs,
        min_count=args.min_count,
        apply=args.apply,
        dry_run=args.dry_run,
        force=args.force,
        json_out=args.json,
    )


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="moonlander", description="Template-driven LLM agent project creator.")
    p.add_argument("--root", default=None, help=argparse.SUPPRESS)
    sub = p.add_subparsers(dest="command")

    # new
    new = sub.add_parser(
        "new",
        help="initialize an empty project for an agent, or create a full project with --name",
    )
    new.add_argument(
        "agent_name",
        nargs="?",
        default=None,
        help="agent template id for empty init (same as --agent)",
    )
    new.add_argument("--name", default=None, help="project name (full project creation)")
    new.add_argument("--description", default=None, help="project description text or path to a file")
    new.add_argument("--description-file", default=None, help="read project description from this file")
    new.add_argument("--research", type=_parse_yes_no, default=None, metavar="yes|no",
                     help="research the topic on the internet before creating")
    new.add_argument("--multi-model", type=_parse_yes_no, default=None, metavar="yes|no",
                     help="use other models too and compare (requires supports_subagents)")
    new.add_argument("--models", default=None, help="comma-separated model ids (with --multi-model yes)")
    new.add_argument("--mode", choices=("parallel", "sequential"), default=None,
                     help="run models in parallel or one after the other")
    new.add_argument("--quiz", type=_parse_yes_no, default=None, metavar="yes|no",
                     help="quiz the user in-depth after the first iteration")
    new.add_argument("--roast", type=_parse_yes_no, default=None, metavar="yes|no",
                     help="run the roast skill on plan.md after the plan is created")
    new.add_argument(
        "--job",
        action="append",
        default=None,
        metavar="Category/JobType",
        help="job template ref (repeatable or comma-separated; or 'none')",
    )
    new.add_argument("--agent", default=None, help="agent template id (default: detect, else general)")
    new.add_argument("--answer", action="append", default=[], metavar="KEY=VALUE",
                     help="job-specific question answer (repeatable)")
    new.add_argument("--answers-json", default=None, metavar="FILE|JSON",
                     help="job-specific answers as a JSON object (file path or inline)")
    new.add_argument("--out", default=None, help="output directory (default: <MoonLander>/projects)")
    new.add_argument("--force", action="store_true", help="overwrite an existing target directory")
    new.add_argument("--yes", action="store_true", help="accept defaults for unanswered optional questions")
    new.set_defaults(func=cmd_new)

    # configure
    cfg = sub.add_parser(
        "configure",
        help="configure an initialized MoonLander project in place (job, answers, plan stubs)",
    )
    cfg.add_argument("--project", default=".", help="initialized project directory")
    cfg.add_argument("--name", default=None, help="override project name")
    cfg.add_argument("--description", default=None, help="project description text or path to a file")
    cfg.add_argument("--description-file", default=None, help="read project description from this file")
    cfg.add_argument("--research", type=_parse_yes_no, default=None, metavar="yes|no",
                     help="research the topic on the internet before creating")
    cfg.add_argument("--multi-model", type=_parse_yes_no, default=None, metavar="yes|no",
                     help="use other models too and compare (requires supports_subagents)")
    cfg.add_argument("--models", default=None, help="comma-separated model ids (with --multi-model yes)")
    cfg.add_argument("--mode", choices=("parallel", "sequential"), default=None,
                     help="run models in parallel or one after the other")
    cfg.add_argument("--quiz", type=_parse_yes_no, default=None, metavar="yes|no",
                     help="quiz the user in-depth after the first iteration")
    cfg.add_argument("--roast", type=_parse_yes_no, default=None, metavar="yes|no",
                     help="run the roast skill on plan.md after the plan is created")
    cfg.add_argument(
        "--job",
        action="append",
        default=None,
        metavar="Category/JobType",
        help="job template ref (repeatable or comma-separated; or 'none')",
    )
    cfg.add_argument("--agent", default=None, help="override agent template id")
    cfg.add_argument("--answer", action="append", default=[], metavar="KEY=VALUE",
                     help="job-specific question answer (repeatable)")
    cfg.add_argument("--answers-json", default=None, metavar="FILE|JSON",
                     help="job-specific answers as a JSON object (file path or inline)")
    cfg.add_argument("--force", action="store_true", help="overwrite existing generated assets")
    cfg.add_argument("--yes", action="store_true", help="accept defaults for unanswered optional questions")
    cfg.set_defaults(func=cmd_configure)

    # list
    ls = sub.add_parser("list", help="list templates")
    ls.add_argument("what", choices=("agents", "jobs", "extensions", "categories", "questions"))
    ls.add_argument(
        "--job",
        action="append",
        default=None,
        metavar="Category/JobType",
        help="job ref(s) for `list questions`/`list extensions` (repeatable or comma-separated)",
    )
    ls.set_defaults(func=cmd_list)

    # install
    ins = sub.add_parser(
        "install",
        help="install MoonLander skills into an agent's skills directory",
    )
    ins.add_argument("--agent", default=None, help="agent template id (default: settings or detected)")
    ins.add_argument("--scope", choices=("project", "user"), default=None,
                     help="project or user scope (default: settings, else project)")
    ins.add_argument("--project", default=None,
                     help="project directory for --scope project (default: current directory)")
    ins.add_argument("--skills-dir", default=None,
                     help="explicit destination skills directory (overrides agent/scope)")
    ins.add_argument("--skill", action="append", default=None, metavar="NAME",
                     help="install only this skill (repeatable)")
    ins.add_argument("--link", action="store_true", default=None,
                     help="link skill directories instead of copying")
    ins.add_argument("--no-link", dest="link", action="store_false", default=None,
                     help="copy skill directories (override settings)")
    ins.add_argument("--force", action="store_true", help="overwrite existing skill directories")
    ins.add_argument("--dry-run", action="store_true", help="show what would change without writing")
    ins.set_defaults(func=cmd_install)

    # settings
    st = sub.add_parser("settings", help="show or update user install defaults")
    st.add_argument("--set", action="append", default=None, metavar="KEY=VALUE",
                    help="set a setting (repeatable): default_agent, scope, link")
    st.add_argument("--reset", action="store_true", help="reset settings to defaults")
    st.add_argument("--json", action="store_true", help="print settings as JSON")
    st.set_defaults(func=cmd_settings)

    # apply-agent
    aa = sub.add_parser(
        "apply-agent",
        help="apply an agent template layout to an existing project (e.g. add .omp/ for OMP)",
    )
    aa.add_argument("--project", default=".", help="existing MoonLander project directory")
    aa.add_argument("--agent", required=True, help="agent template id to apply")
    aa.add_argument("--force", action="store_true", help="overwrite existing agent files")
    aa.set_defaults(func=cmd_apply_agent)

    # import-job
    imp = sub.add_parser("import-job", help="import a job definition from an external agent project directory")
    imp.add_argument("--from", dest="from_dir", required=True)
    imp.add_argument("--file", default=None)
    imp.add_argument("--category", default=None)
    imp.add_argument("--name", default=None)
    imp.add_argument("--into", default=None)
    imp.add_argument("--force", action="store_true")
    imp.add_argument("--list", action="store_true")
    imp.add_argument("--all", dest="all_sources", action="store_true")
    imp.set_defaults(func=cmd_import)

    # learn
    learn = sub.add_parser("learn", help="mine logs for repeated patterns and promote to rules/skills")
    learn.add_argument("--project", default=".")
    learn.add_argument("--logs", default=None)
    learn.add_argument("--min-count", type=int, default=2)
    learn.add_argument("--json", action="store_true")
    learn.add_argument("--apply", default=None)
    learn.add_argument("--dry-run", action="store_true")
    learn.add_argument("--force", action="store_true")
    learn.set_defaults(func=cmd_learn)

    # doctor
    doc = sub.add_parser("doctor", help="validate templates, skills and scripts")
    doc.set_defaults(func=cmd_doctor)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 2
    try:
        return int(args.func(args))
    except (QuestionError, TemplateError) as exc:
        _err(str(exc))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
