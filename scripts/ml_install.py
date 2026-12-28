"""Install MoonLander skills into an agent's skill directory."""
from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Any

from ml_common import TemplateError
from ml_templates import AgentTemplate


# Project-scoped skills are copied into generated projects by `moonlander new`.
# They depend on that project's .moonlander.json, rules, and scripts, so installing
# them globally would leave them without their required project files.
PROJECT_ONLY_SKILLS = frozenset({"start", "roast", "maintenance", "import-job"})


def agent_skills_dir(
    agent: AgentTemplate,
    *,
    scope: str,
    project_dir: Path | str | None = None,
    skills_dir: Path | str | None = None,
) -> Path:
    """Resolve the destination skill directory for an agent template."""
    if skills_dir:
        return Path(skills_dir).expanduser().resolve()
    install = agent.meta.get("install") or {}
    if not isinstance(install, dict):
        raise TemplateError(f"agent {agent.id!r}: `install` must be a mapping")
    if scope == "project":
        rel = str(install.get("project_skills_dir") or agent.skills_dir)
        base = Path(project_dir).expanduser() if project_dir else Path.cwd()
        target = Path(rel).expanduser()
        return target.resolve() if target.is_absolute() else (base / target).resolve()
    if scope == "user":
        rel = install.get("user_skills_dir")
        if not rel:
            raise TemplateError(
                f"agent {agent.id!r} has no install.user_skills_dir; "
                "pass --skills-dir or use --scope project"
            )
        return Path(str(rel)).expanduser().resolve()
    raise TemplateError(f"unknown install scope {scope!r}; expected project or user")


def _remove_path(path: Path) -> None:
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.exists():
        shutil.rmtree(path)


def _link_dir(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.symlink(src, dst, target_is_directory=True)
    except OSError:
        if os.name == "nt":
            import _winapi  # type: ignore[import-not-found]

            _winapi.CreateJunction(str(src), str(dst))
        else:
            raise


def _copy_dir(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(src, dst)


def list_skill_names(root: Path) -> list[str]:
    base = root / "skills"
    if not base.is_dir():
        return []
    return sorted(
        p.name
        for p in base.iterdir()
        if p.is_dir() and (p / "SKILL.md").is_file()
    )


def install_skills(
    *,
    root: Path,
    agent: AgentTemplate,
    scope: str = "project",
    project_dir: Path | str | None = None,
    skills_dir: Path | str | None = None,
    skills: list[str] | None = None,
    link: bool = False,
    force: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    dest = agent_skills_dir(
        agent, scope=scope, project_dir=project_dir, skills_dir=skills_dir
    )
    available = list_skill_names(root)
    selected = (
        [s for s in available if s not in PROJECT_ONLY_SKILLS]
        if not skills
        else [s.strip() for s in skills if s.strip()]
    )
    unknown = [s for s in selected if s not in available]
    if unknown:
        raise TemplateError(
            f"unknown skill(s): {', '.join(unknown)}; available: {', '.join(available) or '(none)'}"
        )
    if not selected:
        raise TemplateError("no skills found in skills/")

    written: list[str] = []
    skipped: list[str] = []
    for name in selected:
        src = root / "skills" / name
        dst = dest / name
        rel = dst.as_posix()
        if dst.exists() or dst.is_symlink():
            if not force:
                skipped.append(rel)
                continue
            if not dry_run:
                _remove_path(dst)
        if dry_run:
            written.append(rel)
            continue
        if link:
            _link_dir(src, dst)
        else:
            _copy_dir(src, dst)
        written.append(rel)

    return {
        "agent": agent.id,
        "scope": scope,
        "skills_dir": str(dest),
        "link": bool(link),
        "dry_run": bool(dry_run),
        "written": written,
        "skipped": skipped,
    }
