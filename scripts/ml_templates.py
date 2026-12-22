"""Template discovery and selection (agents, jobs, job questions)."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ml_common import TemplateError, parse_frontmatter, read_text, slugify, template_root

QUESTION_TYPES = ("text", "choice", "multi", "multiselect", "bool", "int")


@dataclass
class AgentTemplate:
    id: str
    path: Path
    meta: dict[str, Any]
    body: str
    output: str
    supports_subagents: bool
    detect_env: list[str]
    defaults: dict[str, Any] = field(default_factory=dict)
    skills_dir: str = "skills"


@dataclass
class JobTemplate:
    id: str
    category: str
    path: Path
    meta: dict[str, Any]
    body: str
    name: str
    description: str
    triggers: list[str]
    requires_research: bool
    questions: list[dict[str, Any]]
    parent: str | None = None
    preset_answers: dict[str, str] = field(default_factory=dict)
    chain: list[str] = field(default_factory=list)
    refs: list[str] = field(default_factory=list)
    parents: list[str] = field(default_factory=list)
    kind: str = "job"
    extensions_enabled: bool = False
    available_extensions: list[str] = field(default_factory=list)
    selected_extensions: list[str] = field(default_factory=list)


def agents_dir(root: Path | None = None) -> Path:
    return (root or Path(__file__).resolve().parent.parent) / "templates" / "agents"


def jobs_dir(root: Path | None = None) -> Path:
    return (root or Path(__file__).resolve().parent.parent) / "templates" / "jobs"


def extensions_dir(root: Path | None = None) -> Path:
    return (root or Path(__file__).resolve().parent.parent) / "templates" / "extensions"


def extensions_file_for(job: JobTemplate) -> Path:
    return job.path.with_name(f"{job.path.stem}-Extensions.md")


def extension_ref(ext: JobTemplate) -> str:
    """Canonical extension ref: the flat extension file stem (e.g. `No-Testing`)."""
    return ext.path.stem


def _root_for_job(job: JobTemplate) -> Path:
    # <root>/templates/jobs/<Category>/<Job>.md -> <root>
    try:
        return job.path.resolve().parents[3]
    except IndexError:
        return template_root()


# --------------------------------------------------------------------------- #
# Agents
# --------------------------------------------------------------------------- #

def load_agent(path: Path) -> AgentTemplate:
    meta, body = parse_frontmatter(read_text(path))
    agent_id = str(meta.get("id") or path.stem)
    output = str(meta.get("output") or "AGENTS.md")
    env = meta.get("detect_env") or []
    if isinstance(env, str):
        env = [env]
    defaults = meta.get("defaults") or {}
    if not isinstance(defaults, dict):
        raise TemplateError(f"{path}: `defaults` must be a mapping")
    skills_dir = str(defaults.get("skills_dir") or meta.get("skills_dir") or "skills")
    return AgentTemplate(
        id=agent_id,
        path=path,
        meta=meta,
        body=body,
        output=output,
        supports_subagents=bool(meta.get("supports_subagents", False)),
        detect_env=[str(e) for e in env],
        defaults=defaults,
        skills_dir=skills_dir,
    )


def list_agents(root: Path | None = None) -> list[AgentTemplate]:
    d = agents_dir(root)
    if not d.is_dir():
        return []
    agents = [load_agent(p) for p in sorted(d.glob("*.md")) if not p.name.startswith(".")]
    return agents


def get_agent(root: Path | None, agent_id: str) -> AgentTemplate:
    agents = {a.id: a for a in list_agents(root)}
    if agent_id not in agents:
        raise TemplateError(
            f"unknown agent template {agent_id!r}; available: {', '.join(sorted(agents)) or '(none)'}"
        )
    return agents[agent_id]


def detect_agent(root: Path | None = None, env: dict[str, str] | None = None) -> str | None:
    env = os.environ if env is None else env
    for a in list_agents(root):
        if any(var and env.get(var) for var in a.detect_env):
            return a.id
    return None


def select_agent(
    root: Path | None = None,
    explicit: str | None = None,
    env: dict[str, str] | None = None,
) -> AgentTemplate:
    """Explicit id -> env detection -> general fallback."""
    if explicit:
        return get_agent(root, explicit)
    detected = detect_agent(root, env)
    if detected:
        return get_agent(root, detected)
    agents = {a.id: a for a in list_agents(root)}
    if "general" in agents:
        return agents["general"]
    if agents:
        return agents[sorted(agents)[0]]
    raise TemplateError("no agent templates found in templates/agents/")


# --------------------------------------------------------------------------- #
# Jobs
# --------------------------------------------------------------------------- #

def normalize_questions(
    raw: Any,
    *,
    source: str = "template",
    validate_refs: bool = True,
) -> list[dict[str, Any]]:
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise TemplateError(f"{source}: `questions` must be a list")
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in raw:
        if not isinstance(item, dict):
            raise TemplateError(f"{source}: each question must be a mapping, got {item!r}")
        qid = str(item.get("id") or "").strip()
        if not qid:
            raise TemplateError(f"{source}: question missing `id`")
        if qid in seen:
            raise TemplateError(f"{source}: duplicate question id {qid!r}")
        seen.add(qid)
        qtype = str(item.get("type") or "text")
        if qtype not in QUESTION_TYPES:
            raise TemplateError(f"{source}: question {qid!r} has unknown type {qtype!r}")
        choices = item.get("choices") or []
        if isinstance(choices, str):
            choices = [choices]
        choices = [str(c) for c in choices]
        if qtype in ("choice", "multi", "multiselect") and not choices:
            raise TemplateError(f"{source}: {qtype} question {qid!r} needs `choices`")
        q: dict[str, Any] = {
            "id": qid,
            "prompt": str(item.get("prompt") or qid),
            "type": qtype,
            "choices": choices,
            "default": item.get("default"),
            "required": bool(item.get("required", False)),
            "when": item.get("when"),
        }
        out.append(q)
    # Validate `when` syntax now; references may point to an inherited parent
    # question, so full reference validation happens after the job chain is merged.
    ids = {q["id"] for q in out}
    for q in out:
        when = q.get("when")
        if when is None:
            continue
        parsed = parse_when(str(when))
        if parsed is None:
            raise TemplateError(f"{source}: question {q['id']!r} has invalid `when`: {when!r}")
        if validate_refs:
            ref, _op, _val = parsed
            if ref not in ids:
                raise TemplateError(f"{source}: question {q['id']!r} `when` references unknown question {ref!r}")
    return out


def parse_when(expr: str) -> tuple[str, str, str] | None:
    """Parse `key=value` or `key!=value`."""
    for op in ("!=", "="):
        if op in expr:
            key, val = expr.split(op, 1)
            key, val = key.strip(), val.strip()
            if key:
                return key, op, val
    return None


def load_job(path: Path, category: str | None = None) -> JobTemplate:
    meta, body = parse_frontmatter(read_text(path))
    job_id = str(meta.get("id") or path.stem)
    cat = category or str(meta.get("category") or path.parent.name)
    name = str(meta.get("name") or job_id)
    description = str(meta.get("description") or "")
    triggers = meta.get("triggers") or []
    if isinstance(triggers, str):
        triggers = [triggers]
    parent_raw = meta.get("parent")
    if parent_raw is not None and not isinstance(parent_raw, str):
        raise TemplateError(f"{path}: `parent` must be a job reference string")
    parent = str(parent_raw).strip() if parent_raw else None
    answers_raw = meta.get("answers") or {}
    if not isinstance(answers_raw, dict):
        raise TemplateError(f"{path}: `answers` must be a mapping")
    preset_answers = {
        str(k): "" if v is None else str(v) for k, v in answers_raw.items()
    }
    questions = normalize_questions(
        meta.get("questions"), source=str(path), validate_refs=False
    )
    kind = str(meta.get("kind") or "job")
    extensions_raw = meta.get("extensions", meta.get("has_extensions", False))
    if not isinstance(extensions_raw, bool):
        raise TemplateError(f"{path}: `extensions` must be true or false")
    return JobTemplate(
        id=job_id,
        category=cat,
        path=path,
        meta=meta,
        body=body,
        name=name,
        description=description,
        triggers=[str(t) for t in triggers],
        requires_research=bool(meta.get("requires_research", False)),
        questions=questions,
        parent=parent,
        preset_answers=preset_answers,
        kind=kind,
        extensions_enabled=extensions_raw,
    )


def list_jobs(root: Path | None = None) -> list[JobTemplate]:
    base = jobs_dir(root)
    if not base.is_dir():
        return []
    jobs: list[JobTemplate] = []
    for cat_dir in sorted(p for p in base.iterdir() if p.is_dir()):
        if cat_dir.name.startswith("."):
            continue
        for p in sorted(cat_dir.glob("*.md")):
            if p.name.startswith("."):
                continue
            if p.name.endswith("-Extensions.md"):
                continue
            jobs.append(load_job(p, category=cat_dir.name))
    return jobs


def list_extensions(root: Path | None = None) -> list[JobTemplate]:
    """List flat extension templates (not regular jobs, not in the job catalog)."""
    base = extensions_dir(root)
    if not base.is_dir():
        return []
    out: list[JobTemplate] = []
    for p in sorted(base.glob("*.md")):
        if p.name.startswith("."):
            continue
        ext = load_job(p, category="extensions")
        if ext.kind != "extension":
            raise TemplateError(f"{p}: extension template must declare `kind: extension`")
        out.append(ext)
    return out


def _find_job_raw(jobs: list[JobTemplate], ref: str) -> JobTemplate:
    """Resolve `Category/JobType` or bare job id (must be unique) in a job list."""
    ref = ref.strip()
    if "/" in ref:
        cat, jid = ref.split("/", 1)
        cat_l = cat.lower()
        jid_l = jid.lower()
        for j in jobs:
            if j.category.lower() == cat_l and (j.id.lower() == jid_l or j.path.stem.lower() == jid_l):
                return j
    else:
        ref_l = ref.lower()
        matches = [j for j in jobs if j.id.lower() == ref_l or j.path.stem.lower() == ref_l]
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            names = ", ".join(f"{j.category}/{j.id}" for j in matches)
            raise TemplateError(f"job {ref!r} is ambiguous: {names}")
    available = ", ".join(f"{j.category}/{j.id}" for j in jobs) or "(none)"
    raise TemplateError(f"unknown job template {ref!r}; available: {available}")


def _find_extension_raw(extensions: list[JobTemplate], ref: str) -> JobTemplate:
    """Resolve an extension by flat ref/id/name (a legacy `Category/Name` is accepted)."""
    ref = ref.strip()
    target = (ref.rsplit("/", 1)[-1] if "/" in ref else ref).lower()
    matches = [
        ext
        for ext in extensions
        if ext.id.lower() == target
        or ext.path.stem.lower() == target
        or ext.name.lower() == target
    ]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        names = ", ".join(extension_ref(ext) for ext in matches)
        raise TemplateError(f"extension {ref!r} is ambiguous: {names}")
    available = ", ".join(extension_ref(ext) for ext in extensions) or "(none)"
    raise TemplateError(f"unknown extension template {ref!r}; available: {available}")


def load_job_extensions(root: Path | None, job: JobTemplate) -> list[JobTemplate]:
    """Load extension templates attached to one job via `<Job>-Extensions.md`."""
    if not job.extensions_enabled:
        return []
    path = extensions_file_for(job)
    if not path.is_file():
        raise TemplateError(
            f"{job_ref(job)}: `extensions: true` requires {path.name} next to the job template"
        )
    meta, _body = parse_frontmatter(read_text(path))
    declared_job = meta.get("job")
    if declared_job and str(declared_job).strip().lower() != job_ref(job).lower():
        raise TemplateError(
            f"{path.name}: `job: {declared_job}` does not match {job_ref(job)}"
        )
    raw = meta.get("extensions") or []
    if isinstance(raw, str):
        raw = [raw]
    if not isinstance(raw, list):
        raise TemplateError(f"{path.name}: `extensions` must be a list")
    all_extensions = list_extensions(root if root is not None else _root_for_job(job))
    out: list[JobTemplate] = []
    seen: set[str] = set()
    for ref in raw:
        ext = _find_extension_raw(all_extensions, str(ref))
        ext_ref = extension_ref(ext)
        if ext_ref not in seen:
            seen.add(ext_ref)
            out.append(ext)
    return out


_NUMBERED_STEP_RE = re.compile(r"^\s*\d+\.\s+(.*)$")


def extract_job_steps(body: str) -> list[str]:
    """Extract numbered steps from a job template's `## Steps` section."""
    steps: list[str] = []
    in_steps = False
    current: str | None = None
    for line in body.splitlines():
        stripped = line.strip()
        if stripped.lower().startswith("## steps"):
            in_steps = True
            continue
        if in_steps and line.startswith("## "):
            break
        if not in_steps:
            continue
        match = _NUMBERED_STEP_RE.match(line)
        if match:
            if current is not None:
                steps.append(current.rstrip())
            current = match.group(1).strip()
        elif current is not None and stripped:
            current += "\n" + line.rstrip()
    if current is not None:
        steps.append(current.rstrip())
    return steps


