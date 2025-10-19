# Documentation Index

Welcome to the **Personalised LangGraph** documentation hub. This directory contains comprehensive documentation for developers working on this multi-agent email outreach system.

## 📋 Quick Start

1. **New to the project?** Start with [Project Architecture](system/project_architecture.md)
2. **Setting up development?** Follow [Development Workflow](sop/development_workflow.md)
3. **Having issues?** Check [Troubleshooting Guide](sop/troubleshooting.md)
4. **Integrating APIs?** See [API Integration Guide](sop/api_integration.md)

## 📁 Documentation Structure

### 🏗️ System Documentation (`system/`)
Core architectural and technical documentation about the system design.

| Document | Description | When to Read |
|----------|-------------|--------------|
| [Project Architecture](system/project_architecture.md) | Complete system overview, tech stack, component architecture, data models | First time working on project, understanding system design |

### 📋 Standard Operating Procedures (`sop/`)
Step-by-step guides for common development tasks and best practices.

| Document | Description | When to Use |
|----------|-------------|-------------|
| [Development Workflow](sop/development_workflow.md) | Environment setup, coding standards, testing, deployment | Daily development work, onboarding new developers |
| [API Integration Guide](sop/api_integration.md) | AWS Bedrock, Gmail, Apify integration patterns | Adding new APIs, debugging API issues |
| [Troubleshooting Guide](sop/troubleshooting.md) | Common issues, debugging techniques, error resolution | When encountering errors, performance issues |

### 📝 Tasks Documentation (`tasks/`)
Feature implementation plans and project requirements documents.

*Note: Task documentation will be created as new features are planned and implemented.*

## 🎯 Project Overview

**Personalised LangGraph** is an end-to-end multi-agent outreach assistant that automates cold email workflows using:

- **Streamlit** for the web interface
- **Amazon Bedrock** for AI capabilities (Claude 3.5 Sonnet, Nova)
- **Bedrock AgentCore** for multi-agent orchestration
- **LangGraph** for workflow state management
- **AWS Lambda** for serverless action group execution
- **Gmail** for email management
- **Apify** for company research
- **Bedrock Knowledge Bases** for product Q&A (migrating from FAISS)

### Key Features
- 💬 Conversational lead intake through Streamlit chat interface
- 📊 Bulk CSV lead processing with progress tracking
- 🔍 Automated company research via Apify
- ✉️ AI-powered personalized email generation using Bedrock
- 📧 Gmail integration with thread management
- 🔄 Automated follow-up sequences with reply detection
- 📚 Bedrock Knowledge Bases for product Q&A
- 🤖 Autonomous decision-making with reasoning LLMs
- 🎯 AWS Bedrock AgentCore with action groups

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- AWS account with Bedrock access
- AWS CLI configured
- uv package manager
- Gmail App Password
- Apify API key

### Quick Setup
```bash
# Clone and setup
git clone <repository-url>
cd Personalised_LangGraph

# Install uv package manager
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
uv sync

# Configure environment
cp .env.example .env
# Edit .env with your AWS credentials and API keys

# Deploy AWS infrastructure (optional, for Bedrock Agent)
cd infrastructure/cdk
cdk deploy --all

# Run Streamlit application
uv run streamlit run main.py
```

For detailed setup instructions, see [Development Workflow](sop/development_workflow.md).

## 🏗️ Architecture at a Glance

```
┌─────────────────────────────────────────────────────────────┐
│                  Streamlit Frontend                          │
│  • Chat Interface  • CSV Upload  • Email Drafts             │
└─────────────────────────────────────────────────────────────┘
                              │
                              │ boto3 SDK
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                  Amazon Bedrock Agent                        │
│  • Reasoning LLM (Claude 3.5 Sonnet)                        │
│  • Action Groups (Lead Mgmt, Email Gen, Research)           │
│  • Knowledge Base (Product Q&A)                             │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                  AWS Lambda Functions                        │
│  • supervisor_node  • scrape_company  • write_emails        │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              External Services & Storage                     │
│  • Apify  • Gmail  • JSON Files  • CloudWatch               │
└─────────────────────────────────────────────────────────────┘
```

## 🔧 Common Development Tasks

