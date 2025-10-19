# AWS AI Agent Design Document

## Overview

This design document outlines the technical architecture for integrating Amazon Bedrock AgentCore and reasoning LLMs into the existing Personalised LangGraph email outreach system. The solution enhances the current Streamlit application with AWS-native AI capabilities while preserving the existing workflow and user experience.

## System Architecture

### High-Level Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          Streamlit Frontend (Existing)                       │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐          │
│  │  Chat Interface  │  │   CSV Upload     │  │  Email Drafts    │          │
│  │  (Lead Intake)   │  │  (Bulk Process)  │  │  (Edit & Send)   │          │
│  └──────────────────┘  └──────────────────┘  └──────────────────┘          │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐          │
│  │  Gmail Sync      │  │  Follow-ups      │  │  Knowledge Base  │          │
│  │  (Inbox/Sent)    │  │  (Sequences)     │  │  (Q&A)           │          │
│  └──────────────────┘  └──────────────────┘  └──────────────────┘          │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ boto3 SDK
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Amazon Bedrock Agent (NEW)                            │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                    Bedrock Reasoning LLM                               │  │
│  │              (Claude 3.5 Sonnet - Decision Making)                     │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                    │                                         │
│                    ┌───────────────┼───────────────┐                        │
│                    ▼               ▼               ▼                        │
│  ┌──────────────────────┐ ┌──────────────────┐ ┌──────────────────────┐   │
│  │   Action Group 1     │ │  Action Group 2  │ │  Action Group 3      │   │
│  │  Lead Management     │ │ Email Generation │ │ Company Research     │   │
│  └──────────────────────┘ └──────────────────┘ └──────────────────────┘   │
│            │                       │                      │                  │
│            └───────────────────────┼──────────────────────┘                 │
│                                    ▼                                         │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                    Bedrock Knowledge Base                              │  │
│  │              (Apple Product Documentation)                             │  │
│  │              Titan Embeddings + Vector Search                          │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ Invoke
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                          AWS Lambda Functions                                │
│  ┌──────────────────────┐ ┌──────────────────┐ ┌──────────────────────┐   │
│  │  lambda_supervisor   │ │ lambda_scraper   │ │ lambda_email_writer  │   │
│  │  (Workflow Routing)  │ │ (Apify + Parse)  │ │ (Draft Generation)   │   │
│  └──────────────────────┘ └──────────────────┘ └──────────────────────┘   │
│            │                       │                      │                  │
│            └───────────────────────┼──────────────────────┘                 │
│                                    ▼                                         │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │              Existing Python Functions (Packaged)                      │  │
│  │  • supervisor_node()  • scrape_company_node()  • write_emails_node()  │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        External Services & Storage                           │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐   │
│  │   Apify API  │  │  Gmail API   │  │ JSON Storage │  │  CloudWatch  │   │
│  │  (Scraping)  │  │ (Email Sync) │  │ (Local Data) │  │  (Logging)   │   │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Component Interaction Flow

```
User Input (Streamlit)
    │
    ├─→ Chat: "Add lead John Doe from Acme Corp"
    │       │
    │       ▼
    │   Bedrock Agent (Reasoning LLM)
    │       │
    │       ├─→ Extract: {name, email, company, website}
    │       ├─→ Validate: Check completeness
    │       └─→ Route: Invoke Action Group
    │               │
    │               ▼
    │           Lambda (Lead Management)
    │               │
    │               ├─→ supervisor_node()
    │               ├─→ scrape_company_node()
    │               └─→ write_emails_node()
    │                       │
    │                       ▼
    │                   Bedrock LLM (Email Generation)
    │                       │
    │                       ▼
    │                   Return Draft to Streamlit
    │
    └─→ CSV Upload: "Process 50 leads"
            │
            ▼
        Bedrock Agent (Reasoning LLM)
            │
            ├─→ Analyze: Lead quality, data completeness
            ├─→ Prioritize: Sequence operations
            └─→ Execute: Batch processing via Action Groups
                    │
                    ▼
                Lambda Functions (Parallel Execution)
                    │
                    └─→ Progress updates to Streamlit
```

## Text Description

### System Overview