def _step_key(step: str) -> str:
    return re.sub(r"\s+", " ", step.strip()).lower()


def merge_job_steps(chain: list[JobTemplate]) -> list[str]:
    """Merge parent -> child steps, dropping repeated steps (first occurrence wins)."""
    merged: list[str] = []
    seen: set[str] = set()
    for job in chain:
        for step in extract_job_steps(job.body):
            key = _step_key(step)
            if key and key not in seen:
                seen.add(key)
                merged.append(step)
    return merged


def render_merged_job_body(name: str, steps: list[str]) -> str:
    lines = [f"# {name} — {{{{project_name}}}}", "", "## Steps"]
    for number, step in enumerate(steps, 1):
        parts = step.splitlines()
        lines.append(f"{number}. {parts[0]}")
        lines.extend(parts[1:])
    return "\n".join(lines) + "\n"


def merge_job_questions(chain: list[JobTemplate]) -> list[dict[str, Any]]:
    """Merge parent -> child questions; a child question with the same id overrides."""
    merged: list[dict[str, Any]] = []
    positions: dict[str, int] = {}
    for job in chain:
        for question in job.questions:
            qid = question["id"]
            if qid in positions:
                merged[positions[qid]] = question
            else:
                positions[qid] = len(merged)
                merged.append(question)
    ids = set(positions)
    for question in merged:
        when = question.get("when")
        if when is None:
            continue
        parsed = parse_when(str(when))
        if parsed is None:
            raise TemplateError(
                f"{job_ref(chain[-1])}: question {question['id']!r} has invalid `when`: {when!r}"
            )
        ref, _op, _val = parsed
        if ref not in ids:
            raise TemplateError(
                f"{job_ref(chain[-1])}: question {question['id']!r} `when` references unknown question {ref!r}"
            )
    return merged


