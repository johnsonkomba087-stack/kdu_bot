"""Hybrid retrieval: keyword (BM25) and meaning (embeddings), merged by rank fusion."""
import math

import llm
from knowledge import KnowledgeBase

kb = KnowledgeBase()
_vectors = None


def _unit(vector):
    length = math.sqrt(sum(x * x for x in vector)) or 1.0
    return [x / length for x in vector]


def _semantic(query, limit):
    global _vectors
    if _vectors is None:  # built once, on the first question
        docs = [f"title: {s['title']} - {s['heading']} | text: {s['body']}" for s in kb.sections]
        _vectors = [_unit(v) for v in llm.embed(docs)]
    q = _unit(llm.embed([f"task: search result | query: {query}"])[0])
    scores = [sum(a * b for a, b in zip(q, v)) for v in _vectors]
    best = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)[:limit]
    return [kb.sections[i] for i in best]


def retrieve(query, limit=5):
    rankings = [kb.search(query, limit=10)]
    try:
        rankings.append(_semantic(query, 10))
    except Exception as error:  # keyword search still works without embeddings
        print(f"Embedding search unavailable: {error}")
    scores, sections = {}, {}
    for ranking in rankings:
        for rank, section in enumerate(ranking):
            key = id(section)
            sections[key] = section
            scores[key] = scores.get(key, 0) + 1 / (60 + rank)
    return [sections[k] for k in sorted(scores, key=scores.get, reverse=True)[:limit]]
