"""
Optional module: RAG-based product description generator.

Given the cleaned product image's label/title plus a small local
"catalog" of example product descriptions, this builds a tiny
retrieval-augmented pipeline:

    SentenceTransformers (embeddings)
        -> ChromaDB (local vector store, persisted to disk)
        -> LangChain (retrieval + prompt assembly)

It returns a short marketing-style description for the product based on
the most similar examples in the local catalog. No external API key is
required — everything runs locally with open models.

This is NOT wired into the main upload flow by default (the core 3D
viewer works without it). To enable it:

    from core.rag_describer import describe_product
    description = describe_product("ceramic coffee mug")
    product.description = description
    product.save(update_fields=["description"])

On first call, it will build a small persisted Chroma index under
`core/rag_store/` from the example catalog in `CATALOG` below. Edit
`CATALOG` to match your own product categories.
"""

from __future__ import annotations

from pathlib import Path

_VECTORSTORE = None

CATALOG = [
    {
        "name": "ceramic coffee mug",
        "description": (
            "A handcrafted ceramic mug with a smooth matte glaze, "
            "comfortable handle, and generous 350ml capacity. "
            "Microwave and dishwasher safe."
        ),
    },
    {
        "name": "leather sneakers",
        "description": (
            "Minimalist leather sneakers with a cushioned insole and "
            "durable rubber outsole. A versatile everyday silhouette "
            "that pairs with casual and smart-casual outfits."
        ),
    },
    {
        "name": "desk lamp",
        "description": (
            "An adjustable desk lamp with a flexible arm, warm-to-cool "
            "color temperature control, and a stable weighted base "
            "suited for reading or workspace lighting."
        ),
    },
    {
        "name": "wireless earbuds",
        "description": (
            "Compact true-wireless earbuds with active noise "
            "cancellation, touch controls, and a compact charging case "
            "offering extended battery life."
        ),
    },
    {
        "name": "backpack",
        "description": (
            "A durable everyday backpack with padded shoulder straps, "
            "a dedicated laptop sleeve, and water-resistant fabric, "
            "designed for commuting and travel."
        ),
    },
]


def _get_vectorstore():
    global _VECTORSTORE
    if _VECTORSTORE is not None:
        return _VECTORSTORE

    from langchain_community.embeddings import HuggingFaceEmbeddings
    from langchain_community.vectorstores import Chroma
    from langchain.docstore.document import Document

    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

    persist_dir = Path(__file__).resolve().parent / "rag_store"
    persist_dir.mkdir(parents=True, exist_ok=True)

    docs = [
        Document(page_content=item["name"], metadata={"description": item["description"]})
        for item in CATALOG
    ]

    vectorstore = Chroma.from_documents(
        documents=docs,
        embedding=embeddings,
        persist_directory=str(persist_dir),
    )

    _VECTORSTORE = vectorstore
    return _VECTORSTORE


def describe_product(label: str, k: int = 1) -> str:
    """
    Given a short product label (e.g. "ceramic mug"), retrieve the most
    similar example(s) from the local catalog and return a description.

    This is a simple retrieval (not full LLM generation) — it returns
    the closest matching catalog description as a starting point. For
    full generative descriptions, plug in a local LLM via
    `langchain_community.llms` (e.g. Ollama) and build a proper
    RetrievalQA chain on top of this vectorstore.
    """
    if not label:
        return ""

    vectorstore = _get_vectorstore()
    results = vectorstore.similarity_search(label, k=k)

    if not results:
        return ""

    return results[0].metadata.get("description", "")
