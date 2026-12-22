import json
from pathlib import Path

import pytest

from ml_common import QuestionError
from ml_questions import (
    Questioner,
    condition_holds,
    load_answers_json,
    normalize_answer,
    parse_answer_pairs,
    resolve_job_questions,
)
from ml_templates import get_job


def scripted(answers):
    it = iter(answers)

    def fn(prompt):
        try:
            return next(it)
        except StopIteration:
            raise EOFError from None

    return fn


def quiet(_msg):
    pass


def test_normalize_choice_is_case_insensitive_and_canonical():
    q = {"id": "lang", "type": "choice", "choices": ["python", "Rust"]}
    assert normalize_answer(q, "rust") == "Rust"
    assert normalize_answer(q, "PYTHON") == "python"
    with pytest.raises(QuestionError):
        normalize_answer(q, "cobol")


def test_normalize_multi_is_case_insensitive_and_canonical():
    q = {
        "id": "extensions",
        "type": "multi",
        "choices": ["no-testing", "lean-testing"],
    }
    assert normalize_answer(q, "LEAN-TESTING, no-testing") == "no-testing,lean-testing"
    assert normalize_answer(q, "none") == ""
    assert normalize_answer(q, "") == ""
    with pytest.raises(QuestionError, match="extensions"):
        normalize_answer(q, "unknown")


def test_questioner_interactive_multi_accepts_numbers():
    q = {
        "id": "extensions",
        "prompt": "Extensions?",
        "type": "multi",
        "choices": ["no-testing", "lean-testing"],
        "default": "",
    }
    qr = Questioner(interactive=True, input_fn=scripted(["2, 1"]), out=quiet)
    assert qr.question(q) == "no-testing,lean-testing"
    qr_blank = Questioner(interactive=True, input_fn=scripted([""]), out=quiet)
    assert qr_blank.question(q) == ""


def test_normalize_bool_variants():
    q = {"id": "flag", "type": "bool"}
    for raw in ("yes", "y", "true", "1", True):
        assert normalize_answer(q, raw) == "yes"
    for raw in ("no", "n", "false", "0", False):
        assert normalize_answer(q, raw) == "no"
    with pytest.raises(QuestionError):
        normalize_answer(q, "maybe")


def test_normalize_int():
    q = {"id": "n", "type": "int"}
    assert normalize_answer(q, " 42 ") == "42"
    assert normalize_answer(q, "") == ""
    with pytest.raises(QuestionError):
        normalize_answer(q, "many")


def test_condition_holds():
    assert condition_holds("a=1", {"a": "1"})
    assert not condition_holds("a=2", {"a": "1"})
    assert condition_holds("a!=2", {"a": "1"})
    assert condition_holds(None, {})
    assert not condition_holds("missing=x", {})
    assert condition_holds("a=x", {}, {"a": "X"})


def test_resolve_uses_defaults_non_interactive(repo_root: Path):
    job = get_job(repo_root, "IT-Engineer/Software-Developer")
    answers = resolve_job_questions(job.questions, {})
    assert answers == {
        "language": "python",
        "testing": "unit",
        "formal_verification": "no",
        "git_target": "local",
    }
    assert "remote_url" not in answers
    assert "language_other" not in answers


def test_resolve_conditional_questions(repo_root: Path):
    job = get_job(repo_root, "IT-Engineer/Software-Developer")
    answers = resolve_job_questions(
        job.questions,
        {
            "language": "other",
            "language_other": "haskell",
            "git_target": "remote",
            "remote_url": "git@example.com:x.git",
            "testing": "thorough",
        },
    )
    assert answers["language"] == "other"
    assert answers["language_other"] == "haskell"
    assert answers["git_target"] == "remote"
    assert answers["remote_url"] == "git@example.com:x.git"
    assert answers["testing"] == "thorough"


