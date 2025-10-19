# Project Architecture Documentation

## Project Overview

**Personalised LangGraph** is an end-to-end multi-agent outreach assistant that automates the entire cold email workflow from lead intake to follow-up sequences. Originally built with Streamlit, LangGraph, and OpenAI, the system is being enhanced with **Amazon Bedrock AgentCore** and reasoning LLMs to meet AWS AI agent qualifications.

> **🚀 AWS Bedrock Integration**: The system is being enhanced with Amazon Bedrock AgentCore primitives, Claude 3.5 Sonnet reasoning LLM, and Bedrock Knowledge Bases while maintaining the existing Streamlit frontend and Python backend.

### Project Goals
- Automate cold email outreach with personalized content
- Provide intelligent lead intake through conversational AI
- Enable bulk processing of leads via CSV uploads
- Implement automated follow-up sequences with reply detection
- Integrate Gmail for seamless email management
- Offer knowledge-base powered customer support responses
- **NEW**: Leverage AWS Bedrock for autonomous decision-making and orchestration
- **NEW**: Use reasoning LLMs for intelligent workflow routing

## Tech Stack

### Frontend Framework
- **Streamlit**: Python-based web application framework for data apps
- **Python 3.10+**: Core runtime environment

### AI & Orchestration
- **Amazon Bedrock**: AWS-native AI service for LLMs and agent orchestration
  - **Claude 3.5 Sonnet**: Reasoning LLM for autonomous decision-making
  - **Amazon Nova**: Alternative LLM option
  - **Bedrock AgentCore**: Action groups and workflow orchestration
  - **Bedrock Knowledge Bases**: Managed vector search with Titan Embeddings
- **LangGraph**: Multi-agent workflow orchestration and state management
- **OpenAI GPT** (Legacy): Being replaced by Bedrock models

### AWS Services
- **AWS Lambda**: Serverless function execution for action groups
- **Amazon CloudWatch**: Logging, monitoring, and alerting
- **AWS Secrets Manager**: Secure credential storage
- **AWS IAM**: Authentication and authorization
- **boto3**: AWS SDK for Python

### Data & Storage
- **JSON Files**: Local file-based data persistence (sent_emails.json, followups.json)
- **FAISS**: Vector database for knowledge base (being migrated to Bedrock Knowledge Bases)
- **Pandas**: CSV processing and data manipulation

### External Integrations
- **Gmail IMAP/SMTP**: Email synchronization and sending
- **Apify**: Web scraping for company research

### Package Management
- **UV**: Modern Python package manager for dependency management
- **pyproject.toml**: Project configuration and dependencies

## System Architecture

### Current Architecture (Streamlit + OpenAI)
```
┌─────────────────────────────────────────────────────────────────┐
│                    Streamlit Frontend                            │
│  • Chat Interface  • CSV Upload  • Email Drafts  • Gmail Sync   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    LangGraph Workflow                            │
│  • Supervisor Node  • Company Scraper  • Email Writer           │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│              External Services & Storage                         │
│  • OpenAI API  • Apify  • Gmail  • JSON Files  • FAISS          │
└─────────────────────────────────────────────────────────────────┘
```

### Enhanced Architecture (Streamlit + AWS Bedrock)
```
┌─────────────────────────────────────────────────────────────────┐
│                    Streamlit Frontend (Preserved)                │
│  • Chat Interface  • CSV Upload  • Email Drafts  • Gmail Sync   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ boto3 SDK
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Amazon Bedrock Agent (NEW)                    │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  Reasoning LLM (Claude 3.5 Sonnet - Decision Making)     │  │
│  └───────────────────────────────────────────────────────────┘  │
│                              │                                   │
│         ┌────────────────────┼────────────────────┐             │
│         ▼                    ▼                    ▼             │
│  ┌─────────────┐  ┌──────────────────┐  ┌─────────────────┐   │
│  │ Action      │  │ Action Group 2   │  │ Action Group 3  │   │
│  │ Group 1     │  │ Email Generation │  │ Company         │   │
│  │ Lead Mgmt   │  │                  │  │ Research        │   │
│  └─────────────┘  └──────────────────┘  └─────────────────┘   │
│                              │                                   │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  Bedrock Knowledge Base (Titan Embeddings + Vector Search)│  │
│  └───────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ Invoke
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    AWS Lambda Functions (NEW)                    │
│  • lambda_supervisor  • lambda_scraper  • lambda_email_writer   │
│  (Wraps existing Python functions from LangGraph)               │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│              External Services & Storage (Preserved)             │
│  • Apify API  • Gmail API  • JSON Files  • CloudWatch           │
└─────────────────────────────────────────────────────────────────┘
```

