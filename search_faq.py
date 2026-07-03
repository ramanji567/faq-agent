"""
search_faq.py

Implements the search_faq tool: a lightweight, dependency-free relevance
search over an industry-specific FAQ knowledge base.

Multi-industry support: data/industries.json is a manifest mapping an
industry key (e.g. "saas", "ecommerce") to a product identity and its FAQ
data file under data/faqs/. This means the SAME retrieval + agent code
works across completely different products/domains just by pointing at a
different industry key — no logic changes required. See list_industries().

In a production system this scoring function would likely be swapped for
a vector search (embeddings + a vector DB), but the interface below
(query -> List[Dict]) is kept simple so agent.py doesn't need to change if
you upgrade the retrieval backend later.
"""

import json
import os
import re
from typing import Dict, List, Optional

BASE_DIR = os.path.dirname(__file__)
INDUSTRIES_MANIFEST_PATH = os.path.join(BASE_DIR, "data", "industries.json")
FAQS_DIR = os.path.join(BASE_DIR, "data", "faqs")

# Results below this score are treated as "no relevant match found".
RELEVANCE_THRESHOLD = 1

# Common words filtered out so they can't drive a false-positive match
# (e.g., "is", "in", "the" matching unrelated FAQ entries).
STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "in", "on", "at", "to", "for", "of", "and", "or", "but", "with",
    "do", "does", "did", "i", "you", "it", "my", "your", "this", "that",
    "what", "how", "why", "can", "could", "will", "would", "should",
    "like", "about", "there", "here", "today", "now",
}

DEFAULT_INDUSTRY = os.environ.get("FAQ_INDUSTRY", "saas")

_manifest_cache: Optional[Dict] = None
_faq_cache: Dict[str, List[Dict]] = {}


def _load_manifest() -> Dict:
    global _manifest_cache
    if _manifest_cache is None:
        with open(INDUSTRIES_MANIFEST_PATH, "r", encoding="utf-8") as f:
            _manifest_cache = json.load(f)
    return _manifest_cache


def list_industries() -> List[str]:
    """Returns the available industry keys (e.g. ['saas', 'ecommerce', ...])."""
    return list(_load_manifest().keys())


def get_industry_config(industry: str) -> Dict:
    """Returns the manifest entry for an industry: product_name, description, faq_file."""
    manifest = _load_manifest()
    if industry not in manifest:
        available = ", ".join(manifest.keys())
        raise ValueError(f"Unknown industry '{industry}'. Available: {available}")
    return manifest[industry]


def _load_faq(industry: str) -> List[Dict]:
    if industry not in _faq_cache:
        config = get_industry_config(industry)
        path = os.path.join(FAQS_DIR, config["faq_file"])
        with open(path, "r", encoding="utf-8") as f:
            _faq_cache[industry] = json.load(f)
    return _faq_cache[industry]


def _tokenize(text: str) -> List[str]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return [t for t in tokens if t not in STOPWORDS]


def _score_entry(query_tokens: List[str], entry: Dict) -> int:
    """Simple overlap-based scoring across question, tags, and answer."""
    haystack_tokens = set(
        _tokenize(entry["question"])
        + [t.lower() for t in entry.get("tags", [])]
        + _tokenize(entry["answer"])
    )
    return sum(1 for t in query_tokens if t in haystack_tokens)


def search_faq(query: str, industry: Optional[str] = None, top_k: int = 3) -> List[Dict]:
    """
    Search an industry's FAQ database for entries relevant to `query`.

    Args:
        query: Natural language or keyword search string.
        industry: Which industry's FAQ dataset to search (defaults to
            DEFAULT_INDUSTRY, i.e. the FAQ_INDUSTRY env var or "saas").
        top_k: Max number of results to return.

    Returns:
        A list of matching FAQ entries (possibly empty), each with a
        'score' field, sorted by descending relevance.
    """
    industry = industry or DEFAULT_INDUSTRY
    query_tokens = _tokenize(query)
    if not query_tokens:
        return []

    faq_entries = _load_faq(industry)
    scored = []
    for entry in faq_entries:
        score = _score_entry(query_tokens, entry)
        if score >= RELEVANCE_THRESHOLD:
            scored.append({**entry, "score": score})

    scored.sort(key=lambda e: e["score"], reverse=True)
    return scored[:top_k]


if __name__ == "__main__":
    # Quick manual smoke test across every configured industry
    demo_queries = {
        "saas": ["how much does it cost", "reset my password"],
        "ecommerce": ["where is my order", "return policy"],
        "fintech": ["lost my card", "transfer limit"],
        "healthcare": ["book an appointment", "prescription refill"],
    }
    for industry, queries in demo_queries.items():
        config = get_industry_config(industry)
        print(f"\n=== {industry} ({config['product_name']}) ===")
        for q in queries:
            results = search_faq(q, industry=industry)
            print(f"  Query: {q!r}")
            if results:
                for r in results:
                    print(f"    [{r['score']}] {r['question']}")
            else:
                print("    (no relevant results)")
