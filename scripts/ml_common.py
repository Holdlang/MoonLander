"""Shared helpers for MoonLander scripts (stdlib only)."""
from __future__ import annotations

import os
import re
import sys
import sysconfig
from datetime import date
from pathlib import Path
from typing import Any

VERSION = "0.0.1"

PLACEHOLDER_RE = re.compile(r"\{\{\s*([A-Za-z0-9_]+)\s*\}\}")

# Placeholders every template may use. `doctor` validates templates against this set.
RENDER_KEYS = (
    "project_name",
    "project_slug",
    "project_description",
    "date",
    "agent_id",
    "agent_output",
    "skills_dir",
    "job_id",
    "job_type",
    "job_name",
    "job_category",
    "rules_ref",
    "job_answers_block",
    "project_state",
    "job_steps_line",
)


class TemplateError(ValueError):
    """Raised for malformed templates, front-matter or unknown placeholders."""


class QuestionError(ValueError):
    """Raised for invalid answers to project/job questions."""


# --------------------------------------------------------------------------- #
# Paths
# --------------------------------------------------------------------------- #

def _has_template_layout(path: Path) -> bool:
    return (path / "templates" / "agents").is_dir() and (path / "skills").is_dir()


def template_root() -> Path:
    """Locate MoonLander's templates/skills, from a checkout or an installed wheel."""
    candidates: list[Path] = []
    env = os.environ.get("MOONLANDER_HOME")
    if env:
        candidates.append(Path(env).expanduser())
    here = Path(__file__).resolve()
    candidates.append(here.parent.parent)
    try:
        for key in ("data", "purelib", "platlib"):
            value = sysconfig.get_path(key)
            if value:
                candidates.append(Path(value) / "share" / "moonlander")
    except Exception:
        pass
    candidates.append(Path(sys.prefix) / "share" / "moonlander")
    candidates.append(here.parent)
    for candidate in candidates:
        if _has_template_layout(candidate):
            return candidate
    return here.parent.parent


def scripts_source_dir(root: Path | str | None = None) -> Path:
    """Directory containing the released Python modules (checkout scripts/ or site-packages)."""
    base = Path(root) if root else template_root()
    checkout = base / "scripts"
    if checkout.is_dir():
        return checkout
    return Path(__file__).resolve().parent


def read_text(path: Path | str) -> str:
    return Path(path).read_text(encoding="utf-8")


def write_text(path: Path | str, text: str) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8", newline="\n")
    return p


def today() -> str:
    return date.today().isoformat()


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", str(value).lower()).strip("-")
    return slug or "project"


TITLE_CASE_HYPHEN_RE = re.compile(r"^[A-Z][A-Za-z0-9]*(?:-[A-Z][A-Za-z0-9]*)*$")


def title_case_hyphen(value: str) -> str:
    """Convert a job name or id into `Title-Case-Hyphen` form."""
    parts = [p for p in re.split(r"[^A-Za-z0-9]+", str(value)) if p]
    out = [p[:1].upper() + p[1:] if p.islower() else p for p in parts]
    return "-".join(out)


# --------------------------------------------------------------------------- #
# Minimal YAML-subset front-matter parser / dumper
# Supports: scalars, inline lists, nested maps, lists of scalars/maps.
# --------------------------------------------------------------------------- #

def split_frontmatter(text: str) -> tuple[str | None, str]:
    """Split `--- ... ---` front-matter from body. Returns (front|None, body)."""
    if text.startswith("\ufeff"):
        text = text[1:]
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return None, text
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return "".join(lines[1:i]), "".join(lines[i + 1:])
    raise TemplateError("unterminated front-matter block")


def _split_kv(content: str) -> tuple[str, str | None] | None:
    """Split `key: value` at the first top-level colon. Returns None if not a kv line."""
    m = re.match(r"^([A-Za-z0-9_.\-]+):(.*)$", content)
    if not m:
        return None
    key, rest = m.group(1), m.group(2)
    if rest == "":
        return key, None
    if not rest.startswith(" "):
        return None
    return key, rest.strip()


