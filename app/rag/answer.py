from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient

from app.config import settings
from app.extract.llm import call_llm
from app.rag.ingest import make_embeddings

TOP_K = 4

SYSTEM_PROMPT = (
    "You answer questions about company invoice and procurement policy. "
    "Use ONLY the policy sections given in the message. "
    "After every statement, cite the section ID in square brackets, for example [AP-1.2]. "
    "Cite only section IDs that appear in the given sections. "
    "If the sections do not contain the answer, reply exactly: "
    "The policies do not cover this."
)

def get_store() -> QdrantVectorStore:
    client = QdrantClient(url=settings.qdrant_url)
    return QdrantVectorStore(
        client=client,
        collection_name=settings.policy_collection,
        embedding=make_embeddings(),
    )

def retrieve(question: str, k: int = TOP_K):
    return get_store().similarity_search(question, k=k)

def answer_question(question: str) -> dict:
    docs = retrieve(question)
    context = "\n\n".join(d.page_content for d in docs)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Policy sections:\n{context}\n\nQuestion: {question}"},
    ]
    answer = call_llm(messages)
    return {
        "answer": answer,
        "sections": [d.metadata["section_id"] for d in docs],
        "contexts": [d.page_content for d in docs],
    }