### High-Level Architecture (Legacy - For Reference)
```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   React Frontend│────│  FastAPI Backend │────│  External APIs  │
│                 │    │                  │    │                 │
│ • Chat Interface│    │ • REST Endpoints │    │ • OpenAI        │
│ • CSV Upload    │    │ • WebSocket      │    │ • Gmail IMAP    │
│ • Email Drafts  │    │ • LangGraph Core │    │ • Apify         │
│ • Gmail Sync    │    │ • Auth & Session │    │                 │
└─────────────────┘    └──────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                    ┌──────────────────┐
                    │   Data Layer     │
                    │                  │
                    │ • Supabase DB    │
                    │ • Supabase Auth  │
                    │ • FAISS Index    │
                    │ • Redis Cache    │
                    │ • Supabase Storage│
                    └──────────────────┘
```

### Component Architecture

#### 1. React Frontend (`frontend/`)
**Modern Web Interface**
- **Dashboard**: Main interface with navigation and overview
- **Chat Interface**: Real-time conversation with AI for lead intake
- **Lead Management**: CSV upload, lead editing, and bulk operations
- **Email Composer**: Draft editing and sending interface
- **Gmail Integration**: Inbox, sent mail, and thread management
- **Follow-up Dashboard**: Active sequences and dead lead management
- **Real-time Updates**: WebSocket connections for live updates

#### 2. FastAPI Backend (`backend/`)
**RESTful API Server**
- **Authentication**: JWT-based user authentication and authorization
- **REST Endpoints**: CRUD operations for leads, emails, and campaigns
- **WebSocket Support**: Real-time communication for chat and updates
- **Background Tasks**: Async processing for email generation and sending
- **File Upload**: CSV processing and file management
- **Session Management**: User state and preferences

#### 3. LangGraph Workflow Engine
**Multi-Agent Orchestration**

**Supervisor Node**
- Coordinates workflow execution
- Manages state transitions
- Handles error recovery
- Routes between different agents

**Company Scraper Node** (`company.py`)
- Apify-based web scraping
- Company information extraction
- Fallback handling for scraping failures
- Content cleaning and structuring

**Email Writer Node**
- OpenAI-powered email generation
- JSON-structured output validation
- Personalization using company data
- Template-based email formatting

**UI Dispatch Node**
- Workflow completion signaling
- State preparation for UI consumption
- Error aggregation and reporting

#### 4. Gmail Integration (`mail_sync.py`)
**Email Management Layer**
- **IMAP Integration**: Fetch emails from multiple folders
- **SMTP Sending**: Automated email dispatch
- **Thread Management**: Email conversation tracking
- **Metadata Extraction**: Gmail-specific identifiers and threading

#### 5. Knowledge Base System
**FAISS-Powered Q&A**
- **PDF Processing**: Extract and chunk Apple product documentation
- **Vector Embeddings**: OpenAI text-embedding-3-small model
- **Similarity Search**: Context retrieval for customer queries
- **Response Generation**: LLM-powered answers using retrieved context

#### 6. Follow-up Engine
**Automated Sequence Management**
- **Configurable Schedules**: Multi-stage follow-up timing
- **Reply Detection**: Automatic sequence termination
- **Dead Lead Management**: Inactive lead identification
- **LLM-Generated Content**: Personalized follow-up messages

## Data Models

### Database Schema (Supabase)

#### Users Table (Built-in Auth)
Supabase provides built-in authentication with the `auth.users` table. We extend it with a profiles table:

