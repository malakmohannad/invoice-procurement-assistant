import pytest
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient

from app.config import settings
from app.rag.ingest import make_embeddings

# Each question must bring the expected section into the top 3 results.
CASES = [
    ("Who must approve an invoice of 15,000 USD?", "AP-1.2"),
    ("Can the person who entered an invoice also approve it?", "AP-1.3"),
    ("What is the standard VAT rate?", "VT-1.1"),
    ("When are two invoices considered duplicates?", "DU-1.1"),
]


@pytest.fixture(scope="module")
def store():
    client = QdrantClient(url=settings.qdrant_url)
    assert client.collection_exists(settings.policy_collection), (
        "Run python -m app.rag.ingest first"
    )
    return QdrantVectorStore(
        client=client,
        collection_name=settings.policy_collection,
        embedding=make_embeddings(),
    )


def test_collection_has_all_chunks(store):
    client = QdrantClient(url=settings.qdrant_url)
    count = client.count(settings.policy_collection).count
    assert count >= 20


@pytest.mark.parametrize("question,expected", CASES)
def test_question_retrieves_expected_section(store, question, expected):
    results = store.similarity_search(question, k=3)
    found = [d.metadata["section_id"] for d in results]
    assert expected in found, f"{expected} not in top 3: {found}"
