WORD_MOROZY = "a0000000-0000-0000-0000-000000000001"
WORD_SLEZY  = "a0000000-0000-0000-0000-000000000002"
UNKNOWN     = "ffffffff-ffff-ffff-ffff-ffffffffffff"


def test_returns_all_rhymes_sorted_by_frequency(client):
    r = client.get("/api/v1/rhymes", params={"word_id": WORD_MOROZY})
    assert r.status_code == 200
    data = r.json()
    assert data["total"] == 3
    texts = [i["rhyme_word_text"] for i in data["items"]]
    assert texts == ["слёзы", "берёзы", "мороз"]
    freqs = [i["usage_frequency"] for i in data["items"]]
    assert freqs == sorted(freqs, reverse=True)


def test_contexts_are_returned(client):
    r = client.get("/api/v1/rhymes", params={"word_id": WORD_MOROZY})
    by_text = {i["rhyme_word_text"]: i for i in r.json()["items"]}
    ctxs = by_text["слёзы"]["contexts"]
    assert len(ctxs) == 1
    assert ctxs[0]["poem_title"] == "Зимнее утро"
    assert ctxs[0]["author_name"] == "Пушкин А.С."
    assert ctxs[0]["line_1_num"] == 1
    assert ctxs[0]["line_2_num"] == 3


def test_empty_contexts_edge_case(client):
    r = client.get("/api/v1/rhymes", params={"word_id": WORD_MOROZY})
    by_text = {i["rhyme_word_text"]: i for i in r.json()["items"]}
    assert by_text["берёзы"]["contexts"] == []


def test_lookup_by_text(client):
    r = client.get("/api/v1/rhymes", params={"word": "морозы"})
    assert r.status_code == 200
    assert r.json()["total"] == 3


def test_lookup_by_text_is_case_insensitive(client):
    r = client.get("/api/v1/rhymes", params={"word": "МОРОЗЫ"})
    assert r.status_code == 200
    assert r.json()["total"] == 3


def test_rhymes_work_from_either_side_of_pair(client):
    """Если искать вторую словоформу, первая должна вернуться."""
    r = client.get("/api/v1/rhymes", params={"word_id": WORD_SLEZY})
    assert r.status_code == 200
    texts = [i["rhyme_word_text"] for i in r.json()["items"]]
    assert "морозы" in texts


def test_pagination(client):
    r = client.get("/api/v1/rhymes",
                   params={"word_id": WORD_MOROZY, "limit": 1, "offset": 1})
    data = r.json()
    assert data["total"] == 3
    assert len(data["items"]) == 1
    assert data["items"][0]["rhyme_word_text"] == "берёзы"


def test_unknown_word_returns_404(client):
    r = client.get("/api/v1/rhymes", params={"word_id": UNKNOWN})
    assert r.status_code == 404


def test_no_params_returns_400(client):
    r = client.get("/api/v1/rhymes")
    assert r.status_code == 400
