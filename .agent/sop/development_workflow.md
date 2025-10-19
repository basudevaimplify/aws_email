# Development Workflow

## Overview

This document outlines the development workflow for the Personalised LangGraph email outreach system with AWS Bedrock integration. The system uses Streamlit for the frontend, Python for backend logic, LangGraph for workflow orchestration, and Amazon Bedrock for AI capabilities.

## Environment Setup

### Prerequisites

- Python 3.10 or higher
- [uv](https://github.com/astral-sh/uv) package manager
- AWS account with Bedrock access
- AWS CLI configured with credentials
- Git for version control

### Initial Setup

```bash
# Clone the repository
git clone <repository-url>
cd Personalised_LangGraph

# Install uv package manager (if not already installed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Create virtual environment and install dependencies
uv sync

# Copy environment template
cp .env.example .env

# Edit .env with your credentials
# Required variables:
# - AWS_ACCESS_KEY_ID
# - AWS_SECRET_ACCESS_KEY
# - AWS_REGION
# - BEDROCK_AGENT_ID
# - BEDROCK_AGENT_ALIAS_ID
# - SMTP_USER (Gmail)
# - SMTP_PASS (Gmail App Password)
# - APIFY_API_KEY
```

### Environment Variables

Create a `.env` file with the following variables:

```bash
# AWS Configuration
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_REGION=us-east-1
BEDROCK_AGENT_ID=your_agent_id
BEDROCK_AGENT_ALIAS_ID=your_alias_id

# Bedrock Models
BEDROCK_MODEL_ID=anthropic.claude-3-5-sonnet-20241022-v2:0
BEDROCK_EMBED_MODEL_ID=amazon.titan-embed-text-v1

# Email Configuration
SMTP_USER=your_gmail@gmail.com
SMTP_PASS=your_gmail_app_password

# External APIs
APIFY_API_KEY=your_apify_key

# Optional: Legacy OpenAI (for fallback)
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
```

## Running the Application

### Local Development

```bash
# Activate virtual environment (uv handles this automatically)
uv run streamlit run main.py

# Or specify port
uv run streamlit run main.py --server.port 8501

# For remote access
uv run streamlit run main.py --server.address 0.0.0.0 --server.port 8501
```

### Development Mode

```bash
# Run with auto-reload on file changes
uv run streamlit run main.py --server.runOnSave true

# Run with debug logging
export LOG_LEVEL=DEBUG
uv run streamlit run main.py
```

## Project Structure

```
Personalised_LangGraph/
├── main.py                      # Streamlit app entry point
├── company.py                   # Company scraper module
├── mail_sync.py                 # Gmail integration
├── bedrock_client.py            # AWS Bedrock client wrapper (NEW)
├── requirements.txt             # Python dependencies
├── pyproject.toml              # Project configuration
├── .env                        # Environment variables (not in git)
├── data/                       # Runtime data storage
│   ├── sent_emails.json        # Sent email log
│   ├── followups.json          # Follow-up sequences
│   ├── gmail_inbox.json        # Gmail cache
│   └── apple_faiss.*           # FAISS index (legacy)
├── infrastructure/             # AWS infrastructure code (NEW)
│   ├── cdk/                   # AWS CDK project
│   │   ├── app.py             # CDK app entry point
│   │   ├── stacks/            # CDK stacks
│   │   │   ├── bedrock_agent_stack.py
│   │   │   ├── lambda_stack.py
│   │   │   └── knowledge_base_stack.py
│   │   └── lambda_functions/  # Lambda function code
│   │       ├── supervisor/
│   │       ├── scraper/
│   │       ├── email_writer/
│   │       └── followup/
│   └── terraform/             # Alternative: Terraform configs
├── .agent/                    # Documentation
│   ├── system/               # Architecture docs
│   ├── sop/                  # Standard operating procedures
│   └── README.md             # Documentation index
└── .kiro/                    # Kiro specs
    └── specs/
        └── aws-ai-agent/     # AWS integration spec
            ├── requirements.md
            ├── design.md
            └── tasks.md
```

## Development Workflow

### 1. Feature Development

```bash
# Create feature branch
git checkout -b feature/your-feature-name

# Make changes to code
# Test locally with Streamlit

# Run tests (if available)
pytest tests/

# Commit changes
git add .
git commit -m "feat: add your feature description"

# Push to remote
git push origin feature/your-feature-name
```

### 2. AWS Infrastructure Changes

```bash
# Navigate to infrastructure directory
cd infrastructure/cdk

# Install CDK dependencies
npm install

# Make changes to CDK stacks

# Synthesize CloudFormation template
cdk synth

# Deploy to dev environment
cdk deploy --profile dev

# Deploy to production
cdk deploy --profile prod
```

### 3. Lambda Function Development

```bash
# Navigate to Lambda function directory
cd infrastructure/cdk/lambda_functions/supervisor

# Make changes to handler.py

# Test locally (optional)
python handler.py

# Package and deploy via CDK
cd ../..
cdk deploy LambdaStack
```

### 4. Testing Workflow

```bash
# Test Streamlit UI locally
uv run streamlit run main.py

# Test Bedrock Agent integration
python -m pytest tests/test_bedrock_client.py

# Test Lambda functions locally (using SAM)
sam local invoke SupervisorFunction --event events/test_event.json

# Test end-to-end workflow
python scripts/test_e2e.py
```

## Coding Standards

### Python Style Guide

- Follow PEP 8 style guide
- Use type hints for function signatures
- Maximum line length: 100 characters
- Use docstrings for all functions and classes

```python
from typing import Dict, List, Any

def process_lead(lead_data: Dict[str, Any]) -> Dict[str, str]:
    """
    Process a single lead through the workflow.
    
    Args:
        lead_data: Dictionary containing lead information
        
    Returns:
        Dictionary with processing results
        
    Raises:
        ValueError: If lead_data is missing required fields
    """
    # Implementation
    pass
```

### Streamlit Best Practices

```python
import streamlit as st

# Use session state for persistence
if 'lead_data' not in st.session_state:
    st.session_state.lead_data = {}

# Use caching for expensive operations
@st.cache_data
def load_knowledge_base():
    # Load and return knowledge base
    pass

# Use columns for layout
col1, col2 = st.columns(2)
with col1:
    st.write("Column 1 content")
with col2:
    st.write("Column 2 content")
```

### AWS Bedrock Integration Patterns

```python
import boto3
from botocore.config import Config

# Configure boto3 client with retry logic
config = Config(
    retries={
        'max_attempts': 3,
        'mode': 'adaptive'
    }
)

bedrock_agent = boto3.client(
    'bedrock-agent-runtime',
    region_name='us-east-1',
    config=config
)

# Invoke Bedrock Agent
response = bedrock_agent.invoke_agent(
    agentId='your-agent-id',
    agentAliasId='your-alias-id',
    sessionId='unique-session-id',
    inputText='Process this lead: John Doe, john@example.com'
)
```

## Git Workflow

### Branch Naming Convention

- `feature/` - New features
- `fix/` - Bug fixes
- `docs/` - Documentation updates
- `refactor/` - Code refactoring
- `test/` - Test additions or updates

### Commit Message Format

```
<type>: <subject>

<body>

<footer>
```

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting)
- `refactor`: Code refactoring
- `test`: Test updates
- `chore`: Build/tooling changes