```sql
-- Profiles table (extends Supabase auth.users)
CREATE TABLE profiles (
    id UUID REFERENCES auth.users(id) PRIMARY KEY,
    full_name VARCHAR(255),
    avatar_url VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Enable RLS (Row Level Security)
ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;

-- Policy: Users can only see their own profile
CREATE POLICY "Users can view own profile" ON profiles
    FOR SELECT USING (auth.uid() = id);

-- Policy: Users can update their own profile
CREATE POLICY "Users can update own profile" ON profiles
    FOR UPDATE USING (auth.uid() = id);
```

#### Leads Table
```sql
CREATE TABLE leads (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES auth.users(id) NOT NULL,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL,
    company VARCHAR(255),
    job_title VARCHAR(255),
    website VARCHAR(255),
    status VARCHAR(50) DEFAULT 'active',
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Enable RLS
ALTER TABLE leads ENABLE ROW LEVEL SECURITY;

-- Policy: Users can only access their own leads
CREATE POLICY "Users can manage own leads" ON leads
    USING (auth.uid() = user_id);
```

#### Companies Table
```sql
CREATE TABLE companies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    url VARCHAR(255) UNIQUE NOT NULL,
    name VARCHAR(255),
    description TEXT,
    services JSONB,
    contact_info JSONB,
    scraped_data JSONB,
    last_scraped TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Enable RLS
ALTER TABLE companies ENABLE ROW LEVEL SECURITY;

-- Policy: All authenticated users can read companies
CREATE POLICY "Authenticated users can read companies" ON companies
    FOR SELECT USING (auth.role() = 'authenticated');
```

#### Email Campaigns Table
```sql
CREATE TABLE email_campaigns (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES auth.users(id) NOT NULL,
    name VARCHAR(255) NOT NULL,
    status VARCHAR(50) DEFAULT 'draft',
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Enable RLS
ALTER TABLE email_campaigns ENABLE ROW LEVEL SECURITY;

-- Policy: Users can manage own campaigns
CREATE POLICY "Users can manage own campaigns" ON email_campaigns
    USING (auth.uid() = user_id);
```

#### Email Drafts Table
```sql
CREATE TABLE email_drafts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    campaign_id UUID REFERENCES email_campaigns(id),
    lead_id UUID REFERENCES leads(id),
    user_id UUID REFERENCES auth.users(id) NOT NULL,
    subject VARCHAR(255) NOT NULL,
    body TEXT NOT NULL,
    status VARCHAR(50) DEFAULT 'draft',
    sent_at TIMESTAMP,
    metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Enable RLS
ALTER TABLE email_drafts ENABLE ROW LEVEL SECURITY;

-- Policy: Users can manage own email drafts
CREATE POLICY "Users can manage own email drafts" ON email_drafts
    USING (auth.uid() = user_id);
```

#### Follow-ups Table
```sql
CREATE TABLE followups (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lead_id UUID REFERENCES leads(id),
    initial_email_id UUID REFERENCES email_drafts(id),
    user_id UUID REFERENCES auth.users(id) NOT NULL,
    sequence_step INTEGER NOT NULL,
    scheduled_at TIMESTAMP NOT NULL,
    sent_at TIMESTAMP,
    status VARCHAR(50) DEFAULT 'scheduled',
    subject VARCHAR(255),
    body TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Enable RLS
ALTER TABLE followups ENABLE ROW LEVEL SECURITY;

-- Policy: Users can manage own followups
CREATE POLICY "Users can manage own followups" ON followups
    USING (auth.uid() = user_id);
```

### Core State Management (LangGraph)
```python
class PipelineState(TypedDict):
    user_id: str                           # User identifier
    campaign_id: str                       # Campaign identifier
    lead_ids: List[str]                    # Lead identifiers to process
    company_info: Dict[str, Dict[str, Any]] # Scraped company data
    email_drafts: List[Dict[str, Any]]     # Generated email drafts
    supervisor_decision: str                # Workflow routing decision
    current_company_url: Optional[str]      # Active scraping target
    errors: List[str]                      # Error accumulation
    metadata: Dict[str, Any]               # Additional context data
```

### API Response Models (Pydantic)

