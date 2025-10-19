# Cold Email Generator Agent

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![AWS Bedrock](https://img.shields.io/badge/AWS-Bedrock-orange.svg)](https://aws.amazon.com/bedrock/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-red.svg)](https://streamlit.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An end-to-end autonomous outreach assistant that automates the entire cold email workflow — from research to personalized outreach and intelligent follow-ups — powered by **Amazon Bedrock**, **Streamlit**, and **LangGraph**.

> **🚀 Built for AWS:** This system leverages Amazon Bedrock LLMs (Claude/Nova), RAG knowledge bases, and AWS-ready architecture (S3, DynamoDB, EventBridge) to deliver grounded, context-aware outreach at scale.

## 📺 Demo

[Live Demo](http://Email-assistant-env.eba-eqwkrhf2.us-east-1.elasticbeanstalk.com) | [Video Walkthrough](#) | [Documentation](PROJECT_STORY.md)

---

## 🌟 Inspiration

Cold emailing is a critical part of sales and partnerships, but it's also tedious and time-consuming. SDRs and founders spend hours researching prospects, drafting outreach, and remembering to follow up. We were inspired to ask:

**"What if an AI agent could handle all of this — from research to personalized outreach and follow-ups — while staying grounded in real product knowledge?"**

---

## 💡 What it does

The Cold Email Generator Agent automates the complete outreach workflow:

- **Researches companies** using Apify scraping
- **Crafts personalized cold emails** and bulk campaigns powered by Amazon Bedrock LLMs
- **Uses a RAG knowledge base** (Apple product catalog in demo) to generate accurate replies
- **Manages follow-up sequences** with stop rules when leads reply
- **Syncs with Gmail** (SMTP/IMAP) to send, receive, and thread conversations
- **Marks dead leads automatically** when no response is detected after follow-ups
- **Supports manual editing** of drafts and replies, keeping humans in the loop

---

## ✨ Key Features

| Capability | Details |
| --- | --- |
| Conversational Lead Intake | LLM-powered chat captures lead fields (Name, Email, Company, Job Title, Website). When all fields are gathered, the supervisor agent automatically generates the first draft. |
| CSV Bulk Uploads | Upload a CSV of leads to bulk-trigger the pipeline. Company data is scraped via Apify and merged with lead details before drafting personalized emails. |
| RAG Knowledge Base | Incoming inbox questions trigger auto-generated responses using FAISS embeddings on `apple_full_product_details.pdf` — grounded, context-aware replies without hallucinations. |
| Gmail Sync Dashboard | "Sync Mail" view mirrors Gmail with Inbox, Sent Mail, Drafts, and Follow-ups (including dead leads). Replies stop follow-ups automatically. |
| Intelligent Follow-ups | Autonomous follow-up sequences with configurable timing. State machine respects replies, unsubscribes, and dead leads. |
| Supervisor Agent | Manages pipeline routing: scraping, drafting, error handling, inbox monitoring, and hand-offs between components. |

---

## 🛠️ How we built it

- **Frontend**: Streamlit app for lead intake, CSV uploads, and email dashboard
- **Reasoning & Drafting**: Amazon Bedrock (Claude/Nova) for email generation, follow-ups, and KB replies
- **Scraping**: Apify actors integrated through a Python wrapper
- **Knowledge Base**: FAISS embeddings on `apple_full_product_details.pdf` → later extendable to Bedrock Knowledge Bases
- **Email Transport**: Gmail SMTP/IMAP for sending, syncing inbox, and threading
- **Follow-up Engine**: State machine with timers (mimicked via EventBridge in AWS-ready architecture)
- **Storage**: JSON state locally (upgrade path to DynamoDB + S3)

---

## 🧱 Architecture Overview

```
Streamlit (UI)
├── Home
│   ├── Chat Interface (LLM lead intake)
│   ├── CSV Upload
│   └── Draft/Insight Display
└── Sync Mail
    ├── Inbox (Gmail threads, KB replies, follow-up eval)
    ├── Sent Mail
    ├── Drafts
    └── Follow-ups (active + dead leads)

LangGraph Workflow (main.py)
├── Supervisor Node → loads CSV rows, schedules agents
├── Company Scraper Node → company.py (Apify)
├── Email Writer Node → Bedrock LLM drafts
└── UI Dispatch Node → notifies UI when drafts ready

Support Modules
├── FAISS embeddings (apple_full_product_details.pdf)
├── Follow-up engine (data/followups.json)
├── Gmail sync (mail_sync.py) via IMAP + SMTP sends
└── Session caches / CSV persistence (chat leads, uploads)
```

### Main Components
- `main.py`: Streamlit app, LangGraph orchestrator, chat workflow, follow-up scheduler, Gmail dashboard.
- `company.py`: Apify-based company website crawler.
- `mail_sync.py`: IMAP fetch + JSON caching, now enhanced with Gmail thread metadata.
- `data/`: runtime artifacts (`sent_emails.json`, `followups.json`, `gmail_inbox.json`, FAISS index, chat lead CSV).

---

## ⚙️ Prerequisites

1. **Python 3.10+**
2. **AWS Account** with Bedrock access enabled
3. Environment variables in `.env`:
   ```bash
   AWS_ACCESS_KEY_ID=your_aws_access_key
   AWS_SECRET_ACCESS_KEY=your_aws_secret_key
   AWS_REGION=us-east-1
   BEDROCK_MODEL_ID=anthropic.claude-3-5-sonnet-20240620-v1:0
   SMTP_USER=your_gmail_address
   SMTP_PASS=your_gmail_app_password
   APIFY_API_KEY=your_apify_token
   # Optional: existing Gmail cache files will be created automatically
   ```

> **Gmail Note:** Use an App Password (requires 2FA). The app syncs Inbox, Sent, and All Mail, and auto-sends follow-ups via SMTP.  
> **AWS Note:** Ensure your AWS account has Bedrock model access enabled for Claude and Nova models in your region.

---

## 🚀 Installation & Run

### Quick Start

```bash
# Clone the repository
git clone https://github.com/basudevaimplify/aws_email.git
cd aws_email

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your AWS credentials, Gmail, and Apify API keys

# Launch Streamlit app
streamlit run main.py
```

The app will be available at `http://localhost:8501`

### Environment Variables

Create a `.env` file with the following:

```bash
AWS_ACCESS_KEY_ID=your_aws_access_key
AWS_SECRET_ACCESS_KEY=your_aws_secret_key
AWS_REGION=us-east-1
BEDROCK_MODEL_ID=us.anthropic.claude-3-5-sonnet-20241022-v2:0
SMTP_USER=your_email@gmail.com
SMTP_PASS=your_gmail_app_password
APIFY_API_KEY=your_apify_api_key
```

See [.env.example](.env.example) for a complete template.

---

## 🗂️ Workflow Walkthrough

1. **Home → Chat Interface**
   - Begin talking to the assistant. It prompts for missing lead fields.
   - Once all required fields are collected, a draft is generated automatically; the chat resets for the next lead.

2. **Home → Upload CSV**
   - Upload a CSV with columns similar to `test.csv` (`Name, Email, Phone, Company, Job Title, Website`).
   - LangGraph runs: scrape company data (if missing), call Amazon Bedrock for personalized JSON drafts, render them in the UI.

3. **Draft Emails**
   - Appears only when drafts exist. Edit subjects/bodies and press **Send** to dispatch via Gmail SMTP. Each send schedules follow-ups.

4. **Sync Mail**
   - **Inbox**: Threaded Gmail view with knowledge-base reply buttons.
   - **Sent Mail**: Shows emails sent through the app.
   - **Drafts**: Streamlit editor for drafts captured from Gmail or pipeline.
   - **Follow-ups**: Status of each sequence, including dead leads.

---

## 🔁 Follow-up Logic

```
Initial Send (manual or chat/CSV)
└── after 1 min → Follow-up 1 (LLM)
    └── after 5 min → Follow-up 2 (LLM)
        └── after 10 min → Follow-up 3 (LLM)
            └── after 10 min → Mark Dead Lead
```

- Any reply detected in Inbox stops the sequence immediately.
- Follow-up history is tracked in `data/followups.json` and surfaced in the Follow-ups tab.

---

## 🧪 Development Notes

- **LangGraph State** (`PipelineState`) stores CSV rows, company info, drafts, and metadata; results are cached into `st.session_state` so the UI stays reactive.
- **Knowledge Base**: FAISS index is built on first run from `apple_full_product_details.pdf`. JSON context is fetched for question-style emails.
- **Normalization**: All LLM responses are validated via `normalize_draft_payload` and `ensure_dict_draft` to prevent malformed drafts from crashing the UI.
- **Session Resets**: Chat state (`chat_history`, `chat_lead_data`, `chat_notes`) persists until a draft is generated or the user resets.

---

## 📁 Project Structure

```
Personalised_LangGraph/
├── main.py                 # Streamlit app + LangGraph orchestrator
├── bedrock_client.py       # Amazon Bedrock LLM integration
├── mail_sync.py            # Gmail IMAP/SMTP integration
├── company.py              # Apify scraper wrapper
├── requirements.txt        # Python dependencies
├── data/
│   ├── followups.json
│   ├── gmail_inbox.json
│   ├── sent_emails.json
│   └── apple_faiss.*       # FAISS index + metadata
├── test.csv                # sample leads
├── apple_full_product_details.pdf
└── README.md               # (this document)
```

---

## 🧾 Environment Cleanup

- Clear chat state: reset conversation on Home
- Clear Gmail cache/follow-up history: delete JSON files in `data/` (they auto-regenerate)
- Remove `.venv` if needed: `rm -rf .venv` and recreate with `python -m venv venv`

---

## 🚧 Challenges we ran into

- **Grounding responses** in the KB while avoiding hallucinations
- **Handling bulk vs. single outreach flows** without breaking personalization
- **Rate limits and threading issues** with Gmail SMTP/IMAP
- **Designing autonomous follow-up logic** that respects replies, unsubscribes, and dead leads
- **Smoothly integrating multiple moving parts** (Apify, SMTP, RAG, LLMs) into one workflow

---

## 🏆 Accomplishments that we're proud of

✅ Built a **fully working autonomous outreach agent** end-to-end in a short timeframe  
✅ Integrated **multi-modal tools**: scraping, KB retrieval, LLM drafting, and email sync  
✅ Achieved **grounded, context-aware replies** from a PDF catalog via RAG  
✅ Created a **human-in-the-loop workflow** with manual draft/reply editing  
✅ Designed an **AWS-ready architecture** using Bedrock, S3, DynamoDB, and EventBridge

---

## 📚 What we learned

- How to combine **reasoning LLMs + tool execution** with AgentCore-style design
- Practical lessons in **RAG pipelines, embeddings, and knowledge retrieval**
- The importance of **deliverability safeguards** (rate limiting, retries, unsubscribe logic)
- How **autonomy + manual override** creates trust in AI systems
- **AWS service orchestration**: Bedrock for LLMs, S3 for storage, DynamoDB for state, EventBridge for autonomous scheduling

---

## 🙋 Support & Extension Ideas

- Replace the Apple PDF FAISS index with your own catalog
- Adjust `FOLLOWUP_SCHEDULE` in `main.py` to customize cadence
- Extend LangGraph pipeline with additional agents (e.g., CRM sync)
- Deploy the Streamlit app with `streamlit run main.py --server.port 8501 --server.address 0.0.0.0` for remote access
- Switch between different Bedrock models by updating `BEDROCK_MODEL_ID` in `.env`

---

## 🚀 What's next for Cold Email Generator Agent

### Roadmap

🔹 **Bedrock Knowledge Bases migration** for scalable RAG beyond FAISS  
🔹 **SES + EventBridge integration** for serverless email handling and follow-ups  
🔹 **Amazon Q integration** for explainability ("why this draft?") and internal Q&A  
🔹 **CRM integrations** (Salesforce, HubSpot) to log leads automatically  
🔹 **Multi-document KBs** (product catalogs, pricing sheets, FAQs)  
🔹 **Advanced analytics dashboard** for outreach performance, reply rates, and lead scoring

### Current AWS Integration Status

We're enhancing this system with deeper Amazon Bedrock integration:

**✅ Completed**
- Amazon Bedrock LLM Integration (Claude/Nova models)
- RAG Knowledge Base with FAISS embeddings
- AWS-ready architecture design (S3, DynamoDB, EventBridge)

**🚧 In Progress**
- Bedrock AgentCore primitives implementation
- Bedrock Knowledge Bases migration
- AWS Lambda action groups

**📋 Planned**
- Amazon SES for email delivery
- EventBridge for autonomous scheduling
- Amazon Q for explainability
- CloudWatch monitoring and analytics

For detailed requirements and design documents, see the `.kiro/specs/aws-ai-agent/` directory.

---

Happy prospecting! 🚀
