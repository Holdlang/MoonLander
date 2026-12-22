"""Import a job-type skill/definition from an external agent project directory.

Sources discovered under `--from <dir>`:
  - `<dir>/jobs/<Category>/*.md`
  - `<dir>/skills/*/SKILL.md` whose front-matter marks it as a job (`kind: job`,
    `type: job`, or has a `category` field)

Usage:
    python scripts/ml_import_job.py import-job --from <external-agent-project-dir>
        [--file <md>] [--category <Category>] [--name <id>] [--into <project-dir>]
        [--list] [--all] [--force]
"""
from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ml_common import (
    TemplateError,
    dump_frontmatter,
    parse_frontmatter,
    read_text,
    slugify,
    template_root,
    title_case_hyphen,
    write_text,
)
from ml_templates import humanize


@dataclass
class JobSource:
    path: Path
    meta: dict[str, Any]
    body: str
    category: str | None
    id: str


def _derive_description(body: str, job_id: str) -> str:
    for line in body.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("---") or s.startswith(">"):
            continue
        s = re.sub(r"^[-*+]\s+", "", s)
        s = re.sub(r"^(\d+\.)\s+", "", s)
        s = s.strip()
        if len(s) >= 8:
            return s[:140] + ("..." if len(s) > 140 else "")
    return f"Imported job: {job_id}"


def _load_source(path: Path, *, category: str | None = None, kind: str | None = None) -> JobSource:
    meta, body = parse_frontmatter(read_text(path))
    fallback = path.parent.name if path.name == "SKILL.md" else path.stem
    job_id = slugify(str(meta.get("id") or meta.get("name") or fallback))
    cat = category or (str(meta["category"]) if meta.get("category") else None)
    if cat is None and kind == "job":
        cat = path.parent.name
    return JobSource(path=path, meta=meta, body=body, category=cat, id=job_id)


def discover_sources(src_dir: Path | str) -> list[JobSource]:
    src = Path(src_dir)
    if not src.is_dir():
        raise FileNotFoundError(f"source directory not found: {src}")
    sources: list[JobSource] = []
    jobs_root = src / "jobs"
    if jobs_root.is_dir():
        for cat_dir in sorted(p for p in jobs_root.iterdir() if p.is_dir() and not p.name.startswith(".")):
            for md in sorted(cat_dir.glob("*.md")):
                if md.name.startswith(".") or md.name.endswith("-Extensions.md"):
                    continue
                sources.append(_load_source(md, category=cat_dir.name, kind="job"))
    skills_root = src / "skills"
    if skills_root.is_dir():
        for skill_dir in sorted(p for p in skills_root.iterdir() if p.is_dir() and not p.name.startswith(".")):
            skill_md = skill_dir / "SKILL.md"
            if not skill_md.is_file():
                continue
            meta, _ = parse_frontmatter(read_text(skill_md))
            kind = str(meta.get("kind") or meta.get("type") or "").lower()
            if kind in ("job", "job-type") or meta.get("category"):
                sources.append(_load_source(skill_md, kind="job"))
    # Deduplicate by resolved path
    seen: set[Path] = set()
    unique: list[JobSource] = []
    for s in sources:
        rp = s.path.resolve()
        if rp not in seen:
            seen.add(rp)
            unique.append(s)
    unique.sort(key=lambda s: ((s.category or "").lower(), s.id.lower()))
    return unique


def normalize_source(
    source: JobSource,
    *,
    category: str | None = None,
    name: str | None = None,
) -> tuple[dict[str, Any], str]:
    """Return (normalized front-matter, body) for a MoonLander job template."""
    meta = dict(source.meta)
    raw_name = str(
        meta.get("name")
        or name
        or humanize(source.id or str(meta.get("id") or "") or source.path.stem)
    )
    job_type = title_case_hyphen(raw_name)
    job_id = slugify(job_type)
    job_name = job_type.replace("-", " ")
    cat = (category or source.category or (str(meta["category"]) if meta.get("category") else None) or "Imported").strip()
    if not cat or "/" in cat or "\\" in cat:
        raise TemplateError(f"invalid category {cat!r}")

    ordered: dict[str, Any] = {
        "id": job_id,
        "category": cat,
        "name": job_name,
        "description": str(meta.get("description") or _derive_description(source.body, job_id)),
    }
    for key in ("triggers", "requires_research", "questions"):
        if key in meta and meta[key] is not None:
            ordered[key] = meta[key]
    if "triggers" not in ordered:
        ordered["triggers"] = []
    if "requires_research" not in ordered:
        ordered["requires_research"] = False
    for key, value in meta.items():
        if key not in ordered and key not in ("id", "category", "name", "description"):
            ordered[key] = value
    return ordered, source.body