def test_resolve_skips_conditional_answer_when_condition_false(repo_root: Path):
    job = get_job(repo_root, "IT-Engineer/Software-Developer")
    answers = resolve_job_questions(
        job.questions,
        {"git_target": "local", "remote_url": "git@example.com:x.git", "language": "python"},
    )
    assert "remote_url" not in answers
    assert "language_other" not in answers


def test_resolve_required_question_missing_non_interactive(repo_root: Path):
    job = get_job(repo_root, "IT-Engineer/Windows-Binary-Debugger")
    with pytest.raises(QuestionError, match="binary_path"):
        resolve_job_questions(job.questions, {})
    answers = resolve_job_questions(job.questions, {"binary_path": "C:/target.exe"})
    assert answers["binary_path"] == "C:/target.exe"
    assert answers["debugger"] == "ghidra"


def test_questioner_interactive_choice_retries_on_invalid():
    q = {"id": "lang", "prompt": "Language?", "type": "choice", "choices": ["python", "rust"], "default": "python"}
    qr = Questioner(interactive=True, input_fn=scripted(["cobol", "rust"]), out=quiet)
    assert qr.question(q) == "rust"


def test_questioner_interactive_empty_takes_default():
    q = {"id": "testing", "prompt": "Testing?", "type": "choice", "choices": ["none", "unit"], "default": "unit"}
    qr = Questioner(interactive=True, input_fn=scripted([""]), out=quiet)
    assert qr.question(q) == "unit"


def test_questioner_interactive_conditional_flow(repo_root: Path):
    job = get_job(repo_root, "IT-Engineer/Software-Developer")
    # extensions none, language default, testing default, lean yes, git_target remote,
    # remote_url typed
    inputs = ["", "", "", "yes", "remote", "https://example.com/repo.git"]
    qr = Questioner(interactive=True, input_fn=scripted(inputs), out=quiet)
    answers = resolve_job_questions(job.questions, questioner=qr)
    assert answers == {
        "language": "python",
        "testing": "unit",
        "formal_verification": "yes",
        "git_target": "remote",
        "remote_url": "https://example.com/repo.git",
    }


def test_questioner_eof_falls_back_to_defaults():
    q = {"id": "testing", "prompt": "Testing?", "type": "choice", "choices": ["none", "unit"], "default": "unit"}
    qr = Questioner(interactive=True, input_fn=scripted([]), out=quiet)
    assert qr.yes_no("Research?", default=True) is True
    assert qr.question(q) == "unit"
    assert qr.text("Optional?") == ""
    assert not qr.interactive


def test_questioner_eof_on_required_raises():
    qr = Questioner(interactive=True, input_fn=scripted([]), out=quiet)
    with pytest.raises(QuestionError):
        qr.text("Project name?", required=True)
    qr2 = Questioner(interactive=True, input_fn=scripted([]), out=quiet)
    with pytest.raises(QuestionError, match="binary_path"):
        qr2.question({"id": "binary_path", "prompt": "Binary?", "type": "text", "required": True})


def test_assume_yes_disables_prompts():
    qr = Questioner(interactive=True, assume_yes=True, input_fn=scripted(["should-not-be-read"]), out=quiet)
    assert not qr.interactive
    assert qr.yes_no("Q?", default=False) is False


def test_parse_answer_pairs_and_errors():
    assert parse_answer_pairs(["a=1", "b=x=y"]) == {"a": "1", "b": "x=y"}
    with pytest.raises(QuestionError):
        parse_answer_pairs(["nope"])


def test_load_answers_json_inline_and_file(tmp_path: Path):
    assert load_answers_json('{"language": "rust", "formal_verification": true}') == {
        "language": "rust",
        "formal_verification": "yes",
    }
    assert load_answers_json('{"extensions": ["no-testing", "lean-testing"]}') == {
        "extensions": "no-testing,lean-testing"
    }
    f = tmp_path / "answers.json"
    f.write_text(json.dumps({"testing": "thorough"}), encoding="utf-8")
    assert load_answers_json(str(f)) == {"testing": "thorough"}
    with pytest.raises(QuestionError):
        load_answers_json("[1, 2]")
