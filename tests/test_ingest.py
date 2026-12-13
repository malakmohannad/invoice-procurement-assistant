from app.config import settings
from app.rag.ingest import load_chunks

def test_load_chunks_keeps_section_ids():
    chunks = load_chunks(settings.policies_dir)
    ids = [c.metadata["section_id"] for c in chunks]
    assert len(ids) == len(set(ids))
    assert "AP-1.2" in ids
    assert "VT-1.2" in ids
    assert len(chunks) >= 20
    ap12 = next(c for c in chunks if c.metadata["section_id"] == "AP-1.2")
    assert "finance manager" in ap12.page_content
    assert ap12.metadata["source"] == "01_approval_limits.md"