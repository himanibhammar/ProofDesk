import json
from datetime import date

import pytest

from app.main import NOT_FOUND, UNVERIFIED
from app.verify import contains_quote
from test_ask import SESSION, FakeProvider, ask, reset_overrides, use  # noqa: F401 (fixture)
from test_documents import make_pdf, upload

CHUNK = """Limits
Expense | Metro cities | Other cities
Hotel, per night | ₹6,500 | ₹4,000
Meals, per day | ₹1,200 | ₹800
Employees get 22 days of leave. Fees are 1.5 percent."""


@pytest.mark.parametrize(
    "quote",
    [
        "Hotel, per night | ₹6,500 | ₹4,000",
        "Expense | Metro cities | Other cities Hotel, per night | ₹6,500 | ₹4,000",
        "  22   days\nof leave.  ",
        "₹6,500",
        "Employees get 22 days of leave",
    ],
)
def test_real_quotes_are_accepted(quote: str) -> None:
    assert contains_quote(CHUNK, quote)


@pytest.mark.parametrize(
    "quote",
    [
        "Hotel, per night | ₹6,500 | ₹4,000\n... Employees get 22 days of leave.",
        "Hotel, per night … ₹4,000",
        "Hotel, per night | ₹6,500...",
        "Employees get 30 days of leave.",
        "Hotel, per night ₹6,500 ₹4,000",  # table separators removed
        "Hotel, per night | ₹4,000",  # a cell skipped
        "2 days of leave",  # from inside "22"
        "Employees get 2",
        "500",  # from inside "6,500"
        "5 percent",  # from inside "1.5"
        "hotel, per night",  # changed capitals
        "",
        "   ",
    ],
)
def test_altered_or_invented_quotes_are_rejected(quote: str) -> None:
    assert not contains_quote(CHUNK, quote)


def add_codes() -> None:
    pages = (["Office codes", "The door code is 4821."], ["The safe code is 9377."])
    upload(("codes.pdf", make_pdf(*pages)), headers=SESSION)


def reply_with(answer: str, *quotes: tuple[str, str], found: bool = True):
    """A fake model that cites (page text to look for, quote) pairs."""

    class Citing(FakeProvider):
        def __call__(self, *args: object) -> str:
            self.calls.append(args)
            chunks = json.loads(str(args[3]))["chunks"]
            sources = []
            for marker, quote in quotes:
                ids = [c["chunk_id"] for c in chunks if marker in c["text"]]
                sources.append(
                    {
                        "chunk_id": ids[0] if ids else "made-up-id",
                        "quote": quote,
                        # Anything the model says about file or page must be ignored.
                        "file_name": "invented.pdf",
                        "page": 99,
                    }
                )
            return json.dumps({"found": found, "answer": answer, "sources": sources})

    return use(Citing())


def test_file_and_page_come_from_stored_data() -> None:
    add_codes()
    reply_with("9377", ("safe", "The safe code is 9377."))
    body = ask().json()
    assert (body["found"], body["answer"], body["dropped_sources"]) == (True, "9377", 0)
    [source] = body["sources"]
    assert (source["file_name"], source["page"]) == ("codes.pdf", 2)


def test_failed_sources_are_dropped_and_good_ones_kept() -> None:
    add_codes()
    reply_with("4821", ("door", "The door code is 4821."), ("door", "The door code is 0000."))
    body = ask().json()
    assert body["found"] is True
    assert [s["quote"] for s in body["sources"]] == ["The door code is 4821."]
    assert body["dropped_sources"] == 1


@pytest.mark.parametrize(
    "quote",
    [
        ("door", "The door code ... 4821."),
        ("door", "The door code is 1111."),
        ("no such chunk", "The door code is 4821."),  # wrong chunk ID
        ("safe", "The door code is 4821."),  # real text, but from another chunk
    ],
    ids=["ellipsis", "invented", "unknown-id", "other-chunk"],
)
def test_no_verified_source_means_refusal(quote: tuple[str, str]) -> None:
    add_codes()
    reply_with("UNPROVEN ANSWER", quote)
    response = ask()
    body = response.json()
    assert (body["found"], body["answer"], body["sources"]) == (False, UNVERIFIED, [])
    assert "UNPROVEN" not in response.text


def test_found_without_sources_is_refused() -> None:
    add_codes()
    reply_with("UNPROVEN ANSWER")
    assert ask().json()["answer"] == UNVERIFIED


def test_not_found_never_shows_the_model_text_or_sources() -> None:
    add_codes()
    reply_with("UNPROVEN ANSWER", ("door", "The door code is 4821."), found=False)
    body = ask().json()
    assert (body["found"], body["answer"], body["sources"]) == (False, NOT_FOUND, [])


def test_prompt_carries_quoting_rules_version_rules_and_today() -> None:
    add_codes()
    provider = reply_with("4821", ("door", "The door code is 4821."))
    ask()
    system, prompt = provider.calls[0][2], json.loads(provider.calls[0][3])
    for words in ("Never use", "newer", "what changed", "unclear"):
        assert words in system
    assert prompt["today"] == date.today().isoformat()
