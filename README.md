# FinGuide AI
### Agentic Digital Financial Literacy Assistant

Built for the **IBM SkillsBuild + Edunet + AICTE Internship 2026**
Problem Statement: *AI Agent for Digital Financial Literacy*

---

## 1. What this is

FinGuide AI is a multi-agent web application that teaches digital financial
literacy — UPI, budgeting, loans, credit scores, government schemes, and
scam detection — using **IBM Granite** models on **watsonx.ai**, grounded by
a **RAG pipeline over FAISS** so answers cite trusted source material (RBI,
NPCI, and government financial literacy documents) rather than relying on
the model's parametric memory alone.

Rather than one prompt trying to do everything, a **Planner Agent** routes
every request to the specialist built for that job:

```
User → Flask → Planner Agent
                   │
     ┌─────────────┼──────────────────────────────┐
     │             │              │                │
Knowledge(RAG)  Budget Agent  Loan Advisor    Scam Detector
     │             │              │                │
     └─────────────┴──────────────┴────────────────┘
                   │
             Response Agent (IBM Granite)
                   │
                User reply
```

## 2. Features

| Category | What it does |
|---|---|
| Chat Assistant | Intent-routed conversation with markdown rendering, typing animation, chat history, voice input/output |
| Budget Calculator | Real allocation math (not LLM-guessed numbers) + Granite-written explanation |
| EMI / Loan Advisor | Standard amortization formula + plain-language breakdown |
| Scam / Fraud Checker | Rule-based risk scoring (auditable signals) + Granite recommendation |
| Government Scheme Finder | Profile-based scheme matching (student, farmer, women, MSME, senior citizen) |
| Financial Health Score | Transparent weighted score from savings rate, debt ratio, emergency fund coverage |
| PDF Report | Downloadable financial health report via ReportLab |

## 3. Tech stack

- **Backend:** Python, Flask (application-factory + Blueprint MVC structure), SQLAlchemy, SQLite
- **AI:** IBM watsonx.ai, IBM Granite (`ibm/granite-3-8b-instruct`), IBM Slate embeddings
- **RAG:** FAISS (flat L2 index), PyPDF2 for document ingestion
- **Frontend:** Vanilla HTML/CSS/JS, dark-mode glassmorphism UI
- **Orchestration reference:** LangFlow flow (see `/langflow`)

## 4. Project structure

```
finguide-ai/
├── app/
│   ├── agents/          planner, intent, knowledge(RAG), budget, loan,
│   │                     scam, scheme, health, investment, savings_goal,
│   │                     quiz, response agents
│   ├── models/           SQLAlchemy models (User, ChatMessage, BudgetPlan,
│   │                     QuizScore, FinancialReport, ExpenseEntry)
│   ├── routes/           Flask blueprints (chat, budget, scam, schemes,
│   │                     dashboard, quiz, tools, pages)
│   ├── services/         watsonx_client.py, rag_service.py
│   └── utils/            pdf_report.py
├── documents/             source documents for RAG (RBI/NPCI/govt PDFs go here)
│   └── index/             generated FAISS index + metadata (gitignored)
├── scripts/
│   └── build_index.py     document → embeddings → FAISS index builder
├── static/                css/js assets
├── templates/              landing.html, chat.html, dashboard.html
├── langflow/
│   └── finguide_ai_flow.json   exported LangFlow workflow
├── docs/
│   ├── diagrams/           architecture, sequence, workflow, use case, ER
│   │                       (.dot source + rendered .png)
│   ├── IBM_Submission_FinGuide_AI.docx   full written submission
│   └── IBM_Submission_FinGuide_AI.pptx   11-slide project deck
├── config.py
├── run.py
├── requirements.txt
└── .env.example
```

## 5. Extra features (dashboard)

Beyond the core chat assistant, the Dashboard (`/dashboard`) includes:

- **EMI Calculator** — exact amortization formula
- **Financial Health Score** — savings / debt / emergency-fund composite
- **Scam / Fraud Checker** — paste any SMS/email/link for a risk score
- **Government Scheme Finder** — profile-based matching
- **Savings Goal Planner** — required monthly contribution to hit a target
- **Investment Risk Meter** — short questionnaire → suggested asset allocation
- **Currency Converter** — quick reference-rate conversion
- **Financial Literacy Quiz** — scored, topic-based question bank
- **Expense Tracker** — log and categorize spending, stored per session
- **PDF Report Export** — downloadable financial health report

