import json
from pathlib import Path

import pytest

from evaluate import grade, run

CASE = {
    "id": "a",
    "question": "q",
    "found": True,
    "terms": [["18", "eighteen"]],
    "files": ["old.pdf"],
    "forbidden": ["99"],
}


def body(answer: str, found: bool = True, file_name: str = "old.pdf") -> dict:
    sources = [{"file_name": file_name, "quote": "x"}] if found else []
    return {"found": found, "answer": answer, "sources": sources, "dropped_sources": 0}


def test_grade_accepts_a_right_answer() -> None:
    assert grade(CASE, body("It was 18 days.")) == []
    assert grade(CASE, body("Eighteen days.")) == []


@pytest.mark.parametrize(
    "reply",
    [
        body("It was 180 days."),
        body("18 days.", file_name="new.pdf"),
        body("18 days, or 99."),
        body("Not found.", found=False),
    ],
    ids=["wrong-number", "wrong-file", "forbidden", "refused"],
)
def test_grade_rejects_a_wrong_answer(reply: dict) -> None:
    assert grade(CASE, reply)


def run_with(*replies: tuple[int, dict], cases: int = 1) -> list[str]:
    queue = list(replies)
    results = run(
        [{**CASE, "id": str(n)} for n in range(cases)],
        lambda question: queue.pop(0),
        delay=0,
        quota_wait=0,
        sleep=lambda seconds: None,
    )
    assert not queue
    return [outcome for _, outcome in results]


def test_quota_and_server_errors_are_not_wrong_answers() -> None:
    quota, overload = (429, {"detail": "quota"}), (503, {"detail": "busy"})
    wrong = (200, body("5 days."))
    assert run_with(quota, quota, overload, wrong, cases=3) == ["QUOTA", "ERROR", "FAIL"]


def test_one_quota_error_is_retried() -> None:
    assert run_with((429, {}), (200, body("18 days."))) == ["PASS"]


def test_it_stops_when_the_quota_stays_used_up() -> None:
    assert run_with(*[(429, {})] * 4, cases=4) == ["QUOTA", "QUOTA", "NOT RUN", "NOT RUN"]


def test_question_file_is_well_formed() -> None:
    path = Path(__file__).parents[1] / "eval_questions.json"
    cases = json.loads(path.read_text(encoding="utf-8"))["questions"]
    assert len({case["id"] for case in cases}) == len(cases) >= 20
    assert all(case.get("terms") and case.get("files") for case in cases if case["found"])