def _extension_question(extensions: list[JobTemplate]) -> dict[str, Any]:
    return {
        "id": "extensions",
        "prompt": "Select extensions to apply (comma-separated ids, or 'none')?",
        "type": "multi",
        "choices": [ext.id for ext in extensions],
        "default": "",
        "required": False,
        "when": None,
    }


def _available_extensions_for_chain(
    root: Path | None, chain: list[JobTemplate]
) -> list[JobTemplate]:
    out: list[JobTemplate] = []
    seen: set[str] = set()
    for item in chain:
        for ext in load_job_extensions(root, item):
            ref = extension_ref(ext)
            if ref not in seen:
                seen.add(ref)
                out.append(ext)
    return out


def resolve_job(
    jobs: list[JobTemplate], job: JobTemplate, root: Path | None = None
) -> JobTemplate:
    """Resolve a job's parent chain and return one effective merged job."""
    chain = [job]
    seen = {job_ref(job)}
    current = job
    while current.parent:
        try:
            parent = _find_job_raw(jobs, current.parent)
        except TemplateError as exc:
            raise TemplateError(
                f"{job_ref(job)}: parent {current.parent!r} not found"
            ) from exc
        parent_ref = job_ref(parent)
        if parent_ref in seen:
            cycle = " -> ".join([job_ref(j) for j in chain] + [parent_ref])
            raise TemplateError(f"{job_ref(job)}: parent cycle detected: {cycle}")
        seen.add(parent_ref)
        chain.insert(0, parent)
        current = parent

    questions = merge_job_questions(chain)
    root = Path(root) if root is not None else _root_for_job(job)
    ext_templates = _available_extensions_for_chain(root, chain)
    if ext_templates:
        if any(q["id"] == "extensions" for q in questions):
            raise TemplateError(
                f"{job_ref(job)}: question id 'extensions' is reserved for extension selection"
            )
        ext_ids = [ext.id for ext in ext_templates]
        if len(ext_ids) != len(set(ext_ids)):
            raise TemplateError(f"{job_ref(job)}: duplicate extension ids in extension set")
        questions = [_extension_question(ext_templates), *questions]
    preset_answers: dict[str, str] = {}
    for item in chain:
        preset_answers.update(item.preset_answers)
    question_ids = {q["id"] for q in questions}
    for qid in preset_answers:
        if qid not in question_ids:
            raise TemplateError(
                f"{job_ref(job)}: preset answer {qid!r} does not match any question"
            )

    meta = dict(job.meta)
    meta.pop("parent", None)
    meta.pop("answers", None)
    if questions:
        meta["questions"] = questions
    else:
        meta.pop("questions", None)
    if len(chain) > 1:
        steps = merge_job_steps(chain)
        body = render_merged_job_body(job.name, steps) if steps else job.body
    else:
        body = job.body
    chain_refs = [job_ref(item) for item in chain]
    return JobTemplate(
        id=job.id,
        category=job.category,
        path=job.path,
        meta=meta,
        body=body,
        name=job.name,
        description=job.description,
        triggers=list(job.triggers),
        requires_research=any(item.requires_research for item in chain),
        questions=questions,
        parent=job.parent,
        preset_answers=preset_answers,
        chain=chain_refs,
        refs=[chain_refs[-1]],
        parents=chain_refs[:-1],
        kind=job.kind,
        extensions_enabled=job.extensions_enabled,
        available_extensions=[extension_ref(ext) for ext in ext_templates],
    )


