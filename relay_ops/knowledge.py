"""Knowledge source 1 of 2: the plain Python list/dict from Lab 1. Exact-name match, no retrieval model.

This is the simple, exact-match knowledge base for the HelpBank Assistant: a handful of banking facts
keyed by name. It is deliberately brittle (it only matches when the query contains the key) so the lab
can contrast it with the RAG knowledge source (rag.py), which handles paraphrase and real documents.
"""

KNOWLEDGE_BASE = {
    "minimum balance": "The minimum monthly balance for a HelpBank Savings account is Rs 10,000; falling below it is charged Rs 500 per month.",
    "failed auto-pay": "A failed auto-pay due to insufficient funds is charged Rs 250 per failed attempt.",
    "lost card": "Block a lost or stolen card immediately in the app or by calling 1800-HELP; liability is zero after you report it.",
    "personal loan rate": "HelpBank personal loans carry 11.5% per annum interest on a reducing balance, for tenures of 12 to 60 months.",
    "imps limit": "IMPS transfers are instant, up to Rs 5,00,000 per transfer; NEFT handles any amount in batches.",
}


def lookup(query: str) -> str:
    q = query.lower().strip().replace("_", " ")
    for name, fact in KNOWLEDGE_BASE.items():
        if name in q or q in name:
            return f"{name}: {fact}"
    return f"No entry for '{query}'. Known entries: {', '.join(KNOWLEDGE_BASE)}."   # a helpful error, not an exception