Example:
```
feat: integrate Bedrock Agent for lead processing

- Add boto3 client wrapper for Bedrock Agent
- Update chat interface to use Bedrock reasoning LLM
- Implement action group invocation for lead management

Closes #123
```

## Debugging

### Streamlit Debugging

```python
# Enable debug mode
import logging
logging.basicConfig(level=logging.DEBUG)

# Use st.write for quick debugging
st.write("Debug:", variable_name)

# Use st.exception for error details
try:
    # Code that might fail
    pass
except Exception as e:
    st.exception(e)
```

### AWS Bedrock Debugging

```bash
# Check CloudWatch logs
aws logs tail /aws/lambda/supervisor-function --follow

# Check Bedrock Agent traces
aws bedrock-agent get-agent-trace \
    --agent-id your-agent-id \
    --trace-id your-trace-id

# Test Lambda function locally
sam local invoke SupervisorFunction \
    --event events/test_event.json \
    --debug
```

### Common Issues

**Issue: Bedrock Agent not responding**
```bash
# Check agent status
aws bedrock-agent get-agent --agent-id your-agent-id

# Check Lambda function logs
aws logs tail /aws/lambda/your-function-name --follow
```

**Issue: Streamlit session state not persisting**
```python
# Always initialize session state at the top
if 'key' not in st.session_state:
    st.session_state.key = default_value
```

