from app import config, embeddings, store
from test_documents import client, make_pdf, upload

ALICE = {"X-Session-ID": "session-alice-000001"}
BOB = {"X-Session-ID": "session-bob-00000002"}

# One topic per page, so there are more chunks than SEARCH_K.
TOPICS = [
    "The office kitchen is cleaned every Friday evening.",
    "Visitors must sign in at reception and wear a badge.",
    "Printers are on the second floor next to the stairs.",
    "Company cars are refuelled with the blue fuel card.",
    "The fire assembly point is the north car park.",
    "Laptops are replaced every four years.",
    "Monthly salaries are paid on the last working day.",
    "Bicycles may be parked in the basement racks.",
    "New starters receive a mentor for three months.",
    "Meeting rooms are booked through the shared calendar.",
]


def stored(headers: dict[str, str]) -> list[dict]:
    return client.get("/documents", headers=headers).json()["documents"]


def test_upload_then_list() -> None:
    upload(("a.pdf", make_pdf(["Title line"], ["Second page"])), headers=ALICE)
    [document] = stored(ALICE)
    assert (document["file_name"], document["page_count"], document["chunk_count"]) == ("a.pdf", 2, 2)
    assert document["opening"] == "Title line"


def test_same_file_is_rejected_within_a_session_only() -> None:
    pdf = make_pdf(["Same content"])
    first, second = upload(("a.pdf", pdf), ("copy.pdf", pdf), headers=ALICE).json()["documents"]
    assert first["status"] == "ok"
    assert second["status"] == "error"
    assert "already uploaded as 'a.pdf'" in second["message"]
    assert len(stored(ALICE)) == 1
    assert upload(("a.pdf", pdf), headers=BOB).json()["documents"][0]["status"] == "ok"


def test_sessions_cannot_see_search_or_delete_each_others_documents() -> None:
    upload(("secret.pdf", make_pdf(["The door code is 4821."])), headers=ALICE)
    document_id = stored(ALICE)[0]["document_id"]

    assert stored(BOB) == []
    assert store.search(BOB["X-Session-ID"], "What is the door code?", 4) == []
    assert client.delete(f"/documents/{document_id}", headers=BOB).status_code == 404
    assert len(stored(ALICE)) == 1


def test_delete_removes_the_document_and_allows_reupload() -> None:
    pdf = make_pdf(["Delete me"])
    upload(("a.pdf", pdf), headers=ALICE)
    document_id = stored(ALICE)[0]["document_id"]

    assert client.delete(f"/documents/{document_id}", headers=ALICE).status_code == 204
    assert stored(ALICE) == []
    assert store.search(ALICE["X-Session-ID"], "Delete me", 4) == []
    assert client.delete(f"/documents/{document_id}", headers=ALICE).status_code == 404
    assert upload(("a.pdf", pdf), headers=ALICE).json()["documents"][0]["status"] == "ok"


def test_search_finds_the_right_page_among_more_chunks_than_k() -> None:
    upload(("handbook.pdf", make_pdf(*[[topic] for topic in TOPICS])), headers=ALICE)
    assert len(TOPICS) > config.SEARCH_K

    for question, page in [
        ("Where do I go if there is a fire?", 5),
        ("When do I get paid?", 7),
        ("Where can I leave my bike?", 8),
    ]:
        results = store.search(ALICE["X-Session-ID"], question, config.SEARCH_K)
        assert len(results) == config.SEARCH_K
        assert results[0].page == page
        assert results[0].file_name == "handbook.pdf"
        distances = [result.distance for result in results]
        assert distances == sorted(distances)
        assert all(0 <= distance <= 2 for distance in distances)


def test_collection_uses_cosine_distance() -> None:
    upload(("a.pdf", make_pdf(["Exact sentence to match."])), headers=ALICE)
    assert store._collection().configuration["hnsw"]["space"] == "cosine"


def test_title_is_embedded_with_every_chunk_but_not_stored(monkeypatch) -> None:
    embedded: list[str] = []
    real = embeddings.embed_passages

    def record(texts: list[str]) -> list[list[float]]:
        embedded.extend(texts)
        return real(texts)

    monkeypatch.setattr(embeddings, "embed_passages", record)
    upload(("a.pdf", make_pdf(["Travel Handbook"], ["Claims close after a month."])), headers=ALICE)

    assert embedded[1] == "Travel Handbook\nClaims close after a month."
    results = store.search(ALICE["X-Session-ID"], "When do claims close?", 2)
    assert sorted(r.text for r in results) == ["Claims close after a month.", "Travel Handbook"]
