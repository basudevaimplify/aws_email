# Troubleshooting Guide

## Overview

This guide covers common issues and solutions for the Personalised LangGraph email outreach system with AWS Bedrock integration.

## Quick Diagnostics

### Health Check Commands

```bash
# Check Streamlit is running
curl http://localhost:8501

# Check AWS credentials
aws sts get-caller-identity

# Check Bedrock Agent status
aws bedrock-agent get-agent --agent-id $BEDROCK_AGENT_ID

# Check Lambda function
aws lambda get-function --function-name supervisor-function

# Check CloudWatch logs
aws logs tail /aws/lambda/supervisor-function --follow
```

## Common Issues

### 1. Streamlit Application Issues

#### Issue: Streamlit won't start

**Symptoms:**
```
ModuleNotFoundError: No module named 'streamlit'
```

**Solution:**
```bash
# Reinstall dependencies
uv sync

# Or manually install
pip install streamlit

# Verify installation
streamlit --version
```

#### Issue: Session state not persisting

**Symptoms:**
- Data disappears on page refresh
- Variables reset unexpectedly

**Solution:**
```python
# Always initialize session state at module level
import streamlit as st

# Initialize at the top of main.py
if 'lead_data' not in st.session_state:
    st.session_state.lead_data = {}

if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []
```

#### Issue: Streamlit caching errors

**Symptoms:**
```
CachedStFunctionWarning: Your function uses st.session_state
```

**Solution:**
```python
# Don't use session_state inside cached functions
@st.cache_data
def load_data():
    # Don't access st.session_state here
    return data

# Use session_state outside cached functions
data = load_data()
st.session_state.data = data
```

### 2. AWS Bedrock Issues

#### Issue: Bedrock Agent not responding

**Symptoms:**
```
botocore.exceptions.ClientError: An error occurred (ResourceNotFoundException)
```

**Solution:**
```bash
# 1. Verify agent exists
aws bedrock-agent get-agent --agent-id $BEDROCK_AGENT_ID

# 2. Check agent status (should be PREPARED)
aws bedrock-agent get-agent --agent-id $BEDROCK_AGENT_ID \
    --query 'agent.agentStatus'

# 3. Prepare agent if not ready
aws bedrock-agent prepare-agent --agent-id $BEDROCK_AGENT_ID

# 4. Verify IAM permissions
aws iam get-role --role-name BedrockAgentRole
```

#### Issue: Bedrock API throttling

**Symptoms:**
```
botocore.exceptions.ClientError: An error occurred (ThrottlingException)
```

**Solution:**
```python
# Implement exponential backoff
from botocore.config import Config

config = Config(
    retries={
        'max_attempts': 5,
        'mode': 'adaptive'
    }
)

client = boto3.client('bedrock-agent-runtime', config=config)

# Or request quota increase
# https://console.aws.amazon.com/servicequotas/
```

#### Issue: Bedrock model access denied

**Symptoms:**
```
botocore.exceptions.ClientError: An error occurred (AccessDeniedException)
```

**Solution:**
```bash
# 1. Request model access in AWS Console
# Go to: Bedrock > Model access > Request access

# 2. Wait for approval (usually instant for Claude)

# 3. Verify access
aws bedrock list-foundation-models --region us-east-1

# 4. Check IAM permissions
aws iam get-role-policy --role-name BedrockAgentRole \
    --policy-name BedrockAccessPolicy
```

### 3. Lambda Function Issues

#### Issue: Lambda function timeout

**Symptoms:**
```
Task timed out after 3.00 seconds
```

**Solution:**
```python
# Increase timeout in CDK
from aws_cdk import Duration

lambda_function = _lambda.Function(
    self, "Function",
    timeout=Duration.seconds(300),  # 5 minutes
    memory_size=1024  # Increase memory for faster execution
)
```

#### Issue: Lambda cold start delays