**Issue: Lambda function timeout**
```python
# Increase timeout in CDK
lambda_function = _lambda.Function(
    self, "Function",
    timeout=Duration.seconds(300)  # 5 minutes
)
```

## Deployment

### Streamlit Deployment

**Option 1: Streamlit Cloud**
```bash
# Push to GitHub
git push origin main

# Deploy via Streamlit Cloud dashboard
# https://share.streamlit.io/
```

**Option 2: AWS EC2**
```bash
# SSH into EC2 instance
ssh -i key.pem ec2-user@your-instance-ip

# Clone repository
git clone <repository-url>
cd Personalised_LangGraph

# Install dependencies
uv sync

# Run with nohup
nohup uv run streamlit run main.py --server.port 8501 &
```

**Option 3: Docker**
```dockerfile
FROM python:3.10-slim

WORKDIR /app
COPY . .

RUN pip install uv
RUN uv sync

EXPOSE 8501

CMD ["uv", "run", "streamlit", "run", "main.py", "--server.port", "8501", "--server.address", "0.0.0.0"]
```

### AWS Infrastructure Deployment

```bash
# Deploy all stacks
cd infrastructure/cdk
cdk deploy --all

# Deploy specific stack
cdk deploy BedrockAgentStack

# Deploy with approval
cdk deploy --require-approval never
```

## Monitoring

### Application Monitoring

```python
# Add CloudWatch metrics
import boto3
cloudwatch = boto3.client('cloudwatch')

cloudwatch.put_metric_data(
    Namespace='EmailOutreach',
    MetricData=[
        {
            'MetricName': 'LeadsProcessed',
            'Value': 1,
            'Unit': 'Count'
        }
    ]
)
```

### AWS Monitoring

```bash
# View CloudWatch dashboard
aws cloudwatch get-dashboard --dashboard-name EmailOutreachDashboard

# Check Lambda metrics
aws cloudwatch get-metric-statistics \
    --namespace AWS/Lambda \
    --metric-name Invocations \
    --dimensions Name=FunctionName,Value=supervisor-function \
    --start-time 2024-01-01T00:00:00Z \
    --end-time 2024-01-02T00:00:00Z \
    --period 3600 \
    --statistics Sum
```

## Best Practices

### Security
- Never commit `.env` files or credentials
- Use AWS Secrets Manager for sensitive data
- Implement least-privilege IAM roles
- Enable MFA for AWS accounts

### Performance
- Use Streamlit caching for expensive operations
- Implement pagination for large datasets
- Use async operations where possible
- Monitor Lambda cold starts

### Cost Optimization
- Set up billing alarms
- Use provisioned concurrency sparingly
- Monitor Bedrock API usage
- Clean up unused resources

### Code Quality
- Write unit tests for business logic
- Use type hints and docstrings
- Run linters (pylint, black, mypy)
- Review code before merging

## Resources

- [Streamlit Documentation](https://docs.streamlit.io/)
- [AWS Bedrock Documentation](https://docs.aws.amazon.com/bedrock/)
- [AWS CDK Documentation](https://docs.aws.amazon.com/cdk/)
- [LangGraph Documentation](https://langchain-ai.github.io/langgraph/)
- [boto3 Documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/index.html)