## 6. Setup — full execution steps

### 6.1 IBM Cloud + watsonx.ai

1. Create a free **IBM Cloud Lite** account at cloud.ibm.com.
2. Create a **watsonx.ai** project from the IBM Cloud catalog.
3. Under the project's **Manage** tab, note the **Project ID**.
4. Generate an **API key** under IBM Cloud → Manage → Access (IAM) → API keys.
5. Note your region's watsonx URL (e.g. `https://us-south.ml.cloud.ibm.com`).

### 6.2 Local installation

```bash
# 1. Unzip the project and enter it
unzip finguide-ai.zip -d finguide-ai
cd finguide-ai

# 2. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment variables
cp .env.example .env
# now edit .env and fill in WATSONX_API_KEY, WATSONX_PROJECT_ID, WATSONX_URL
```

### 6.3 Build the RAG knowledge base

Drop RBI / NPCI / government financial literacy PDFs into `/documents`
(a starter `.txt` file is already included so the app runs out of the box),
then build the FAISS index:

```bash
python scripts/build_index.py
```

This requires live `WATSONX_API_KEY` / `WATSONX_PROJECT_ID` values, since it
calls IBM's Slate embedding model. Re-run it any time `/documents` changes.

### 6.4 Run the app

```bash
python run.py
# open http://localhost:5000        -> landing page
# open http://localhost:5000/app    -> chat assistant
# open http://localhost:5000/dashboard -> calculators & tools
```

For production:

```bash
gunicorn -w 4 -b 0.0.0.0:5000 "run:app"
```

> **Note:** If `WATSONX_API_KEY` / `WATSONX_PROJECT_ID` are left unset, the
> app still runs fully — every calculator (budget, EMI, health score, scam
> rules, quiz, savings goal, investment risk) works with real math, and chat
> replies fall back to a clearly labelled offline stub instead of a live
> Granite call. This makes local development and demoing possible without
> live credentials.

### 6.5 Import the LangFlow workflow

1. Install and launch LangFlow (`pip install langflow && langflow run`, or
   use IBM's hosted LangFlow if available in your account).
2. In the LangFlow UI, choose **Import Flow** and select
   `langflow/finguide_ai_flow.json`.
3. Open each `WatsonxModel` node and attach your watsonx.ai project
   credentials (the JSON stores `{WATSONX_PROJECT_ID}` as a placeholder).
4. Run the flow to visually trace a request through Intent Classifier →
   Retriever → Planner → specialist branch → Response Agent → Chat Output.

### 6.6 Regenerate diagrams (optional)

Diagram sources are Graphviz `.dot` files under `docs/diagrams/`. To
regenerate the PNGs after editing them:

```bash
cd docs/diagrams
for f in architecture workflow use_case er_diagram sequence; do
  dot -Tpng -Gdpi=150 ${f}.dot -o ${f}.png
done
```

### 6.7 Submission documents

- `docs/IBM_Submission_FinGuide_AI.docx` — full written submission covering
  problem statement, solution, architecture, tech stack, LangFlow
  components, role of agentic AI, novelty, token usage, and future scope
  (all five diagrams embedded).
- `docs/IBM_Submission_FinGuide_AI.pptx` — 11-slide project presentation
  ready to present or adapt.

## 7. LangFlow

`/langflow/finguide_ai_flow.json` contains the exported flow definition
mirroring the agent pipeline (Chat Input → Intent Classifier → Retriever →
Granite → Planner → specialist agents → Response Agent → Chat Output) for
visual editing and IBM SkillsBuild submission purposes. See §6.5 above for
import steps.

## 8. Security notes

- No IBM credential is ever hard-coded; everything is read from `.env`
  (excluded from version control).
- The Scam Detection Agent and system prompt explicitly refuse to request
  OTPs, PINs, passwords, or full account numbers from users.
- All API inputs are validated server-side before use.

## 9. Future scope

- Multilingual support (Hindi + regional languages) via Granite's
  multilingual variants.
- Live scheme data sync from myscheme.gov.in.
- Bank-statement upload for automatic expense categorization.
- WhatsApp Business API integration for scam-checking on the go.

---
*This project does not provide professional financial advice. It is a
financial-literacy education tool.*