**Symptoms:**
- First invocation takes 5-10 seconds
- Subsequent calls are fast

**Solution:**
```python
# Use provisioned concurrency (costs more)
lambda_function.add_alias(
    "prod",
    provisioned_concurrent_executions=2
)

# Or optimize package size
# - Use Lambda layers for dependencies
# - Remove unused imports
# - Use slim Docker images
```

#### Issue: Lambda can't access Secrets Manager

**Symptoms:**
```
botocore.exceptions.ClientError: An error occurred (AccessDeniedException)
```

**Solution:**
```python
# Add IAM permissions in CDK
from aws_cdk import aws_iam as iam

lambda_function.add_to_role_policy(
    iam.PolicyStatement(
        actions=["secretsmanager:GetSecretValue"],
        resources=["arn:aws:secretsmanager:*:*:secret:*"]
    )
)
```

### 4. Gmail Integration Issues

#### Issue: Gmail authentication failed

**Symptoms:**
```
imaplib.IMAP4.error: [AUTHENTICATIONFAILED] Invalid credentials
```

**Solution:**
```bash
# 1. Enable 2-Factor Authentication on Gmail
# 2. Generate App Password:
#    Google Account > Security > 2-Step Verification > App passwords
# 3. Use App Password (not regular password) in .env

SMTP_USER=your_email@gmail.com
SMTP_PASS=your_16_char_app_password  # No spaces
```

#### Issue: Gmail IMAP connection timeout

**Symptoms:**
```
socket.timeout: timed out
```

**Solution:**
```python
# Increase timeout
import imaplib

imap = imaplib.IMAP4_SSL('imap.gmail.com', timeout=60)

# Or check firewall/network
# Ensure ports 993 (IMAP) and 465 (SMTP) are open
```

#### Issue: Gmail rate limiting

**Symptoms:**
- Emails not sending
- "Too many requests" error

**Solution:**
```python
# Implement rate limiting
import time

def send_with_rate_limit(emails, delay=2):
    for email in emails:
        send_email(email)
        time.sleep(delay)  # 2 seconds between emails

# Gmail limits:
# - 500 emails per day (free)
# - 2000 emails per day (Google Workspace)
```

### 5. Apify Integration Issues

#### Issue: Apify API key invalid

**Symptoms:**
```
ApifyApiError: Invalid API token
```

**Solution:**
```bash
# 1. Get API key from Apify Console
# https://console.apify.com/account/integrations

# 2. Update .env
APIFY_API_KEY=apify_api_xxxxxxxxxxxxx

# 3. Verify in code
from apify_client import ApifyClient
client = ApifyClient(os.getenv('APIFY_API_KEY'))
```

#### Issue: Apify scraping timeout

**Symptoms:**
```
ApifyApiError: Run timed out
```

**Solution:**
```python
# Increase timeout
run = client.actor("apify/website-content-crawler").call(
    run_input=run_input,
    timeout_secs=120  # 2 minutes
)

# Or reduce max_pages
run_input = {
    "startUrls": [{"url": url}],
    "maxCrawlPages": 3,  # Reduce from 5
}
```

#### Issue: Apify scraping failed

**Symptoms:**
- Empty results
- Error in Apify logs

**Solution:**
```python
# Implement fallback
def scrape_with_fallback(url):
    try:
        # Try Apify
        return apify_client.scrape_website(url)
    except Exception as e:
        print(f"Apify failed: {e}")
        # Fallback: Extract from domain
        domain = url.split('//')[-1].split('/')[0]
        return {
            'company_name': domain.split('.')[0].title(),
            'company_url': url,
            'fallback': True
        }
```

### 6. Knowledge Base Issues

#### Issue: Bedrock Knowledge Base not found

**Symptoms:**
```
botocore.exceptions.ClientError: An error occurred (ResourceNotFoundException)
```

