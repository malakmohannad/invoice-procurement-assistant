import re
from pathlib import Path

from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams

from app.config import settings

HEADING = re.compile(r"^## ([A-Z]{2}-\d+\.\d+) (.+)$", re.MULTILINE)

def load_chunks(policies_dir: str) -> list[Document]:
    chunks = []
    for path in sorted(Path(policies_dir).glob("*.md")):
        text = path.read_text(encoding="utf-8")
        matches = list(HEADING.finditer(text))
        for i, m in enumerate(matches):
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            body = text[m.end():end].strip()
            chunks.append(
                Document(
                    page_content=f"{m.group(1)} {m.group(2)}\n{body}",
                    metadata={
                        "section_id": m.group(1),
                        "title": m.group(2),
                        "source": path.name,
                    },
                )
            )
    return chunks

def make_embeddings() -> OpenAIEmbeddings:
    return OpenAIEmbeddings(
        model=settings.embedding_model,
        api_key=settings.openrouter_api_key,
        base_url=settings.openrouter_base_url,
        check_embedding_ctx_length=False,
    )

def ingest() -> int:
    chunks = load_chunks(settings.policies_dir)
    client = QdrantClient(url=settings.qdrant_url)
    if client.collection_exists(settings.policy_collection):
        client.delete_collection(settings.policy_collection)
    client.create_collection(
        collection_name=settings.policy_collection,
        vectors_config=VectorParams(size=settings.embedding_dim, distance=Distance.COSINE),
    )
    store = QdrantVectorStore(
        client=client,
        collection_name=settings.policy_collection,
        embedding=make_embeddings(),
    )
    store.add_documents(chunks)
    return len(chunks)

if __name__ == "__main__":
    print(ingest(), "chunks stored")