The AWS AI Agent is an enhanced version of the Personalised LangGraph email outreach system that integrates Amazon Bedrock AgentCore primitives and reasoning LLMs. The system maintains the existing Streamlit frontend while adding AWS-native AI capabilities for autonomous decision-making, intelligent workflow orchestration, and enhanced knowledge management.

### Core Components

#### 1. Streamlit Frontend (Preserved)
The existing Streamlit application serves as the user interface, providing:
- **Chat Interface**: Conversational lead intake with natural language processing
- **CSV Upload**: Bulk lead processing with progress tracking
- **Email Management**: Draft editing, sending, and Gmail synchronization
- **Follow-up Dashboard**: Automated sequence monitoring and dead lead management
- **Knowledge Base Q&A**: Product information retrieval and response generation

#### 2. Amazon Bedrock Agent (New)
The central orchestration layer that coordinates all AI-powered operations:

**Reasoning LLM (Claude 3.5 Sonnet)**
- Analyzes user requests and determines optimal workflow paths
- Makes autonomous decisions about lead processing strategies
- Prioritizes operations based on lead quality and data completeness
- Handles error recovery and fallback strategies
- Optimizes follow-up timing based on engagement patterns

**Action Groups**
Three primary action groups handle specific business operations:

1. **Lead Management Action Group**
   - Validates and enriches lead data
   - Manages lead lifecycle and status updates
   - Coordinates with supervisor node for workflow routing

2. **Email Generation Action Group**
   - Generates personalized email content using company research
   - Applies tone and style guidelines
   - Validates output format and quality

3. **Company Research Action Group**
   - Orchestrates web scraping via Apify
   - Extracts and structures company information
   - Handles scraping failures with fallback strategies

**Knowledge Base**
- Migrates existing FAISS-based product knowledge to Bedrock Knowledge Bases
- Uses Titan Embeddings for semantic search
- Provides context for customer support queries
- Maintains FAISS as fallback during transition

#### 3. AWS Lambda Functions (New)
Serverless functions that execute business logic for each action group:

**lambda_supervisor**
- Implements supervisor_node() logic
- Routes workflow based on reasoning LLM decisions
- Manages state transitions in the pipeline

**lambda_scraper**
- Wraps scrape_company_node() functionality
- Calls Apify API for web scraping
- Handles data extraction and cleaning

**lambda_email_writer**
- Executes write_emails_node() logic
- Calls Bedrock LLM for content generation
- Validates and formats email drafts

**lambda_followup**
- Manages follow-up sequence scheduling
- Detects replies and terminates sequences
- Generates follow-up content using reasoning LLM

#### 4. Existing Python Functions (Packaged)
The current LangGraph workflow functions are packaged as Lambda layers:
- `supervisor_node()`: Workflow coordination and routing
- `scrape_company_node()`: Company research execution
- `write_emails_node()`: Email draft generation
- `ui_dispatch_node()`: Result preparation for UI

#### 5. External Services & Storage
**Apify API**: Web scraping for company research
**Gmail API**: Email synchronization and sending
**JSON Storage**: Local file-based data persistence (sent_emails.json, followups.json)
**CloudWatch**: Logging, monitoring, and alerting

### Data Flow

#### Lead Intake Flow (Chat Interface)
1. User provides lead information via Streamlit chat
2. Streamlit sends request to Bedrock Agent via boto3
3. Reasoning LLM extracts structured data (name, email, company, website)
4. If incomplete, LLM asks clarifying questions
5. When complete, LLM invokes Lead Management Action Group
6. Lambda function calls supervisor_node() to route workflow
7. Company research and email generation execute in sequence
8. Draft returned to Streamlit for user review

#### Bulk Processing Flow (CSV Upload)
1. User uploads CSV via Streamlit file uploader
2. Streamlit validates format and sends to Bedrock Agent
3. Reasoning LLM analyzes leads and prioritizes processing
4. Action Groups invoked in parallel for batch processing
5. Lambda functions execute with progress tracking
6. Results aggregated and displayed in Streamlit

#### Knowledge Base Query Flow
1. User asks product question via Streamlit
2. Query sent to Bedrock Knowledge Base
3. Titan Embeddings generate query vector
4. Vector search retrieves top-k relevant documents
5. Reasoning LLM generates response using context
6. Answer displayed in Streamlit interface