def _looks_like_kv(content: str) -> bool:
    return _split_kv(content) is not None


def _scalar(tok: str) -> Any:
    tok = tok.strip()
    if len(tok) >= 2 and tok[0] == tok[-1] and tok[0] in "'\"":
        inner = tok[1:-1]
        if tok[0] == '"':
            inner = inner.replace('\\"', '"').replace("\\\\", "\\")
        return inner
    low = tok.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low in ("null", "~"):
        return None
    if re.fullmatch(r"-?\d+", tok):
        return int(tok)
    return tok


def _parse_inline_list(tok: str) -> list[Any]:
    inner = tok.strip()[1:-1].strip()
    if not inner:
        return []
    items: list[str] = []
    buf: list[str] = []
    quote: str | None = None
    for ch in inner:
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
            buf.append(ch)
        elif ch == ",":
            items.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        items.append(tail)
    return [_scalar(x) for x in items]


def _parse_value(val: str) -> Any:
    if val.startswith("[") and val.endswith("]"):
        return _parse_inline_list(val)
    return _scalar(val)


def _tokenize(front: str) -> list[tuple[int, str]]:
    tokens: list[tuple[int, str]] = []
    for raw in front.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        tokens.append((indent, raw.strip()))
    return tokens


def _parse_seq(tokens: list[tuple[int, str]], i: int, indent: int) -> tuple[list[Any], int]:
    items: list[Any] = []
    while i < len(tokens):
        ind, content = tokens[i]
        if ind != indent or not (content.startswith("- ") or content == "-"):
            break
        rest = content[2:].strip() if content != "-" else ""
        if rest == "":
            if i + 1 < len(tokens) and tokens[i + 1][0] > ind:
                val, i = _parse_block(tokens, i + 1, tokens[i + 1][0])
            else:
                val, i = None, i + 1
            items.append(val)
            continue
        kv = _split_kv(rest)
        if kv is not None:
            key, val = kv
            d: dict[str, Any] = {}
            i += 1
            if val is None:
                if i < len(tokens) and tokens[i][0] > ind:
                    d[key], i = _parse_block(tokens, i, tokens[i][0])
                else:
                    d[key] = None
            else:
                d[key] = _parse_value(val)
            if i < len(tokens) and tokens[i][0] > ind:
                more, i = _parse_map(tokens, i, tokens[i][0])
                d.update(more)
            items.append(d)
        else:
            items.append(_parse_value(rest))
            i += 1
    return items, i


def _parse_map(tokens: list[tuple[int, str]], i: int, indent: int) -> tuple[dict[str, Any], int]:
    result: dict[str, Any] = {}
    while i < len(tokens):
        ind, content = tokens[i]
        if ind < indent:
            break
        if ind > indent:
            i += 1
            continue
        if content.startswith("- ") or content == "-":
            break
        kv = _split_kv(content)
        if kv is None:
            raise TemplateError(f"cannot parse front-matter line: {content!r}")
        key, val = kv
        i += 1
        if val is None:
            if i < len(tokens) and tokens[i][0] > ind:
                result[key], i = _parse_block(tokens, i, tokens[i][0])
            else:
                result[key] = None
        else:
            result[key] = _parse_value(val)
    return result, i


