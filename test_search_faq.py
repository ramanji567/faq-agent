"""
test_search_faq.py

Unit tests for the search_faq tool, covering the general retrieval logic
plus each configured industry's dataset (proving the same search logic
works correctly across different domains). Run with:

    python -m pytest test_search_faq.py -v
"""

import pytest

from search_faq import search_faq, list_industries, get_industry_config


# ---- General retrieval behavior (default "saas" industry) -----------------

def test_returns_results_for_known_topic():
    results = search_faq("how do I reset my password")
    assert len(results) > 0
    assert any("password" in r["question"].lower() for r in results)


def test_returns_empty_for_unrelated_query():
    results = search_faq("what is the weather like in paris today")
    assert results == []


def test_results_sorted_by_relevance():
    results = search_faq("export data csv json")
    assert len(results) > 0
    scores = [r["score"] for r in results]
    assert scores == sorted(scores, reverse=True)


def test_empty_query_returns_empty():
    assert search_faq("") == []


def test_unknown_industry_raises():
    with pytest.raises(ValueError):
        search_faq("anything", industry="not_a_real_industry")


# ---- Multi-industry coverage -----------------------------------------------
# Each entry: (industry key, query, substring expected in the top result's question)

INDUSTRY_CASES = [
    ("saas", "what does the pro plan cost", "pricing"),
    ("saas", "reset my password", "password"),
    ("ecommerce", "where is my order", "track"),
    ("ecommerce", "what is your return policy", "return"),
    ("fintech", "my card was stolen", "card"),
    ("fintech", "what is the interest rate", "interest"),
    ("healthcare", "book an appointment", "appointment"),
    ("healthcare", "request a prescription refill", "prescription"),
]


@pytest.mark.parametrize("industry,query,expected_substring", INDUSTRY_CASES)
def test_industry_specific_queries(industry, query, expected_substring):
    results = search_faq(query, industry=industry)
    assert len(results) > 0, f"expected a match for {query!r} in {industry}"
    assert expected_substring in results[0]["question"].lower()


def test_four_industries_are_configured():
    assert set(list_industries()) == {"saas", "ecommerce", "fintech", "healthcare"}


def test_every_industry_config_has_required_fields():
    for key in list_industries():
        config = get_industry_config(key)
        assert "product_name" in config
        assert "description" in config
        assert "faq_file" in config


def test_same_query_gives_different_results_across_industries():
    # Proves the retrieval logic is generic: switching the industry key
    # changes *what's searched*, not *how* it's searched.
    saas_results = search_faq("account", industry="saas")
    fintech_results = search_faq("account", industry="fintech")
    saas_ids = {r["id"] for r in saas_results}
    fintech_ids = {r["id"] for r in fintech_results}
    assert saas_ids.isdisjoint(fintech_ids)


if __name__ == "__main__":
    import sys
    sys.exit(pytest.main([__file__, "-v"]))
