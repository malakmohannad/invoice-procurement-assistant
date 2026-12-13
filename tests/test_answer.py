import re

from app.rag.answer import answer_question

def cited_ids(text: str) -> set[str]:
    return set(re.findall(r"\[([A-Z]{2}-\d+\.\d+)\]", text))

def test_answer_cites_the_right_section():
    result = answer_question("Who must approve an invoice of 15,000 USD?")
    cited = cited_ids(result["answer"])
    assert "AP-1.2" in cited
    assert cited <= set(result["sections"])
    assert "finance manager" in result["answer"].lower()

def test_answer_says_when_policies_do_not_cover():
    result = answer_question("What is the company dress code?")
    assert "do not cover" in result["answer"].lower()