def import_source(
    source: JobSource,
    *,
    jobs_root: Path | str,
    category: str | None = None,
    name: str | None = None,
    force: bool = False,
) -> Path:
    """Write one job source under `<jobs_root>/<Category>/<JobType>.md`."""
    meta, body = normalize_source(source, category=category, name=name)
    job_type = title_case_hyphen(str(meta["name"]))
    target = Path(jobs_root) / meta["category"] / f"{job_type}.md"
    if target.exists() and not force:
        raise FileExistsError(f"target exists: {target} (use --force to overwrite)")
    body = body.lstrip("\n")
    if not body.endswith("\n"):
        body += "\n"
    write_text(target, dump_frontmatter(meta) + body)
    return target


def import_command(
    *,
    from_dir: str | Path,
    file: str | None = None,
    category: str | None = None,
    name: str | None = None,
    into: str | None = None,
    root: Path | None = None,
    force: bool = False,
    list_only: bool = False,
    all_sources: bool = False,
    out=print,
) -> int:
    root = root or template_root()
    src = Path(from_dir)

    if file:
        fpath = Path(file)
        if not fpath.is_absolute():
            candidate = src / fpath
            fpath = candidate if candidate.is_file() else fpath
        if not fpath.is_file():
            out(f"file not found: {file}")
            return 2
        kind = "job" if fpath.name == "SKILL.md" or (fpath.parent.parent.name == "jobs") else None
        default_cat = fpath.parent.name if fpath.parent.parent.name == "jobs" else None
        sources = [_load_source(fpath, category=category or default_cat, kind=kind)]
    else:
        try:
            sources = discover_sources(src)
        except FileNotFoundError as exc:
            out(str(exc))
            return 2

    if not sources:
        out(f"no job definitions found under {src} (expected jobs/<Category>/*.md or job-typed skills/*/SKILL.md)")
        return 2

    if list_only:
        for s in sources:
            cat = s.category or "(no category)"
            job_type = title_case_hyphen(str(s.meta.get("name") or s.id))
            out(f"{cat}/{job_type}  <- {s.path}")
        return 0

    if name:
        want = slugify(name)
        sources = [s for s in sources if s.id.lower() == want or s.path.stem.lower() == want]
        if not sources:
            out(f"no source job named {name!r} under {src}")
            return 2
    elif len(sources) > 1 and not all_sources:
        out("multiple job definitions found; choose one with --name/--file, or import all with --all:")
        for s in sources:
            job_type = title_case_hyphen(str(s.meta.get("name") or s.id))
            out(f"  {s.category or '(no category)'}/{job_type}  <- {s.path}")
        return 2

    jobs_root = Path(into).resolve() / "jobs" if into else root / "templates" / "jobs"
    for s in sources:
        try:
            target = import_source(s, jobs_root=jobs_root, category=category, name=name, force=force)
        except (FileExistsError, TemplateError) as exc:
            out(str(exc))
            return 2
        out(f"imported {s.path} -> {target}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Import a job-type skill from an external agent project directory.")
    sub = p.add_subparsers(dest="command")
    imp = sub.add_parser("import-job", help="import job definition(s)")
    imp.add_argument("--from", dest="from_dir", required=True, help="external agent project directory")
    imp.add_argument("--file", default=None, help="specific md file (relative to --from or absolute)")
    imp.add_argument("--category", default=None, help="override target category directory")
    imp.add_argument("--name", default=None, help="override target job id")
    imp.add_argument("--into", default=None, help="target project dir (default: MoonLander templates/jobs)")
    imp.add_argument("--force", action="store_true", help="overwrite existing job template")
    imp.add_argument("--list", action="store_true", help="list discovered sources without importing")
    imp.add_argument("--all", dest="all_sources", action="store_true", help="import all discovered sources")
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command != "import-job":
        parser.print_help()
        return 2
    return import_command(
        from_dir=args.from_dir,
        file=args.file,
        category=args.category,
        name=args.name,
        into=args.into,
        force=args.force,
        list_only=args.list,
        all_sources=args.all_sources,
    )


if __name__ == "__main__":
    raise SystemExit(main())