### Integration Points

#### Bedrock Agent ↔ Streamlit
- Communication via boto3 SDK
- Streamlit invokes agent with user requests
- Agent returns structured responses
- Session state maintained in Streamlit

#### Bedrock Agent ↔ Lambda Functions
- Action groups trigger Lambda invocations
- Input/output schemas defined in OpenAPI format
- Lambda functions return results to agent
- CloudWatch logs all executions

#### Lambda ↔ Existing Python Functions
- Lambda layers package existing code
- Functions called directly without modification
- State management preserved (PipelineState)
- Error handling maintained

#### Lambda ↔ External Services
- Apify API for web scraping
- Gmail API for email operations
- JSON files for data persistence
- CloudWatch for monitoring

### Autonomous Capabilities

The system demonstrates autonomous operation through:

1. **Intelligent Routing**: Reasoning LLM decides workflow paths without hardcoded rules
2. **Adaptive Processing**: Adjusts strategies based on lead quality and data availability
3. **Error Recovery**: Automatically handles failures with fallback mechanisms
4. **Follow-up Optimization**: Analyzes engagement to determine optimal timing
5. **Batch Prioritization**: Sequences operations for efficient bulk processing

### Security & Compliance

- **IAM Roles**: Least-privilege access for Lambda functions
- **Secrets Manager**: Secure storage for API keys and credentials
- **Encryption**: TLS 1.2+ for data in transit
- **CloudWatch**: Comprehensive logging and monitoring
- **Data Privacy**: Compliant with GDPR/CCPA requirements

### Deployment Architecture

The system supports hybrid deployment:
- **Streamlit**: Runs locally or on cloud infrastructure (EC2, ECS, Streamlit Cloud)
- **Bedrock Agent**: Deployed in AWS region (us-east-1 recommended)
- **Lambda Functions**: Serverless execution in same region
- **Knowledge Base**: Managed by AWS Bedrock service

Infrastructure defined as code using AWS CDK (Python) for repeatable deployments.

## Key Design Decisions

### 1. Preserve Existing Architecture
**Decision**: Keep Streamlit frontend and Python backend functions intact
**Rationale**: Minimize disruption, leverage working code, reduce development time

### 2. Use Bedrock Agent for Orchestration
**Decision**: Implement Bedrock AgentCore with action groups
**Rationale**: Meets AWS qualification, provides native orchestration, enables reasoning LLM integration

### 3. Lambda for Action Group Execution
**Decision**: Package existing functions as Lambda layers
**Rationale**: Serverless scalability, pay-per-use pricing, easy integration with Bedrock Agent

### 4. Reasoning LLM for Supervisor Logic
**Decision**: Replace hardcoded routing with Claude 3.5 Sonnet
**Rationale**: Enables autonomous decision-making, adapts to context, improves flexibility

### 5. Migrate to Bedrock Knowledge Bases
**Decision**: Move from FAISS to Bedrock Knowledge Bases with FAISS fallback
**Rationale**: AWS-native solution, managed service, better integration, maintains backward compatibility

### 6. Maintain JSON Storage
**Decision**: Continue using local JSON files for data persistence
**Rationale**: Simple, working solution, no database migration required, reduces complexity

### 7. boto3 SDK Integration
**Decision**: Streamlit communicates with Bedrock Agent via boto3
**Rationale**: Standard AWS SDK, well-documented, supports all Bedrock features

## Success Metrics

- **Autonomous Operation**: 90%+ of leads processed without human intervention
- **Decision Quality**: Reasoning LLM routing accuracy > 95%
- **Performance**: Email generation latency < 5 seconds
- **Reliability**: 99.9% uptime for Bedrock Agent and Lambda functions
- **Cost Efficiency**: < $0.10 per lead processed (AWS costs)

## Next Steps

1. Review and approve design document
2. Create implementation tasks in tasks.md
3. Set up AWS infrastructure (CDK/Terraform)
4. Implement Bedrock Agent with action groups
5. Package Lambda functions with existing code
6. Integrate boto3 SDK in Streamlit
7. Migrate knowledge base to Bedrock
8. Test end-to-end workflows
9. Deploy to production environment
10. Document Kiro usage for competition submission
