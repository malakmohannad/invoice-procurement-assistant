import json
import sys
from pathlib import Path

from langchain_openai import ChatOpenAI
from ragas import EvaluationDataset, evaluate
from ragas.embeddings import LangchainEmbeddingsWrapper
from ragas.llms import LangchainLLMWrapper
from ragas.metrics import (
    FactualCorrectness,
    Faithfulness,
    LLMContextPrecisionWithReference,
    LLMContextRecall,
    ResponseRelevancy,
)
from ragas.run_config import RunConfig
from app.config import settings
from app.rag.answer import answer_question
from app.rag.ingest import make_embeddings
from dotenv import load_dotenv
from langfuse import get_client

load_dotenv()
GOLDEN_PATH = Path("eval/golden_rag.json")
OUTPUT_PATH = Path("eval/rag_scores.csv")

def load_golden() -> list[dict]:
    return json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))

def run_pipeline(questions: list[dict]) -> list[dict]:
    langfuse = get_client()
    rows = []
    for item in questions:
        question_for_model = (
            item["question"]
            + " Answer in one complete sentence that repeats the amount or condition from the question."
        )
        with langfuse.start_as_current_observation(
            name="policy-question", as_type="span"
        ) as span:
            result = answer_question(question_for_model)
            span.update(
                input=item["question"],
                output=result["answer"],
                metadata={
                    "golden_id": item["id"],
                    "retrieved_sections": result["sections"],
                    "reference": item["reference"],
                },
            )
            trace_id = langfuse.get_current_trace_id()
        rows.append(
            {
                "id": item["id"],
                "trace_id": trace_id,
                "user_input": item["question"],
                "retrieved_contexts": result["contexts"],
                "response": result["answer"],
                "reference": item["reference"],
                "retrieved_sections": result["sections"],
            }
        )
        print(item["question"], "->", result["sections"])
    return rows

def main() -> None:
    questions = load_golden()
    if "--ids" in sys.argv:
        wanted = sys.argv[sys.argv.index("--ids") + 1].split(",")
        questions = [q for q in questions if str(q["id"]) in wanted]
    elif "--all" not in sys.argv:
        questions = questions[:1]

    rows = run_pipeline(questions)

    judge = LangchainLLMWrapper(
        ChatOpenAI(
            model=settings.model,
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
            temperature=0,
        )
    )
    embeddings = LangchainEmbeddingsWrapper(make_embeddings())

    dataset = EvaluationDataset.from_list(
        [
            {
                "user_input": r["user_input"],
                "retrieved_contexts": r["retrieved_contexts"],
                "response": r["response"],
                "reference": r["reference"],
            }
            for r in rows
        ]
    )

    metrics = [
        Faithfulness(),
        ResponseRelevancy(strictness=1),
        LLMContextPrecisionWithReference(),
        LLMContextRecall(),
        FactualCorrectness(),
    ]
    scores = evaluate(
        dataset=dataset,
        metrics=metrics,
        llm=judge,
        embeddings=embeddings,
        run_config=RunConfig(max_workers=2, timeout=180, max_retries=3),
    )
    table = scores.to_pandas()
    table["retrieved_sections"] = [", ".join(r["retrieved_sections"]) for r in rows]
    langfuse = get_client()
    score_columns = [
        column
        for column in table.columns
        if column
        in (
            "faithfulness",
            "answer_relevancy",
            "llm_context_precision_with_reference",
            "context_recall",
            "factual_correctness(mode=f1)",
        )
    ]
    for index, row in table.iterrows():
        for column in score_columns:
            value = row[column]
            if value == value:  # skips NaN, which is never equal to itself
                langfuse.create_score(
                    trace_id=rows[index]["trace_id"],
                    name=column,
                    value=float(value),
                )
    langfuse.flush()
    table.to_csv(OUTPUT_PATH, index=False, encoding="utf-8")
    short = table.drop(columns=["retrieved_contexts"], errors="ignore")
    print(short.to_string().encode("ascii", errors="replace").decode("ascii"))
    print("saved to", OUTPUT_PATH)
if __name__ == "__main__":
    main()