def _parse_block(tokens: list[tuple[int, str]], i: int, indent: int) -> tuple[Any, int]:
    if i >= len(tokens):
        return None, i
    ind, content = tokens[i]
    if content.startswith("- ") or content == "-":
        return _parse_seq(tokens, i, ind)
    return _parse_map(tokens, i, ind)


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Return (front-matter mapping, body). Files without front-matter return ({}, text)."""
    front, body = split_frontmatter(text)
    if front is None:
        return {}, body
    tokens = _tokenize(front)
    if not tokens:
        return {}, body
    meta, _ = _parse_block(tokens, 0, tokens[0][0])
    if not isinstance(meta, dict):
        raise TemplateError("front-matter must be a mapping")
    return meta, body


# ---- dumper ---------------------------------------------------------------- #

def _fmt_scalar(v: Any) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if v is None:
        return ""
    if isinstance(v, (int, float)):
        return str(v)
    s = str(v)
    if s == "":
        return '""'
    needs_quote = (
        s != s.strip()
        or s.lower() in ("true", "false", "null", "~", "yes", "no")
        or re.fullmatch(r"-?\d+", s) is not None
        or any(c in s for c in ":#{}[],&*!|>'\"%@`")
        or s.startswith("- ")
    )
    if needs_quote:
        return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return s


def _is_scalar_list(v: Any) -> bool:
    return isinstance(v, list) and all(not isinstance(x, (dict, list)) for x in v)


def _fmt_inline_list(v: list[Any]) -> str:
    return "[" + ", ".join(_fmt_scalar(x) for x in v) + "]"


def _dump_map(d: dict[str, Any], indent: int) -> list[str]:
    pad = " " * indent
    lines: list[str] = []
    for k, v in d.items():
        if isinstance(v, dict):
            if not v:
                lines.append(f"{pad}{k}: {{}}")
            else:
                lines.append(f"{pad}{k}:")
                lines.extend(_dump_map(v, indent + 2))
        elif isinstance(v, list):
            if not v:
                lines.append(f"{pad}{k}: []")
            elif _is_scalar_list(v):
                lines.append(f"{pad}{k}: {_fmt_inline_list(v)}")
            else:
                lines.append(f"{pad}{k}:")
                lines.extend(_dump_seq(v, indent + 2))
        elif v is None:
            lines.append(f"{pad}{k}:")
        else:
            lines.append(f"{pad}{k}: {_fmt_scalar(v)}")
    return lines


def _dump_seq(seq: list[Any], indent: int) -> list[str]:
    pad = " " * indent
    lines: list[str] = []
    for item in seq:
        if isinstance(item, dict):
            if not item:
                lines.append(f"{pad}- {{}}")
                continue
            keys = list(item.keys())
            first = keys[0]
            first_val = item[first]
            rest = {k: item[k] for k in keys[1:]}
            if isinstance(first_val, dict):
                if not first_val:
                    lines.append(f"{pad}- {first}: {{}}")
                else:
                    lines.append(f"{pad}- {first}:")
                    lines.extend(_dump_map(first_val, indent + 4))
            elif isinstance(first_val, list):
                if not first_val:
                    lines.append(f"{pad}- {first}: []")
                elif _is_scalar_list(first_val):
                    lines.append(f"{pad}- {first}: {_fmt_inline_list(first_val)}")
                else:
                    lines.append(f"{pad}- {first}:")
                    lines.extend(_dump_seq(first_val, indent + 4))
            elif first_val is None:
                lines.append(f"{pad}- {first}:")
            else:
                lines.append(f"{pad}- {first}: {_fmt_scalar(first_val)}")
            if rest:
                lines.extend(_dump_map(rest, indent + 2))
        elif isinstance(item, list):
            lines.append(f"{pad}-")
            lines.extend(_dump_seq(item, indent + 2))
        elif item is None:
            lines.append(f"{pad}-")
        else:
            lines.append(f"{pad}- {_fmt_scalar(item)}")
    return lines


def dump_frontmatter(meta: dict[str, Any]) -> str:
    """Serialize a mapping as a `---` front-matter block (no trailing body)."""
    lines = ["---"]
    lines.extend(_dump_map(meta, 0))
    lines.append("---")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- #
# Placeholder rendering
# --------------------------------------------------------------------------- #

def render(text: str, values: dict[str, Any], *, strict: bool = True) -> str:
    """Replace `{{key}}` placeholders. Unknown placeholder raises TemplateError when strict."""

    def sub(m: re.Match[str]) -> str:
        key = m.group(1)
        if key in values:
            v = values[key]
            return "" if v is None else str(v)
        if strict:
            raise TemplateError(f"unknown placeholder {{{{{key}}}}}")
        return m.group(0)

    return PLACEHOLDER_RE.sub(sub, text)


def placeholders_in(text: str) -> set[str]:
    return set(PLACEHOLDER_RE.findall(text))
