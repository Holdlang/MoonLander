"""Question flow helpers: interactive prompts + non-interactive answer resolution.

`Questioner` centralizes interactivity: when stdin hits EOF (a PTY with no one
answering, e.g. inside an agent), it degrades to non-interactive defaults instead
of crashing.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Callable, Iterable

from ml_common import QuestionError
from ml_templates import parse_when

InputFn = Callable[[str], str]
OutFn = Callable[[str], Any]


def normalize_answer(q: dict[str, Any], raw: Any) -> str:
    """Validate and canonicalize one answer according to its question definition."""
    qtype = q.get("type", "text")
    s = "" if raw is None else str(raw).strip()
    if qtype == "text":
        return s
    if qtype == "int":
        if s == "":
            return ""
        try:
            return str(int(s))
        except ValueError:
            raise QuestionError(f"{q['id']}: expected an integer, got {raw!r}") from None
    if qtype == "bool":
        low = s.lower()
        if low in ("yes", "y", "true", "1", "on"):
            return "yes"
        if low in ("no", "n", "false", "0", "off"):
            return "no"
        raise QuestionError(f"{q['id']}: expected yes/no, got {raw!r}")
    if qtype == "choice":
        for c in q.get("choices", []):
            if str(c).lower() == s.lower():
                return str(c)
        allowed = ", ".join(str(c) for c in q.get("choices", []))
        raise QuestionError(f"{q['id']}: {raw!r} is not one of: {allowed}")
    if qtype in ("multi", "multiselect"):
        choices = [str(c) for c in q.get("choices", [])]
        if isinstance(raw, (list, tuple, set)):
            tokens = [str(item) for item in raw]
        else:
            tokens = re.split(r"[,;]", s) if s else []
        if s.lower() in ("none", "[]") or (not tokens and s == ""):
            return ""
        selected: set[str] = set()
        for token in tokens:
            token = str(token).strip()
            if not token or token.lower() in ("none", "[]"):
                continue
            low = token.lower()
            short = low.rsplit("/", 1)[-1]
            slug = re.sub(r"[^a-z0-9]+", "-", low).strip("-")
            match = next(
                (
                    c
                    for c in choices
                    if c.lower() in (low, short, slug)
                ),
                None,
            )
            if match is None:
                allowed = ", ".join(choices)
                raise QuestionError(f"{q['id']}: {token!r} is not one of: {allowed}")
            selected.add(match)
        return ",".join(c for c in choices if c in selected)
    raise QuestionError(f"{q['id']}: unknown question type {qtype!r}")


def _normalize_multi_input(q: dict[str, Any], raw: str) -> str:
    """Map interactive 1-based option numbers to choices, then normalize."""
    choices = [str(c) for c in q.get("choices", [])]
    parts: list[str] = []
    for token in re.split(r"[,;]", raw):
        token = token.strip()
        if token.isdigit():
            index = int(token) - 1
            if 0 <= index < len(choices):
                parts.append(choices[index])
                continue
        parts.append(token)
    return normalize_answer(q, ",".join(parts))


def condition_holds(
    when: str | None,
    answers: dict[str, Any],
    provided: dict[str, Any] | None = None,
) -> bool:
    """Evaluate a `key=value` / `key!=value` condition against resolved answers."""
    if not when:
        return True
    parsed = parse_when(str(when))
    if parsed is None:
        return True
    key, op, expected = parsed
    actual = answers.get(key)
    if actual is None and provided:
        actual = provided.get(key)
    if actual is None:
        return False
    a = str(actual).strip().lower()
    e = expected.strip().lower()
    return a == e if op == "=" else a != e


class Questioner:
    """Interactive prompt session with automatic EOF -> non-interactive fallback."""

    def __init__(
        self,
        *,
        interactive: bool = False,
        assume_yes: bool = False,
        input_fn: InputFn = input,
        out: OutFn = print,
    ) -> None:
        self.interactive = bool(interactive and not assume_yes)
        self.input_fn = input_fn
        self.out = out
        self._eof = False

    def _read(self) -> str | None:
        """Read one line; returns None on EOF (and switches to non-interactive)."""
        if self._eof:
            return None
        try:
            raw = self.input_fn("> ")
        except EOFError:
            self.out("")
            self._eof = True
            self.interactive = False
            return None
        return "" if raw is None else str(raw).strip()

    def text(
        self,
        prompt: str,
        default: str | None = None,
        *,
        required: bool = False,
    ) -> str:
        if not self.interactive:
            if default is not None:
                return str(default)
            if required:
                raise QuestionError(f"{prompt} is required (pass the matching flag)")
            return ""
        while True:
            self.out(prompt + (f" (default: {default})" if default not in (None, "") else ""))
            raw = self._read()
            if raw is None:  # EOF
                if default is not None:
                    return str(default)
                if required:
                    raise QuestionError(f"{prompt} is required (pass the matching flag)")
                return ""
            if raw == "":
                if default not in (None, ""):
                    return str(default)
                if required:
                    self.out("  This answer is required.")
                    continue
                return ""
            return raw

    def yes_no(self, prompt: str, default: bool = False) -> bool:
        if not self.interactive:
            return default
        default_s = "yes" if default else "no"
        while True:
            self.out(f"{prompt} [yes/no] (default: {default_s})")
            raw = self._read()
            if raw is None or raw == "":
                return default
            low = raw.lower()
            if low in ("yes", "y", "true", "1"):
                return True
            if low in ("no", "n", "false", "0"):
                return False
            self.out("  Please answer yes or no.")

    def choice(self, prompt: str, choices: Iterable[str], default: str) -> str:
        opts = [str(c) for c in choices]
        if not self.interactive:
            return default
        while True:
            self.out(f"{prompt} [{'/'.join(opts)}] (default: {default})")
            raw = self._read()
            if raw is None or raw == "":
                return default
            for c in opts:
                if c.lower() == raw.lower():
                    return c
            self.out(f"  Please choose one of: {', '.join(opts)}")

    def question(self, q: dict[str, Any]) -> str:
        """Ask one job-specific question. Returns normalized answer or '' when skipped."""
        qid = q["id"]
        qtype = q.get("type", "text")
        default = q.get("default")
        default_s = "" if default is None else str(default)
        if not self.interactive:
            if default_s != "":
                return normalize_answer(q, default_s)
            if q.get("required"):
                raise QuestionError(
                    f"missing required answer for job question {qid!r} (pass --answer {qid}=VALUE)"
                )
            return ""
        while True:
            if qtype in ("multi", "multiselect"):
                choices = [str(c) for c in q.get("choices", [])]
                self.out(f"{q['prompt']} [multi-select]")
                for index, choice in enumerate(choices, 1):
                    self.out(f"  {index}. {choice}")
                line = "Enter numbers or ids separated by commas (blank = none)"
                if default_s != "":
                    line += f" (default: {default_s})"
            elif qtype == "choice":
                line = f"{q['prompt']} [{'/'.join(str(c) for c in q.get('choices', []))}]"
            elif qtype == "bool":
                line = f"{q['prompt']} [yes/no]"
            else:
                line = str(q["prompt"])
            if qtype != "multi" and default_s != "":
                line += f" (default: {default_s})"
            self.out(line)
            raw = self._read()
            if raw is None:  # EOF: fall back to default / required error / skip
                if default_s != "":
                    return normalize_answer(q, default_s)
                if q.get("required"):
                    raise QuestionError(
                        f"missing required answer for job question {qid!r} (pass --answer {qid}=VALUE)"
                    )
                return ""
            if raw == "":
                if default_s != "":
                    raw = default_s
                elif q.get("required"):
                    self.out(f"  {qid} is required.")
                    continue
                else:
                    return ""
            try:
                if qtype in ("multi", "multiselect"):
                    return _normalize_multi_input(q, raw)
                return normalize_answer(q, raw)
            except QuestionError as exc:
                self.out(f"  {exc}")


def resolve_job_questions(
    questions: list[dict[str, Any]],
    provided: dict[str, Any] | None = None,
    *,
    questioner: Questioner | None = None,
    interactive: bool = False,
    assume_yes: bool = False,
    input_fn: InputFn = input,
    out: OutFn = print,
) -> dict[str, str]:
    """Resolve job-specific questions from flags, defaults, or interactive prompts.

    Questions whose `when` condition is false are skipped. Missing optional answers
    without a default are omitted from the result.
    """
    provided = dict(provided or {})
    qr = questioner or Questioner(
        interactive=interactive, assume_yes=assume_yes, input_fn=input_fn, out=out
    )
    answers: dict[str, str] = {}
    for q in questions:
        if not condition_holds(q.get("when"), answers, provided):
            continue
        qid = q["id"]
        if provided.get(qid) is not None:
            answers[qid] = normalize_answer(q, provided[qid])
            continue
        val = qr.question(q)
        if val != "":
            answers[qid] = val
    return answers


# Backwards-friendly one-shot helpers (used by tests and callers without a session).
def ask_text(
    prompt: str,
    default: str | None = None,
    *,
    interactive: bool = False,
    required: bool = False,
    input_fn: InputFn = input,
    out: OutFn = print,
) -> str:
    return Questioner(interactive=interactive, input_fn=input_fn, out=out).text(
        prompt, default, required=required
    )


def ask_yes_no(
    prompt: str,
    default: bool = False,
    *,
    interactive: bool = False,
    input_fn: InputFn = input,
    out: OutFn = print,
) -> bool:
    return Questioner(interactive=interactive, input_fn=input_fn, out=out).yes_no(prompt, default)


def ask_choice(
    prompt: str,
    choices: Iterable[str],
    default: str,
    *,
    interactive: bool = False,
    input_fn: InputFn = input,
    out: OutFn = print,
) -> str:
    return Questioner(interactive=interactive, input_fn=input_fn, out=out).choice(
        prompt, choices, default
    )


# --------------------------------------------------------------------------- #
# CLI answer parsing
# --------------------------------------------------------------------------- #

def parse_answer_pairs(pairs: Iterable[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for pair in pairs or []:
        if "=" not in pair:
            raise QuestionError(f"--answer expects key=value, got {pair!r}")
        key, value = pair.split("=", 1)
        key = key.strip()
        if not key:
            raise QuestionError(f"--answer expects key=value, got {pair!r}")
        out[key] = value.strip()
    return out


def load_answers_json(spec: str) -> dict[str, str]:
    """Load job answers from a JSON file path or an inline JSON object."""
    p = Path(spec)
    try:
        text = p.read_text(encoding="utf-8") if p.is_file() else spec
    except OSError:
        text = spec
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise QuestionError(f"--answers-json: invalid JSON: {exc}") from None
    if not isinstance(data, dict):
        raise QuestionError("--answers-json must contain a JSON object")
    out: dict[str, str] = {}
    for k, v in data.items():
        if v is None:
            out[str(k)] = ""
        elif isinstance(v, bool):
            out[str(k)] = "yes" if v else "no"
        elif isinstance(v, (list, tuple)):
            out[str(k)] = ",".join(str(item) for item in v)
        else:
            out[str(k)] = str(v)
    return out