### Adding a New Feature
1. Create task documentation in `tasks/`
2. Design API endpoints in backend
3. Implement frontend components
4. Follow [Development Workflow](sop/development_workflow.md) patterns
5. Add database migrations if needed
6. Update relevant system documentation
7. Add tests and error handling

### Debugging Issues
1. Check [Troubleshooting Guide](sop/troubleshooting.md) for common issues
2. Enable debug logging
3. Test individual components
4. Check API connectivity

### API Integration
1. Follow patterns in [API Integration Guide](sop/api_integration.md)
2. Add proper error handling and fallbacks
3. Include rate limiting and retry logic
4. Update environment variable documentation

## 📊 System Health Monitoring

### Key Metrics to Monitor
- **API Performance**: Response times, error rates, throughput
- **Database**: Connection pool, query performance, storage usage
- **WebSocket Connections**: Active connections, message throughput
- **OpenAI API**: Response times, rate limits, token usage
- **Gmail Integration**: Connection status, sync frequency
- **Apify Scraping**: Success rate, fallback usage
- **FAISS Index**: Query performance, index size
- **Follow-up System**: Active sequences, dead leads

### Health Check Commands
```bash
# Test backend API
curl http://localhost:8000/health

# Test database connection
curl http://localhost:8000/api/health/db

# Test all external APIs
curl http://localhost:8000/api/health/external

# Check frontend build
cd frontend && npm run build

# Monitor containers
docker-compose ps
docker-compose logs -f backend
```

## 🔄 Maintenance Tasks

### Regular Maintenance
- **Weekly**: Review error logs, check API usage
- **Monthly**: Update dependencies, backup data files
- **Quarterly**: Review and update documentation

### Data Management
- **Backup**: `data/*.json` files contain important state
- **Cleanup**: Remove old cache files periodically
- **Migration**: Follow data model changes carefully

## 📚 Learning Resources

### Understanding the Codebase
1. Start with `main.py` - Streamlit application entry point
2. Review `company.py` - Apify web scraping integration
3. Examine `mail_sync.py` - Gmail IMAP/SMTP integration
4. Study `bedrock_client.py` - AWS Bedrock client wrapper (NEW)
5. Understand `infrastructure/cdk/` - AWS infrastructure as code (NEW)
6. Review `infrastructure/cdk/lambda_functions/` - Lambda function handlers (NEW)

### Key Concepts
- **Streamlit Session State**: Persistent data across reruns
- **AWS Bedrock AgentCore**: Multi-agent orchestration with action groups
- **Reasoning LLMs**: Claude 3.5 Sonnet for autonomous decision-making
- **Lambda Functions**: Serverless execution of business logic
- **LangGraph State Management**: PipelineState for workflow coordination
- **Bedrock Knowledge Bases**: Managed vector search with Titan Embeddings
- **boto3 SDK**: AWS service integration
- **Email Threading**: Gmail conversation management

## 🤝 Contributing

### Before Making Changes
1. Read relevant documentation sections
2. Understand the component you're modifying
3. Follow established patterns and conventions
4. Test changes thoroughly

### Documentation Updates
- Update this README when adding new documentation
- Keep SOPs current with code changes
- Document new APIs and integrations
- Include troubleshooting for new features

## 📞 Support

### Getting Help
1. **Check Documentation**: Start with relevant sections above
2. **Review Logs**: Enable debug logging for detailed information
3. **Test Components**: Use individual component tests
4. **Environment Check**: Verify all API keys and configurations

### Reporting Issues
Include the following information:
- Error messages and stack traces
- Environment information (Python version, OS)
- Steps to reproduce the issue
- Expected vs actual behavior

---

## 📋 Documentation Checklist

When working on the project, ensure you:

- [ ] Read the [Project Architecture](system/project_architecture.md) to understand the system
- [ ] Follow [Development Workflow](sop/development_workflow.md) for coding standards
- [ ] Use [API Integration Guide](sop/api_integration.md) for external service patterns
- [ ] Consult [Troubleshooting Guide](sop/troubleshooting.md) when issues arise
- [ ] Update documentation when making significant changes
- [ ] Test all components after modifications

---

*Last updated: $(date)*
*For questions about this documentation, please review the troubleshooting guide or check the project's issue tracker.*