**Solution:**
```bash
# 1. List knowledge bases
aws bedrock-agent list-knowledge-bases

# 2. Create knowledge base if missing
# Use CDK or AWS Console

# 3. Verify data source ingestion
aws bedrock-agent list-data-sources \
    --knowledge-base-id $KB_ID

# 4. Check ingestion job status
aws bedrock-agent list-ingestion-jobs \
    --knowledge-base-id $KB_ID \
    --data-source-id $DATA_SOURCE_ID
```

#### Issue: Knowledge base returns no results

**Symptoms:**
- Query returns empty results
- No relevant documents found

**Solution:**
```python
# 1. Check if documents are ingested
# AWS Console > Bedrock > Knowledge bases > Data sources

# 2. Adjust retrieval parameters
response = kb_client.retrieve_and_generate(
    knowledgeBaseId=kb_id,
    retrievalQuery={'text': query},
    retrievalConfiguration={
        'vectorSearchConfiguration': {
            'numberOfResults': 10,  # Increase from 5
            'overrideSearchType': 'HYBRID'  # Use hybrid search
        }
    }
)

# 3. Use FAISS fallback
if not response.get('citations'):
    # Fall back to FAISS
    return query_faiss_index(query)
```

### 7. Data Persistence Issues

#### Issue: JSON file corruption

**Symptoms:**
```
json.decoder.JSONDecodeError: Expecting value
```

**Solution:**
```python
# Implement safe JSON writing
import json
import os
from pathlib import Path

def safe_write_json(filepath: Path, data: dict):
    """Write JSON with atomic operation."""
    temp_file = filepath.with_suffix('.tmp')
    
    try:
        # Write to temp file
        with temp_file.open('w') as f:
            json.dump(data, f, indent=2)
        
        # Atomic rename
        temp_file.replace(filepath)
    except Exception as e:
        # Clean up temp file
        if temp_file.exists():
            temp_file.unlink()
        raise e

# Usage
safe_write_json(Path('data/sent_emails.json'), emails)
```

#### Issue: Data directory not found

**Symptoms:**
```
FileNotFoundError: [Errno 2] No such file or directory: 'data/sent_emails.json'
```

**Solution:**
```python
# Create data directory if missing
from pathlib import Path

DATA_DIR = Path('data')
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Initialize files if missing
SENT_EMAILS_PATH = DATA_DIR / 'sent_emails.json'
if not SENT_EMAILS_PATH.exists():
    with SENT_EMAILS_PATH.open('w') as f:
        json.dump([], f)
```

### 8. Environment Variable Issues

#### Issue: Environment variables not loaded

**Symptoms:**
```
KeyError: 'BEDROCK_AGENT_ID'
```

**Solution:**
```python
# Load .env at the top of main.py
from dotenv import load_dotenv
import os

load_dotenv()  # Load .env file

# Use with defaults
agent_id = os.getenv('BEDROCK_AGENT_ID', 'default-agent-id')

# Or raise error if missing
agent_id = os.getenv('BEDROCK_AGENT_ID')
if not agent_id:
    raise ValueError("BEDROCK_AGENT_ID not set in .env")
```

#### Issue: .env file not found

**Symptoms:**
```
Warning: .env file not found
```

**Solution:**
```bash
# Create .env from template
cp .env.example .env

# Edit with your values
nano .env

# Verify
cat .env | grep BEDROCK_AGENT_ID
```

## Debugging Tools

### Enable Debug Logging

```python
import logging

# Set log level
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Enable boto3 debug logging
boto3.set_stream_logger('', logging.DEBUG)
```

### CloudWatch Logs

```bash
# Tail Lambda logs
aws logs tail /aws/lambda/supervisor-function --follow

# Filter logs
aws logs filter-log-events \
    --log-group-name /aws/lambda/supervisor-function \
    --filter-pattern "ERROR"

# Get specific time range
aws logs filter-log-events \
    --log-group-name /aws/lambda/supervisor-function \
    --start-time $(date -d '1 hour ago' +%s)000
```