def get_job(root: Path | None, ref: str) -> JobTemplate:
    """Resolve `Category/JobType` or bare job id (must be unique), merging parents."""
    jobs = list_jobs(root)
    job = _find_job_raw(jobs, ref)
    return resolve_job(jobs, job, root=root)


def get_jobs(root: Path | None, refs: list[str]) -> JobTemplate:
    """Resolve and merge one or more selected job templates into one effective job."""
    if not refs:
        raise TemplateError("at least one job reference is required")
    jobs = list_jobs(root)
    resolved: list[JobTemplate] = []
    seen: set[str] = set()
    for ref in refs:
        effective = resolve_job(jobs, _find_job_raw(jobs, ref), root=root)
        ref_id = job_ref(effective)
        if ref_id in seen:
            continue
        seen.add(ref_id)
        resolved.append(effective)
    if len(resolved) == 1:
        return resolved[0]

    steps: list[str] = []
    seen_steps: set[str] = set()
    for job in resolved:
        for step in extract_job_steps(job.body):
            key = _step_key(step)
            if key and key not in seen_steps:
                seen_steps.add(key)
                steps.append(step)

    questions = merge_job_questions(resolved)
    available_extensions: list[str] = []
    for job in resolved:
        for ref in job.available_extensions:
            if ref not in available_extensions:
                available_extensions.append(ref)
    ext_templates: list[JobTemplate] = []
    if available_extensions:
        all_extensions = list_extensions(root)
        ext_templates = [
            _find_extension_raw(all_extensions, ref) for ref in available_extensions
        ]
        # Each resolved job may already carry the synthetic extension question.
        questions = [q for q in questions if q["id"] != "extensions"]
        questions = [_extension_question(ext_templates), *questions]
    preset_answers: dict[str, str] = {}
    for job in resolved:
        preset_answers.update(job.preset_answers)
    question_ids = {q["id"] for q in questions}
    for qid in preset_answers:
        if qid not in question_ids:
            raise TemplateError(
                f"{job_ref(resolved[0])}: preset answer {qid!r} does not match any question"
            )

    parents: list[str] = []
    for job in resolved:
        for parent_ref in job.parents:
            if parent_ref not in parents:
                parents.append(parent_ref)
    triggers: list[str] = []
    for job in resolved:
        for trigger in job.triggers:
            if trigger not in triggers:
                triggers.append(trigger)

    name = " + ".join(job.name for job in resolved)
    description = "; ".join(job.description for job in resolved if job.description)
    meta = dict(resolved[0].meta)
    meta["name"] = name
    if description:
        meta["description"] = description
    if questions:
        meta["questions"] = questions
    else:
        meta.pop("questions", None)
    body = render_merged_job_body(name, steps) if steps else resolved[0].body
    return JobTemplate(
        id=resolved[0].id,
        category=resolved[0].category,
        path=resolved[0].path,
        meta=meta,
        body=body,
        name=name,
        description=description,
        triggers=triggers,
        requires_research=any(job.requires_research for job in resolved),
        questions=questions,
        parent=None,
        preset_answers=preset_answers,
        chain=[job_ref(job) for job in resolved],
        refs=[job_ref(job) for job in resolved],
        parents=parents,
        kind=resolved[0].kind,
        extensions_enabled=any(job.extensions_enabled for job in resolved),
        available_extensions=available_extensions,
    )


