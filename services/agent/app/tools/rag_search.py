"""Search tool over the article chunks (pgvector). PLACEHOLDER: returns a stub, searches nothing."""
from langchain_core.tools import tool


@tool("breed_articles")
def breed_articles(question: str) -> str:
    """Search encyclopedia articles about dog breeds and return relevant passages.

    Use for descriptive or explanatory questions: history and origins, what a breed
    was bred for, temperament explained, family suitability, care, training, "why".

    Input: the question in natural language, naming the breed(s) involved.
    """
    # TODO: call the RAG service (POST /ask) or query the chunks table directly
    # (retrieval / query_decomposition) and return the passages with their breeds.
    return f"[placeholder breed_articles] would search article chunks for:\n{question}\n(no passages: tool not implemented yet)"
