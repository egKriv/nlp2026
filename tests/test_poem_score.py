import pytest

POEM_ZIMNEE = "c0000000-0000-0000-0000-000000000001"
POEM_EMPTY  = "c0000000-0000-0000-0000-000000000002"
UNKNOWN     = "ffffffff-ffff-ffff-ffff-ffffffffffff"


def test_poem_with_rhymes_metrics(client):
    r = client.get(f"/api/v1/poems/{POEM_ZIMNEE}/rhyme-score")
    assert r.status_code == 200
    d = r.json()
    assert d["total_rhyme_occurrences"] == 2
    assert d["unique_rhyme_matches"] == 2
    assert d["avg_accuracy"] == pytest.approx(0.725, abs=1e-3)
    assert d["avg_type_weight_norm"] == pytest.approx(0.65, abs=1e-3)
    assert d["avg_usage_frequency"] == pytest.approx(7.5, abs=1e-3)
    assert d["same_lemma_ratio"] == pytest.approx(0.5, abs=1e-3)
    assert d["formula_version"] == "v1"


def test_poem_aggregate_matches_formula(client):
    """Сверка aggregate_score с ручным расчётом по формуле v1."""
    r = client.get(f"/api/v1/poems/{POEM_ZIMNEE}/rhyme-score")
    d = r.json()
    assert d["aggregate_score"] == pytest.approx(62.75, abs=0.5)
    assert 0 <= d["aggregate_score"] <= 100


def test_poem_without_rhymes(client):
    r = client.get(f"/api/v1/poems/{POEM_EMPTY}/rhyme-score")
    assert r.status_code == 200
    d = r.json()
    assert d["total_rhyme_occurrences"] == 0
    assert d["unique_rhyme_matches"] == 0
    assert d["aggregate_score"] is None


def test_unknown_poem_returns_404(client):
    r = client.get(f"/api/v1/poems/{UNKNOWN}/rhyme-score")
    assert r.status_code == 404