#### Lead Model
```python
class Lead(BaseModel):
    id: UUID
    name: str
    email: EmailStr
    company: Optional[str] = None
    job_title: Optional[str] = None
    website: Optional[str] = None
    status: str = "active"
    created_at: datetime
    updated_at: datetime

class LeadCreate(BaseModel):
    name: str
    email: EmailStr
    company: Optional[str] = None
    job_title: Optional[str] = None
    website: Optional[str] = None
```

#### Email Draft Model
```python
class EmailDraft(BaseModel):
    id: UUID
    campaign_id: UUID
    lead_id: UUID
    subject: str
    body: str
    status: str = "draft"
    sent_at: Optional[datetime] = None
    metadata: Optional[Dict[str, Any]] = None
    created_at: datetime

class EmailDraftCreate(BaseModel):
    lead_id: UUID
    subject: str
    body: str
    metadata: Optional[Dict[str, Any]] = None
```

#### Follow-up Model
```python
class Followup(BaseModel):
    id: UUID
    lead_id: UUID
    initial_email_id: UUID
    sequence_step: int
    scheduled_at: datetime
    sent_at: Optional[datetime] = None
    status: str = "scheduled"  # scheduled, sent, cancelled
    subject: Optional[str] = None
    body: Optional[str] = None
    created_at: datetime

class FollowupCreate(BaseModel):
    lead_id: UUID
    initial_email_id: UUID
    sequence_step: int
    scheduled_at: datetime
```

#### WebSocket Message Models
```python
class ChatMessage(BaseModel):
    type: str  # "user" | "assistant" | "system"
    content: str
    timestamp: datetime
    metadata: Optional[Dict[str, Any]] = None

class ProgressUpdate(BaseModel):
    task_id: str
    status: str  # "started" | "progress" | "completed" | "failed"
    progress: Optional[int] = None  # 0-100
    message: Optional[str] = None
    data: Optional[Dict[str, Any]] = None
```

## Integration Points

### OpenAI API Integration
- **Models Used**: gpt-4o-mini (default), text-embedding-3-small
- **Rate Limiting**: Handled by OpenAI client
- **Error Handling**: Fallback responses and retry logic
- **Token Management**: Content truncation for large inputs

### Gmail API Integration
- **Authentication**: SMTP credentials (App Password required)
- **Folder Access**: INBOX, Sent Mail, All Mail
- **Threading**: Gmail thread ID preservation
- **Metadata**: Message IDs, references, and reply-to headers

### Apify Integration
- **Actor**: apify/website-content-crawler
- **Configuration**: Optimized for speed and content quality
- **Fallback**: Domain-based company name extraction
- **Rate Limiting**: Built-in Apify client handling

## File Structure