### AWS X-Ray Tracing

```bash
# Get trace summaries
aws xray get-trace-summaries \
    --start-time $(date -d '1 hour ago' +%s) \
    --end-time $(date +%s)

# Get specific trace
aws xray batch-get-traces --trace-ids <trace-id>
```

## Performance Optimization

### Streamlit Performance

```python
# Use caching for expensive operations
@st.cache_data(ttl=3600)  # Cache for 1 hour
def load_knowledge_base():
    return load_faiss_index()

# Use session state for persistence
if 'data' not in st.session_state:
    st.session_state.data = load_data()

# Lazy load components
with st.spinner('Loading...'):
    data = load_expensive_data()
```

### Lambda Performance

```python
# Initialize clients outside handler
import boto3

bedrock_client = boto3.client('bedrock-runtime')

def lambda_handler(event, context):
    # Reuse client across invocations
    response = bedrock_client.invoke_model(...)
    return response
```

### Bedrock API Performance

```python
# Use streaming for long responses
response = bedrock_client.invoke_model_with_response_stream(
    modelId=model_id,
    body=json.dumps(body)
)

for event in response['body']:
    chunk = json.loads(event['chunk']['bytes'])
    print(chunk['completion'])
```

## Cost Optimization

### Monitor AWS Costs

```bash
# Check current month costs
aws ce get-cost-and-usage \
    --time-period Start=$(date +%Y-%m-01),End=$(date +%Y-%m-%d) \
    --granularity MONTHLY \
    --metrics BlendedCost \
    --group-by Type=SERVICE

# Set up billing alarm
aws cloudwatch put-metric-alarm \
    --alarm-name high-bedrock-costs \
    --alarm-description "Alert when Bedrock costs exceed $100" \
    --metric-name EstimatedCharges \
    --namespace AWS/Billing \
    --statistic Maximum \
    --period 86400 \
    --evaluation-periods 1 \
    --threshold 100 \
    --comparison-operator GreaterThanThreshold
```

### Reduce Costs

```python
# Use cheaper models when appropriate
# Claude 3 Haiku for simple tasks
# Claude 3.5 Sonnet for complex reasoning

# Cache LLM responses
@lru_cache(maxsize=100)
def generate_email(lead_info):
    return bedrock_client.generate_text(...)

# Batch operations
def process_leads_batch(leads):
    # Process multiple leads in one Lambda invocation
    results = []
    for lead in leads:
        results.append(process_lead(lead))
    return results
```

## Getting Help

### Check Documentation
- [Streamlit Docs](https://docs.streamlit.io/)
- [AWS Bedrock Docs](https://docs.aws.amazon.com/bedrock/)
- [boto3 Docs](https://boto3.amazonaws.com/v1/documentation/api/latest/index.html)

### Check Logs
1. Streamlit terminal output
2. CloudWatch Lambda logs
3. Bedrock Agent traces
4. Application logs in `data/` directory

### Contact Support
- AWS Support (for Bedrock issues)
- Apify Support (for scraping issues)
- GitHub Issues (for project-specific issues)

## Emergency Procedures

### Rollback Deployment

```bash
# Rollback CDK stack
cdk deploy --rollback

# Rollback to previous Lambda version
aws lambda update-alias \
    --function-name supervisor-function \
    --name prod \
    --function-version <previous-version>
```

### Disable Bedrock Agent

```bash
# Stop agent from processing requests
aws bedrock-agent update-agent \
    --agent-id $BEDROCK_AGENT_ID \
    --agent-status DISABLED
```

### Switch to Fallback Mode

```python
# Use environment variable to toggle
USE_BEDROCK = os.getenv('USE_BEDROCK', 'true').lower() == 'true'

if USE_BEDROCK:
    # Use Bedrock
    response = bedrock_client.invoke_agent(...)
else:
    # Fall back to OpenAI
    response = openai_client.chat.completions.create(...)
```