def _parse_selected_extensions(raw: Any) -> list[str]:
    if raw is None:
        return []
    if isinstance(raw, (list, tuple, set)):
        items = [str(item) for item in raw]
    else:
        items = re.split(r"[,;]", str(raw))
    out: list[str] = []
    for item in items:
        item = item.strip()
        if not item or item.lower() in ("none", "[]"):
            continue
        out.append(item)
    return out


def apply_extensions(
    root: Path | None, job: JobTemplate, selected: Any = None
) -> JobTemplate:
    """Merge the selected extension templates into an effective job."""
    tokens = _parse_selected_extensions(selected)
    if not tokens:
        return job
    root = Path(root) if root is not None else _root_for_job(job)
    available = list(job.available_extensions)
    if not available:
        raise TemplateError(f"{job_ref(job)} has no available extensions")
    all_extensions = list_extensions(root)
    selected_exts: list[JobTemplate] = []
    selected_refs: set[str] = set()
    for token in tokens:
        ext = _find_extension_raw(all_extensions, token)
        ref = extension_ref(ext)
        if ref not in available:
            raise TemplateError(
                f"extension {token!r} is not available for {job_ref(job)}; "
                f"available: {', '.join(available)}"
            )
        if ref not in selected_refs:
            selected_refs.add(ref)
            selected_exts.append(ext)
    # Keep extension file order for deterministic step/preset merging.
    selected_exts.sort(key=lambda ext: available.index(extension_ref(ext)))

    questions = merge_job_questions([job, *selected_exts])
    preset_answers = dict(job.preset_answers)
    for ext in selected_exts:
        preset_answers.update(ext.preset_answers)
    question_ids = {q["id"] for q in questions}
    for qid in preset_answers:
        if qid not in question_ids:
            raise TemplateError(
                f"{job_ref(job)}: preset answer {qid!r} does not match any question"
            )
    steps = merge_job_steps([job, *selected_exts])
    meta = dict(job.meta)
    if questions:
        meta["questions"] = questions
    else:
        meta.pop("questions", None)
    body = render_merged_job_body(job.name, steps) if steps else job.body
    return JobTemplate(
        id=job.id,
        category=job.category,
        path=job.path,
        meta=meta,
        body=body,
        name=job.name,
        description=job.description,
        triggers=list(job.triggers),
        requires_research=job.requires_research or any(
            ext.requires_research for ext in selected_exts
        ),
        questions=questions,
        parent=job.parent,
        preset_answers=preset_answers,
        chain=list(job.chain),
        refs=list(job.refs),
        parents=list(job.parents),
        kind=job.kind,
        extensions_enabled=job.extensions_enabled,
        available_extensions=available,
        selected_extensions=[extension_ref(ext) for ext in selected_exts],
    )


def job_ref(job: JobTemplate) -> str:
    """Canonical ref: `Category/JobType` (the Title-Case-Hyphen file stem)."""
    return f"{job.category}/{job.path.stem}"


def humanize(value: str) -> str:
    parts = [p for p in slugify(value).split("-") if p]
    return " ".join(p.capitalize() for p in parts) or value
