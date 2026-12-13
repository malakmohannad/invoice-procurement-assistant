# Invoice & Procurement Assistant

Graduation project, Generative AI Diploma 2026.

The assistant reads an invoice image, extracts its fields, checks the invoice against company procurement policies, answers policy questions with citations, and lets staff request and decide approvals under role permissions with confirmation and an audit log.

## What it does

1. **Invoice extraction.** PaddleOCR reads the image. A Groq-hosted model turns the text into structured JSON, which is validated with Pydantic and stored in PostgreSQL.
2. **Policy Q&A (RAG).** The policy files are split into sections and embedded into Qdrant. A question retrieves the closest sections and the model answers with citations such as \[AP-1.2\].
3. **Policy check.** A stored invoice is checked for vendor status, VAT, duplicates and payment terms, and gets a decision and a required approval level.
4. **Approvals through a gateway.** Two roles, AP staff and approver. AP staff can request approval. Only the approver decides, a flagged invoice needs a comment, and every decision needs a confirmation step. Refusals and actions are written to an audit table.
5. **MCP server.** The same gateway functions are exposed as MCP tools: `check_invoice`, `request_approval`, `prepare_decision`, `confirm_decision`.
6. **Web UI (React).** Upload an invoice, see the invoice list and details, run the policy check, request and decide approvals, ask the policy questions.

## Project layout

| Folder / file | What is in it |
| --- | --- |
| app/ | Backend: FastAPI routes (main.py), database (db.py), OCR (ocr/), extraction (extract/), validation (validate/), RAG (rag/), policy check (policy/), MCP server (mcp_server.py), settings (config.py) |
| workflow/ | The gateway: roles, confirmation tokens, audit logging (gateway.py) |
| policies/ | The 6 policy files that make up the knowledge base |
| frontend/ | The React web interface (Vite) |
| eval/ | Evaluation scripts and data: extraction, RAG (Ragas + Langfuse), tool calling |
| scripts/ | Small demo scripts, for example the MCP client demo |
| tests/ | Automated tests (pytest) |
| data/ | Dataset, images and cached extraction results |
| docker-compose.yml | PostgreSQL and Qdrant containers |
| .env | Your keys (not committed) |
| requirements.txt | Python dependencies, pinned |

## Requirements

- Python 3.13 and a virtual environment
- Docker Desktop (for PostgreSQL and Qdrant)
- Node 22 and npm 10 (for the web interface)
- A Groq API key (language model) and an OpenRouter API key (embeddings)
- Optional, for the RAG evaluation: a Langfuse Cloud account (the free Hobby plan is enough)

## Setup

```
# 1. Create and activate the virtual environment, then install the dependencies
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

# 2. Start PostgreSQL and Qdrant
docker compose up -d
```

Create a `.env` file in the project root with your keys. The names below match `app/config.py` and the evaluation script; check `app/config.py` for the exact setting names your copy uses.

```
OPENAI_API_KEY=<your Groq key>
OPENROUTER_API_KEY=<your OpenRouter key>
LANGFUSE_PUBLIC_KEY=<from Langfuse>
LANGFUSE_SECRET_KEY=<from Langfuse>
LANGFUSE_BASE_URL=https://cloud.langfuse.com
```

Load the policy files into Qdrant once (this uses embedding requests, so do it once):

```
python -m app.rag.ingest
```

## Run the system

Backend (from the project root):

```
uvicorn app.main:app --reload
```

Web interface (second terminal):

```
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The backend runs on http://localhost:8000.

MCP server (optional, used by clients and by the tool-calling evaluation):

```
python -m app.mcp_server
python -m scripts.mcp_demo      # a small client that calls the four tools
```

## Roles and demo keys

| Role | Can do |
| --- | --- |
| AP staff | Upload, check, request approval. Cannot approve or reject |
| Approver | Decide on a request. A flagged invoice needs a comment. Every decision is confirmed in a second step |

The demo keys are set in `app/config.py` (`ap_staff_key`, `approver_key`) and the React page sends them in the `X-API-Key` header. In a real system the key would come from a login, not from the page.

## Demo scenarios to try in the website

1. Upload an invoice, run the policy check, request approval as AP staff.
2. Switch to the approver, add a comment, approve, and confirm.
3. Try to approve a flagged invoice without a comment: it is refused.
4. Try to approve as AP staff: the buttons are hidden, and the backend refuses a direct call.
5. Reject a request.
6. Use the "Ask the policy" box, for example "Who may approve an invoice of 800 USD?".

## Tests

```
pytest
```

The tests cover extraction, the invoices API, the approvals API, the policy API, the gateway and the MCP server.

## Evaluation

| Component | Command | What it measures |
| --- | --- | --- |
| Extraction | python -m eval.run_extraction --n 8 --ocr paddle | Field-level accuracy against the labelled invoices. --n 30 runs the full set |
| RAG | python -m eval.run_rag_eval --ids 2,5,9,12,15 | Ragas metrics (faithfulness, answer relevancy, context precision, context recall, factual correctness) on the golden questions in eval/golden_rag.json, traced in Langfuse. With no flag it runs question 1; --all runs all 15 |
| Tool calling | python -m eval.run_tool_eval | Whether the model picks the right MCP tool with the right arguments (15 cases) |

The results are in the report. The free-tier limits of the Groq and OpenRouter plans restrict how many RAG questions can be scored per day, so a full 15-question run may need to be split across days.

## Known limitations

- PaddleOCR can lose a space between a number and the next word (for example `511Moore`). The model copies the text, so the field then differs from the label.
- The MCP server exposes four tools. The extraction, policy search and vendor lookup are available as HTTP routes and inside the pipeline, but not as MCP tools.
- Demo keys are fixed values, not a login.
- The RAG evaluation scores a subset of the golden questions because of free-tier limits.
- The evaluation judge is an LLM, so scores can change slightly between runs.