```
Personalised_LangGraph/
├── backend/                   # FastAPI backend application
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py           # FastAPI application entry point
│   │   ├── config.py         # Configuration and settings
│   │   ├── database.py       # Database connection and models
│   │   ├── auth/             # Authentication and authorization
│   │   │   ├── __init__.py
│   │   │   ├── jwt.py        # JWT token handling
│   │   │   └── routes.py     # Auth endpoints
│   │   ├── api/              # API route handlers
│   │   │   ├── __init__.py
│   │   │   ├── leads.py      # Lead management endpoints
│   │   │   ├── campaigns.py  # Campaign management
│   │   │   ├── emails.py     # Email draft endpoints
│   │   │   ├── chat.py       # Chat WebSocket endpoints
│   │   │   └── gmail.py      # Gmail integration endpoints
│   │   ├── core/             # Core business logic
│   │   │   ├── __init__.py
│   │   │   ├── langgraph.py  # LangGraph workflow
│   │   │   ├── company.py    # Company scraper
│   │   │   ├── mail_sync.py  # Gmail integration
│   │   │   └── knowledge.py  # FAISS knowledge base
│   │   ├── models/           # Pydantic models
│   │   │   ├── __init__.py
│   │   │   ├── user.py       # User models
│   │   │   ├── lead.py       # Lead models
│   │   │   ├── email.py      # Email models
│   │   │   └── chat.py       # Chat models
│   │   ├── services/         # Business logic services
│   │   │   ├── __init__.py
│   │   │   ├── lead_service.py
│   │   │   ├── email_service.py
│   │   │   └── followup_service.py
│   │   └── utils/            # Utility functions
│   │       ├── __init__.py
│   │       ├── email_utils.py
│   │       └── file_utils.py
│   ├── alembic/              # Database migrations
│   ├── tests/                # Backend tests
│   ├── requirements.txt      # Python dependencies
│   └── Dockerfile           # Backend container
├── frontend/                 # React frontend application
│   ├── public/
│   ├── src/
│   │   ├── components/       # Reusable UI components
│   │   │   ├── common/       # Common components
│   │   │   ├── chat/         # Chat interface components
│   │   │   ├── leads/        # Lead management components
│   │   │   ├── emails/       # Email composer components
│   │   │   └── gmail/        # Gmail integration components
│   │   ├── pages/            # Page components
│   │   │   ├── Dashboard.tsx
│   │   │   ├── Leads.tsx
│   │   │   ├── Campaigns.tsx
│   │   │   ├── Gmail.tsx
│   │   │   └── Settings.tsx
│   │   ├── hooks/            # Custom React hooks
│   │   ├── services/         # API service functions
│   │   │   ├── api.ts        # Base API client
│   │   │   ├── auth.ts       # Authentication service
│   │   │   ├── leads.ts      # Lead API calls
│   │   │   ├── emails.ts     # Email API calls
│   │   │   └── websocket.ts  # WebSocket client
│   │   ├── store/            # State management (Zustand/Redux)
│   │   ├── types/            # TypeScript type definitions
│   │   ├── utils/            # Utility functions
│   │   ├── App.tsx           # Main app component
│   │   └── main.tsx          # Entry point
│   ├── package.json          # Node.js dependencies
│   ├── vite.config.ts        # Vite configuration
│   ├── tailwind.config.js    # Tailwind CSS config
│   └── Dockerfile           # Frontend container
├── docker-compose.yml        # Multi-container setup
├── .env                      # Environment variables
├── data/                     # Persistent data storage
│   ├── uploads/              # File uploads
│   ├── faiss/                # FAISS vector index
│   └── knowledge/            # Knowledge base files
└── .agent/                   # Documentation directory
    ├── system/               # System documentation
    ├── tasks/                # Feature implementation plans
    ├── sop/                  # Standard operating procedures
    └── README.md             # Documentation index
```

## Security Considerations

### Environment Variables
- **API Keys**: OpenAI, Apify tokens stored in .env
- **Email Credentials**: Gmail App Password (not regular password)
- **Sensitive Data**: No hardcoded credentials in source code

### Data Privacy
- **Local Storage**: All data stored locally in JSON files
- **No External Persistence**: No cloud database dependencies
- **Email Content**: Processed locally, only sent via user's Gmail

### Error Handling
- **Graceful Degradation**: Fallback modes for API failures
- **Input Validation**: CSV and form input sanitization
- **Rate Limiting**: Respect external API limits

## Performance Characteristics

### Scalability Limits
- **Concurrent Users**: Single-user Streamlit application
- **CSV Processing**: Optimized for hundreds of leads
- **Memory Usage**: FAISS index loaded in memory
- **API Rate Limits**: Dependent on OpenAI and Apify quotas

### Optimization Strategies
- **Caching**: LRU cache for OpenAI client and company scraper
- **Batch Processing**: Efficient CSV row processing
- **Content Truncation**: Prevent token limit exceeded errors
- **Session State**: Minimize redundant API calls

## Deployment Considerations

### Local Development
```bash
# Backend setup
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Frontend setup
cd frontend
npm install
npm run dev

# Full stack with Docker
docker-compose up --build
```

### Production Deployment
- **Backend**: FastAPI server on port 8000
- **Frontend**: React app served via Nginx on port 3000
- **Database**: PostgreSQL with connection pooling
- **Cache**: Redis for session and temporary data
- **Load Balancer**: Nginx for reverse proxy and static files
- **Container Orchestration**: Docker Compose or Kubernetes

## Related Documentation
- [Standard Operating Procedures](../sop/README.md)
- [Task Implementation Plans](../tasks/README.md)
- [API Integration Guide](../sop/api_integration.md)