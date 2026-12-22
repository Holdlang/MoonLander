"""Mine agent logs for repeated patterns and promote them to rules or skills.

Usage (from a generated project root):
    python scripts/ml_maintenance.py learn --project . [--logs logs] [--min-count 2]
                                           [--json] [--apply ID|INDEX] [--dry-run]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Callable, Iterable

from ml_common import dump_frontmatter, read_text, slugify, write_text

LOG_EXTS = {".log", ".txt", ".md", ".jsonl", ".json"}
MAX_LOG_BYTES = 20_000_000

USER_LINE_RE = re.compile(r"^\s*(?:user|human)\s*:\s*(.+?)\s*$", re.IGNORECASE)
ERROR_RE = re.compile(r"\b(error|exception|failed|failure|denied|timeout|panic|traceback)\b", re.IGNORECASE)
FIX_RE = re.compile(r"^\s*(?:fix|fixed|resolved|solution|run|cmd|command|\$)\s*:?\s+(.+?)\s*$", re.IGNORECASE)
TIMESTAMP_RE = re.compile(r"^\s*\[?\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2})?\]?\s*")


def normalize_text(value: str) -> str:
    s = TIMESTAMP_RE.sub("", value)
    s = re.sub(r"\s+", " ", s.strip().lower())
    return s.strip(" .,;:!?\"'`")


def _iter_log_files(log_dir: Path) -> Iterable[Path]:
    if not log_dir.is_dir():
        return
    for p in sorted(log_dir.rglob("*")):
        if not p.is_file():
            continue
        if p.suffix.lower() not in LOG_EXTS:
            continue
        try:
            if p.stat().st_size > MAX_LOG_BYTES:
                continue
        except OSError:
            continue
        yield p


def _message_text(obj: Any) -> str | None:
    """Extract user text from a JSON/JSONL record (OMP/Claude-ish transcript shapes)."""
    if not isinstance(obj, dict):
        return None
    msg = obj.get("message") if isinstance(obj.get("message"), dict) else obj
    role = msg.get("role") or obj.get("role") or obj.get("type")
    if not isinstance(role, str) or role.lower() not in ("user", "human"):
        return None
    content = msg.get("content", obj.get("content"))
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, dict) and isinstance(block.get("text"), str):
                parts.append(block["text"])
            elif isinstance(block, str):
                parts.append(block)
        return "\n".join(parts)
    return None


def extract_user_messages(log_dir: Path) -> list[tuple[str, int, str]]:
    """Return (relpath, lineno, text) for user messages found in logs."""
    out: list[tuple[str, int, str]] = []
    for path in _iter_log_files(log_dir):
        rel = path.relative_to(log_dir).as_posix()
        try:
            raw = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if path.suffix.lower() in (".jsonl", ".json"):
            if path.suffix.lower() == ".json":
                try:
                    data = json.loads(raw)
                except json.JSONDecodeError:
                    data = None
                if isinstance(data, list):
                    for idx, obj in enumerate(data, 1):
                        text = _message_text(obj)
                        if text:
                            out.append((rel, idx, text))
                    continue
            for lineno, line in enumerate(raw.splitlines(), 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError:
                    continue
                text = _message_text(obj)
                if text:
                    out.append((rel, lineno, text))
        else:
            for lineno, line in enumerate(raw.splitlines(), 1):
                m = USER_LINE_RE.match(line)
                if m:
                    out.append((rel, lineno, m.group(1)))
    return out


def extract_error_fixes(log_dir: Path) -> tuple[list[tuple[str, str, str, int]], list[tuple[str, str, int]]]:
    """Return (fix_pairs, errors). Each pair is (error_text, fix_text, rel, lineno)."""
    pairs: list[tuple[str, str, str, int]] = []
    errors: list[tuple[str, str, int]] = []
    for path in _iter_log_files(log_dir):
        if path.suffix.lower() in (".jsonl", ".json"):
            continue
        rel = path.relative_to(log_dir).as_posix()
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for i, line in enumerate(lines):
            if not ERROR_RE.search(line):
                continue
            err = normalize_text(line)
            if len(err) < 8:
                continue
            errors.append((err, rel, i + 1))
            for j in range(i + 1, min(i + 4, len(lines))):
                m = FIX_RE.match(lines[j])
                if m:
                    fix = normalize_text(m.group(1))
                    if len(fix) >= 3:
                        pairs.append((err, fix, rel, i + 1))
                    break
    return pairs, errors


def _candidate_id(kind: str, text: str) -> str:
    digest = hashlib.sha1(f"{kind}:{text}".encode("utf-8")).hexdigest()[:8]
    return f"c-{digest}"


def _suggest_target(text: str) -> str:
    if len(text) > 160 or " then " in text or "\n" in text:
        return "skill"
    return "rule"


def find_candidates(log_dir: Path | str, min_count: int = 2) -> list[dict[str, Any]]:
    """Scan logs and return ranked candidate rules/skills (deterministic order)."""
    log_dir = Path(log_dir)
    candidates: list[dict[str, Any]] = []

    user_counts: Counter[str] = Counter()
    user_evidence: dict[str, list[str]] = defaultdict(list)
    for rel, lineno, text in extract_user_messages(log_dir):
        n = normalize_text(text)
        if len(n) < 8:
            continue
        user_counts[n] += 1
        if len(user_evidence[n]) < 5:
            user_evidence[n].append(f"{rel}:{lineno}")
    for text, count in sorted(user_counts.items()):
        if count < min_count:
            continue
        candidates.append(
            {
                "id": _candidate_id("repeated-user-message", text),
                "kind": "repeated-user-message",
                "count": count,
                "evidence": user_evidence[text],
                "suggested_target": _suggest_target(text),
                "suggested_text": text,
            }
        )

    pairs, errors = extract_error_fixes(log_dir)
    pair_counts: Counter[tuple[str, str]] = Counter()
    pair_evidence: dict[tuple[str, str], list[str]] = defaultdict(list)
    paired_errors: set[str] = set()
    for err, fix, rel, lineno in pairs:
        pair_counts[(err, fix)] += 1
        paired_errors.add(err)
        if len(pair_evidence[(err, fix)]) < 5:
            pair_evidence[(err, fix)].append(f"{rel}:{lineno}")
    for (err, fix), count in sorted(pair_counts.items()):
        if count < min_count:
            continue
        text = f'When you see "{err}", apply: {fix}'
        candidates.append(
            {
                "id": _candidate_id("repeated-fix", text),
                "kind": "repeated-fix",
                "count": count,
                "evidence": pair_evidence[(err, fix)],
                "suggested_target": _suggest_target(text),
                "suggested_text": text,
            }
        )

    error_counts: Counter[str] = Counter()
    error_evidence: dict[str, list[str]] = defaultdict(list)
    for err, rel, lineno in errors:
        if err in paired_errors:
            continue
        error_counts[err] += 1
        if len(error_evidence[err]) < 5:
            error_evidence[err].append(f"{rel}:{lineno}")
    seen_texts = {c["suggested_text"] for c in candidates}
    for err, count in sorted(error_counts.items()):
        if count < min_count or err in seen_texts:
            continue
        text = f'Avoid repeated failure: "{err}"'
        candidates.append(
            {
                "id": _candidate_id("repeated-error", text),
                "kind": "repeated-error",
                "count": count,
                "evidence": error_evidence[err],
                "suggested_target": "rule",
                "suggested_text": text,
            }
        )

    candidates.sort(key=lambda c: (-int(c["count"]), c["kind"], c["suggested_text"]))
    return candidates


def _project_layout(project_dir: Path) -> tuple[Path, Path]:
    """Resolve rules file and skills directory from `.moonlander.json` when present."""
    rules_rel = "rules.md"
    skills_rel = "skills"
    manifest_path = project_dir / ".moonlander.json"
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            manifest = {}
        if isinstance(manifest, dict):
            if isinstance(manifest.get("rules_file"), str) and manifest["rules_file"]:
                rules_rel = manifest["rules_file"]
            if isinstance(manifest.get("skills_dir"), str) and manifest["skills_dir"]:
                skills_rel = manifest["skills_dir"]
    return project_dir / rules_rel, project_dir / skills_rel


def apply_candidate(project_dir: Path | str, cand: dict[str, Any], *, force: bool = False) -> str:
    """Promote one candidate into the rules file or skills/<slug>/SKILL.md. Returns a status message."""
    project_dir = Path(project_dir)
    rules_path, skills_root = _project_layout(project_dir)
    text = str(cand["suggested_text"]).strip()
    count = int(cand.get("count", 1))
    target = cand.get("suggested_target", "rule")
    evidence = cand.get("evidence") or []

    if target == "skill":
        words = re.findall(r"[a-z0-9]+", text.lower())[:6]
        slug = "learned-" + ("-".join(words) or "pattern")
        slug = slugify(slug)
        skill_dir = skills_root / slug
        skill_path = skill_dir / "SKILL.md"
        if skill_path.exists() and not force:
            return f"skill already exists: {slug} (use --force to overwrite)"
        desc = text[:100] + ("..." if len(text) > 100 else "")
        meta = {
            "name": slug,
            "description": f"Learned pattern (seen {count}x): {desc}",
        }
        lines = [
            dump_frontmatter(meta).rstrip("\n"),
            "",
            f"# {slug}",
            "",
            "## When this applies",
            "",
            text,
            "",
            "## Steps",
            "",
            "1. Confirm the pattern still applies to the current task.",
            "2. Apply the behavior/fix described above.",
            "3. Update this skill if the pattern evolves.",
            "",
        ]
        if evidence:
            lines += ["## Evidence", ""] + [f"- `{e}`" for e in evidence] + [""]
        write_text(skill_path, "\n".join(lines))
        return f"added skill: {skill_path.relative_to(project_dir).as_posix()}"

    existing = read_text(rules_path) if rules_path.is_file() else "# Rules\n"
    if text in existing:
        return f"already in {rules_path.relative_to(project_dir).as_posix()}: {text}"
    entry = f"- {text} (seen {count}x)"
    if "## Learned Rules" not in existing:
        existing = existing.rstrip() + "\n\n## Learned Rules\n\n"
    else:
        existing = existing.rstrip() + "\n"
    existing = existing.rstrip() + "\n" + entry + "\n"
    write_text(rules_path, existing)
    return f"added rule to {rules_path.relative_to(project_dir).as_posix()}: {text}"


def resolve_apply_ids(candidates: list[dict[str, Any]], spec: str) -> list[dict[str, Any]]:
    """Resolve `--apply` values: comma-separated ids or 1-based indices, or `all`."""
    spec = spec.strip()
    if spec.lower() in ("all", "a"):
        return list(candidates)
    by_id = {c["id"]: c for c in candidates}
    chosen: list[dict[str, Any]] = []
    for token in (t.strip() for t in spec.split(",") if t.strip()):
        if token in by_id:
            chosen.append(by_id[token])
            continue
        if token.isdigit():
            idx = int(token)
            if 1 <= idx <= len(candidates):
                chosen.append(candidates[idx - 1])
                continue
        raise ValueError(f"unknown candidate {token!r}")
    return chosen


def _format_candidates(candidates: list[dict[str, Any]]) -> str:
    if not candidates:
        return "No repeated patterns found."
    lines = []
    for idx, c in enumerate(candidates, 1):
        text = c["suggested_text"]
        if len(text) > 100:
            text = text[:97] + "..."
        lines.append(
            f"{idx}. [{c['id']}] {c['kind']} x{c['count']} -> {c['suggested_target']}: {text}"
        )
        if c.get("evidence"):
            lines.append(f"   evidence: {', '.join(c['evidence'][:3])}")
    return "\n".join(lines)


def learn_command(
    project_dir: Path | str,
    logs_dir: Path | str | None = None,
    *,
    min_count: int = 2,
    apply: str | None = None,
    dry_run: bool = False,
    force: bool = False,
    json_out: bool = False,
    interactive: bool | None = None,
    input_fn: Callable[[str], str] = input,
    out: Callable[[str], Any] = print,
) -> int:
    project_dir = Path(project_dir)
    logs_dir = Path(logs_dir) if logs_dir else project_dir / "logs"
    if not logs_dir.is_dir():
        out(f"logs directory not found: {logs_dir}")
        return 2
    candidates = find_candidates(logs_dir, min_count=min_count)
    if json_out:
        out(json.dumps(candidates, indent=2))
        return 0
    out(_format_candidates(candidates))
    if not candidates:
        return 0

    if apply is None and not dry_run:
        if interactive is None:
            interactive = sys.stdin.isatty()
        if interactive:
            out("Apply which? (comma list of numbers/ids, 'a' = all, empty = skip)")
            try:
                raw = input_fn("> ").strip()
            except EOFError:
                out("")
                raw = ""
            if raw:
                apply = raw

    if dry_run:
        chosen = resolve_apply_ids(candidates, apply) if apply else candidates
        for c in chosen:
            out(f"[dry-run] {c['suggested_target']}: {c['suggested_text']}")
        return 0

    if apply:
        try:
            chosen = resolve_apply_ids(candidates, apply)
        except ValueError as exc:
            out(str(exc))
            return 2
        for c in chosen:
            out(apply_candidate(project_dir, c, force=force))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Mine logs for repeated patterns and promote them to rules/skills.")
    sub = p.add_subparsers(dest="command")
    learn = sub.add_parser("learn", help="scan logs and propose/apply rule and skill candidates")
    learn.add_argument("--project", default=".", help="project root (contains rules.md, skills/, logs/)")
    learn.add_argument("--logs", default=None, help="log directory (default: <project>/logs)")
    learn.add_argument("--min-count", type=int, default=2, help="minimum occurrences (default: 2)")
    learn.add_argument("--json", action="store_true", help="print candidates as JSON")
    learn.add_argument("--apply", default=None, help="candidate ids or 1-based indices (comma list) or 'all'")
    learn.add_argument("--dry-run", action="store_true", help="show what would be applied")
    learn.add_argument("--force", action="store_true", help="overwrite existing skill files")
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command != "learn":
        parser.print_help()
        return 2
    return learn_command(
        args.project,
        args.logs,
        min_count=args.min_count,
        apply=args.apply,
        dry_run=args.dry_run,
        force=args.force,
        json_out=args.json,
    )


if __name__ == "__main__":
    raise SystemExit(main())
