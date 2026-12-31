# Atlas Marketing Intelligence Assistant

AI-powered marketing intelligence and reporting system for Northstar Systems. Upload campaign data and strategy documents, ask natural-language questions, generate standardized HTML reports, and automate email delivery via n8n.

## Project Overview

The Atlas Marketing Intelligence Assistant helps the Northstar Systems Marketing Team:
- Upload structured campaign performance data (CSV/Excel) and marketing strategy documents (PDF/TXT)
- Ask natural-language questions about marketing metrics and strategy
- Get accurate answers from pandas-based calculations or RAG document retrieval
- Generate standardized HTML performance reports
- Automate report delivery by email through an n8n webhook

## Tech Stack

- **Python 3.14**
- **Gradio** — web UI
- **pandas** — campaign data analysis
- **LangChain** + **DeepSeek** — RAG-based document Q&A
- **FAISS** + **sentence-transformers** — vector embeddings and retrieval
- **pdfplumber** — PDF text extraction
- **openpyxl** — Excel support
- **python-dotenv** — environment configuration
- **n8n** — automated email delivery via webhook

## Project Structure

```
Project/
├── app.py                      # Gradio UI (main entry point)
├── backend.py                  # Business logic: routing, metrics, analysis
├── requirements.txt            # Python dependencies
├── .env.example                # Configuration template (copy to .env)
├── .env                        # Local environment variables (NOT committed)
├── test_app.py                 # Tests
├── Send Marketing Report.json  # n8n workflow export
├── sample_data/
│   ├── marketing_campaigns.csv
│   ├── marketing_strategy.pdf
│   ├── marketing_strategy.docx
│   └── README_sample_data.md
├── utils/
│   ├── analysis.py             # pandas metrics, CPL, comparative analysis
│   ├── ingestion.py            # CSV/Excel loading and validation
│   ├── rag.py                  # RAG retrieval and document Q&A
│   ├── report.py               # HTML report generation
│   ├── validation.py           # Data validation
│   └── n8n/
│       └── webhook.py          # n8n webhook email client
└── screenshots/
```

## Quick Start

### 1. Install dependencies

```powershell
pip install -r requirements.txt
```

### 2. Configure environment

Copy `.env.example` to `.env` and fill in your values:

```powershell
Copy-Item .env.example .env
```

Edit `.env`:

```env
# DeepSeek API configuration (for LLM-synthesized RAG answers)
DEEPSEEK_API_KEY=your_deepseek_api_key_here
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat

# Optional: local SentenceTransformer embedding model for FAISS
EMBEDDING_MODEL=all-MiniLM-L6-v2
ALLOW_MODEL_DOWNLOAD=false

# n8n Webhook URL for automated email delivery (FR-09)
# Example: https://your-instance.app.n8n.cloud/webhook/send-report
N8N_WEBHOOK_URL=http://localhost:5678/webhook/send-report
```

> **Security:** Never commit `.env` to version control. It contains API keys and webhook URLs.

### 3. Run the application

```powershell
python app.py
```

Open the Gradio URL shown in the terminal (typically `http://127.0.0.1:7860`).

## How to Use

### Step 1 — Upload sources
Upload a campaign CSV or Excel file, and optionally a strategy PDF/TXT document.

### Step 2 — Ask & Analyze
Enter a natural-language question and click **Process & Analyze**:
- **Numeric questions** (spend, leads, conversions, CPL, monthly trends) → answered via pandas calculations
- **Strategy questions** (benchmarks, guidelines, review rules) → answered via RAG from the strategy document

Sample questions:
- "What is the total advertising spend?"
- "Which channel has the lowest cost per lead?"
- "What is the internal CPL benchmark for Search Ads?"
- "What should the team review when a campaign exceeds its CPL benchmark?"

### Step 3 — Insights & Report
View the assistant's answer, generated HTML performance report, and structured metrics.

### Step 4 — Deliver Report via Email
Enter a recipient email and click **Send Report Email**. The report is sent through your configured n8n webhook.

## n8n Webhook Setup (FR-09)

The app POSTs a JSON payload to `N8N_WEBHOOK_URL`:

```json
{
  "recipient": "manager@northstarsystems.com",
  "report_title": "Atlas Marketing Performance Report",
  "html_report": "<html>...</html>"
}
```

### Using n8n Cloud (recommended)

1. Log in to your n8n Cloud instance.
2. Create a new workflow and add a **Webhook** trigger node:
   - HTTP Method: `POST`
   - Path: `send-report`
   - Authentication: None (or secure as needed)
3. Add an **Email** node (Gmail/SMTP/SendGrid) mapped to:
   - To: `{{ $json.recipient }}`
   - Subject: `{{ $json.report_title }}`
   - Body/HTML: `{{ $json.html_report }}`
4. Add a **Respond to Webhook** node returning JSON feedback.
5. Save and **Activate** the workflow.
6. Copy the production webhook URL into `.env`:

```env
N8N_WEBHOOK_URL=https://your-instance.app.n8n.cloud/webhook/send-report
```

### Using local n8n

1. Run n8n locally (`npx n8n` or `docker`).
2. Create the same workflow with path `send-report`.
3. Set `.env`:

```env
N8N_WEBHOOK_URL=http://localhost:5678/webhook/send-report
```

## Functional Requirements

| ID | Requirement |
|----|-------------|
| FR-01 | Marketing data ingestion and initial assessment |
| FR-02 | Data validation and preparation |
| FR-03 | Strategy document processing for RAG |
| FR-04 | AI-powered marketing strategy Q&A |
| FR-05 | Core marketing performance metrics (spend, leads, conversions, highest-conversion campaign) |
| FR-06 | Channel efficiency (CPL) and comparative analysis |
| FR-07 | Gradio UI with question routing |
| FR-08 | Fixed-format HTML performance report |
| FR-09 | n8n webhook integration and automated email delivery |
| FR-10 | End-to-end testing, security, and handover |

## Security

- Do not hardcode or commit DeepSeek API keys, SMTP passwords, or webhook secrets.
- Use `.env.example` for configuration placeholders; keep `.env` out of version control.
- Numerical results are calculated by pandas, not generated by the LLM, ensuring calculation accuracy.

## Running Tests

```powershell
pytest
```

## 15-Minute Video Explanation

A 15-minute video walkthrough covering the full project — feature demo, n8n webhook setup, end-to-end email delivery, and code walkthrough — is available here:

> **[https://drive.google.com/file/d/1xPREinhmhG0dT92Sfg7rDDqMLf2lbBRF/view?usp=sharing]** *(goom link)*

## Sample Data

Sample campaign data is provided in `sample_data/marketing_campaigns.csv` (78 records, August–October 2026) and `sample_data/marketing_strategy.pdf`.
