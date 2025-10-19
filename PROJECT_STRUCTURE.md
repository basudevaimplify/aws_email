# Cold Email Generator Agent - Project Structure

## 📁 Core Application Files

```
cold-email-generator-agent/
├── main.py                          # Main Streamlit application
├── bedrock_client.py                # AWS Bedrock LLM integration
├── mail_sync.py                     # Gmail IMAP/SMTP with delete functionality
├── company.py                       # Apify web scraping integration
├── requirements.txt                 # Python dependencies
├── .env                            # Environment variables (not in git)
└── test.csv                        # Sample lead data
```

## 📋 Documentation

```
├── README.md                        # Main project documentation
├── PROJECT_STORY.md                 # Hackathon submission story
├── DELETE_FUNCTIONALITY.md          # Delete feature documentation
└── PROJECT_STRUCTURE.md             # This file
```

## 🚀 Deployment Files

```
├── Dockerfile                       # Docker container configuration
├── Dockerrun.aws.json              # Elastic Beanstalk Docker config
├── deploy-beanstalk-now.sh         # Deployment script
├── check-deployment.sh             # Deployment status checker
├── DEPLOY_BEANSTALK_QUICK.md       # Deployment guide
└── .ebextensions/                  # Beanstalk configuration
    ├── 01_environment.config       # Environment settings
    └── 02_ecr_auth.config         # ECR authentication
```

## 🗂️ Data & Configuration

```
├── data/                           # Runtime data (created automatically)
│   ├── gmail_inbox.json           # Cached inbox messages
│   ├── sent_emails.json           # Sent email records
│   ├── followups.json             # Follow-up sequences
│   ├── apple_faiss.index          # FAISS vector index
│   └── apple_faiss_meta.pkl       # FAISS metadata
├── .streamlit/
│   └── config.toml                # Streamlit configuration
└── apple_full_product_details.pdf # Knowledge base document
```

## 🔧 Development Files

```
├── .dockerignore                   # Docker build exclusions
├── .gitignore                     # Git exclusions
└── .agent/                        # Agent specifications
    ├── README.md
    ├── system/
    │   └── project_architecture.md
    └── sop/
        ├── api_integration.md
        ├── development_workflow.md
        └── troubleshooting.md
```

## 🎯 Kiro Specifications

```
└── .kiro/
    └── specs/
        └── aws-ai-agent/
            ├── requirements.md     # Feature requirements
            ├── design.md          # System design
            └── tasks.md           # Implementation tasks
```

## 🗑️ Removed Files

The following unnecessary files have been cleaned up:
- Multiple deployment guides (consolidated into one)
- Duplicate deployment scripts
- App Runner configs (using Beanstalk only)
- Nginx proxy configs (not needed)
- WebSocket fix docs (resolved)
- Migration guides (completed)
- Quick fix documents (applied)

## 📦 Essential Files Only

**Application:** 4 files  
**Documentation:** 4 files  
**Deployment:** 6 files  
**Configuration:** 3 directories  

**Total:** Clean, minimal structure with only what's needed!

---

**Last Updated:** 2025-10-20  
**Status:** Production Ready ✅
