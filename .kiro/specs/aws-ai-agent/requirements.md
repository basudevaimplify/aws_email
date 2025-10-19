# Requirements Document

## Introduction

This document outlines the requirements for enhancing the existing Personalised LangGraph multi-agent email outreach system by integrating Amazon Bedrock AgentCore primitives and reasoning LLMs. The enhanced agent will leverage Amazon Bedrock for AI capabilities while maintaining the existing Streamlit frontend and Python backend. The primary focus is on using Bedrock AgentCore for orchestration and reasoning LLMs for autonomous decision-making, with AWS services for data persistence where needed.

## Requirements

### Requirement 1: Amazon Bedrock LLM Integration

**User Story:** As a system architect, I want to replace OpenAI LLM calls with Amazon Bedrock models, so that the system leverages AWS-native AI services while maintaining existing functionality.

#### Acceptance Criteria

1. WHEN the AI agent needs to generate content THEN the system SHALL use Amazon Bedrock models (Claude 3.5 Sonnet, Claude 3 Haiku, or Amazon Nova)
2. WHEN the system initializes THEN it SHALL establish connection to AWS Bedrock endpoints using boto3 with proper IAM authentication
3. WHEN replacing OpenAI calls THEN the system SHALL maintain backward compatibility with existing email generation and chat interfaces
4. WHEN API calls to AWS Bedrock fail THEN the system SHALL implement retry logic with exponential backoff
5. WHEN processing requests THEN the system SHALL log all LLM interactions for monitoring and debugging purposes

### Requirement 2: Amazon Bedrock AgentCore Integration

**User Story:** As a developer, I want to leverage Amazon Bedrock AgentCore primitives, so that the agent can utilize AWS-native agent orchestration capabilities alongside the existing LangGraph workflow.

#### Acceptance Criteria

1. WHEN building the agent THEN the system SHALL implement at least one Amazon Bedrock AgentCore primitive (Action Groups or Knowledge Bases)
2. WHEN defining action groups THEN the system SHALL create action groups for: lead management operations, email draft generation, company research execution, and follow-up scheduling
3. WHEN the agent receives a task THEN Bedrock AgentCore SHALL orchestrate the workflow by invoking appropriate action groups via Lambda functions
4. WHEN action groups are invoked THEN the system SHALL properly handle input/output schemas defined in OpenAPI/JSON Schema format
5. WHEN integrating with existing code THEN Bedrock Agent action groups SHALL call existing Python functions (supervisor_node, scrape_company_node, write_emails_node)
6. IF using knowledge bases THEN the system SHALL integrate Amazon Bedrock Knowledge Bases to replace the current FAISS implementation for product information retrieval

### Requirement 3: Reasoning LLM for Decision-Making

**User Story:** As an AI system designer, I want the agent to use Amazon Bedrock reasoning LLMs (Claude 3.5 Sonnet or similar) for autonomous decision-making, so that it can intelligently route tasks and make contextual decisions without constant human intervention.

#### Acceptance Criteria

1. WHEN the agent receives a user request THEN it SHALL use Amazon Bedrock Claude 3.5 Sonnet (or equivalent reasoning model) to determine the appropriate workflow path
2. WHEN processing leads THEN the reasoning LLM SHALL decide whether to scrape company information, generate emails, or request more information based on available data
3. IF multiple leads are being processed THEN the reasoning LLM SHALL prioritize and sequence operations based on lead quality, data completeness, and business context
4. WHEN errors occur THEN the reasoning LLM SHALL analyze the error context and determine appropriate fallback strategies (e.g., retry, skip, use cached data)
5. WHEN generating follow-up sequences THEN the reasoning LLM SHALL analyze previous email interactions, lead engagement, and timing to determine optimal follow-up content and schedule
6. WHEN the supervisor node makes routing decisions THEN it SHALL use the reasoning LLM to replace the current hardcoded logic in the LangGraph workflow

### Requirement 4: Autonomous Task Execution Capabilities

**User Story:** As a user, I want the AI agent to execute tasks autonomously with minimal human intervention, so that I can focus on high-level strategy while the agent handles operational details.

#### Acceptance Criteria

1. WHEN a lead is submitted THEN the agent SHALL autonomously research the company, generate personalized emails, and prepare drafts without human intervention
2. WHEN processing CSV uploads THEN the agent SHALL autonomously process all leads in batch mode with progress tracking
3. IF the agent encounters ambiguous information THEN it SHALL make reasonable assumptions and flag items for human review
4. WHEN follow-up sequences are scheduled THEN the agent SHALL autonomously send follow-ups based on configured timing
5. WHEN replies are detected THEN the agent SHALL autonomously terminate follow-up sequences for that lead

### Requirement 5: External API and Tool Integration

**User Story:** As a system integrator, I want the agent to integrate with external APIs, databases, and tools, so that it can access real-time data and perform comprehensive research.

#### Acceptance Criteria

1. WHEN researching companies THEN the agent SHALL integrate with web scraping tools or APIs (e.g., Apify, Serper API)
2. WHEN managing emails THEN the agent SHALL integrate with Gmail API or Amazon SES for email operations
3. WHEN storing data THEN the agent SHALL continue using existing JSON file storage for persistent data
4. WHEN searching knowledge bases THEN the agent SHALL integrate with vector databases (Amazon OpenSearch, FAISS, or Pinecone)
5. IF external API calls fail THEN the agent SHALL implement fallback mechanisms and error handling

### Requirement 6: AWS Service Integration for Bedrock Agent

**User Story:** As a cloud architect, I want the agent to leverage essential AWS services for Bedrock Agent integration, so that action groups can execute properly while maintaining the existing infrastructure.

#### Acceptance Criteria

1. WHEN Bedrock Agent action groups are invoked THEN the system SHALL use AWS Lambda functions to execute business logic
2. WHEN Lambda functions need to execute business logic THEN they SHALL call existing Python functions (supervisor_node, scrape_company_node, write_emails_node, etc.) packaged as Lambda layers or included in deployment
3. WHEN managing AWS credentials THEN the system SHALL use AWS Secrets Manager or environment variables with IAM roles
4. WHEN monitoring Bedrock Agent execution THEN it SHALL integrate with Amazon CloudWatch for logging Lambda invocations and agent traces
5. WHEN the Streamlit application runs THEN it SHALL maintain current deployment (local or cloud) and communicate with Bedrock Agent via boto3 SDK

### Requirement 7: Multi-Agent Workflow Orchestration

**User Story:** As a workflow designer, I want the agent to coordinate multiple specialized sub-agents, so that complex tasks can be broken down and executed efficiently.

#### Acceptance Criteria

1. WHEN processing a lead THEN the system SHALL coordinate between supervisor, company research, email generation, and dispatch agents
2. WHEN the supervisor agent makes decisions THEN it SHALL route tasks to appropriate specialized agents
3. IF company research is needed THEN the company scraper agent SHALL execute web scraping and data extraction
4. WHEN email content is required THEN the email writer agent SHALL generate personalized content using company data
5. WHEN workflows complete THEN the dispatch agent SHALL prepare results for UI consumption and user notification

### Requirement 8: Knowledge Base Integration with Amazon Bedrock

**User Story:** As a customer support manager, I want the agent to use Amazon Bedrock Knowledge Bases for answering product questions, so that it can provide accurate information while leveraging AWS-native vector search capabilities.

#### Acceptance Criteria

1. WHEN the agent receives product questions THEN it SHALL query Amazon Bedrock Knowledge Bases for relevant context
2. WHEN setting up the knowledge base THEN the system SHALL migrate existing Apple product documentation from FAISS to Bedrock Knowledge Bases
3. WHEN generating embeddings THEN the system SHALL use Amazon Bedrock Titan Embeddings or Cohere embeddings
4. WHEN retrieving context THEN the system SHALL return top-k most relevant documents based on semantic similarity with configurable k value
5. IF Bedrock Knowledge Bases are not available THEN the system SHALL maintain FAISS as a fallback option
6. WHEN the knowledge base is updated THEN the system SHALL support document ingestion via API or direct upload to Bedrock Knowledge Bases

### Requirement 9: Email Campaign Management and Follow-up Automation

**User Story:** As a sales manager, I want the agent to manage email campaigns and automated follow-up sequences, so that leads are nurtured consistently without manual intervention.

#### Acceptance Criteria

1. WHEN an initial email is sent THEN the system SHALL create a follow-up sequence with configurable timing
2. WHEN follow-ups are due THEN the system SHALL automatically generate and send personalized follow-up emails
3. IF a lead replies THEN the system SHALL detect the reply and cancel remaining follow-ups
4. WHEN leads become inactive THEN the system SHALL mark them as "dead leads" after the final follow-up
5. WHEN generating follow-up content THEN the reasoning LLM SHALL reference previous email content for continuity

### Requirement 10: Chat Interface for Lead Intake in Streamlit

**User Story:** As a user, I want to interact with the agent through a conversational chat interface in Streamlit, so that I can provide lead information naturally and receive immediate feedback.

#### Acceptance Criteria

1. WHEN a user starts a chat session in Streamlit THEN the agent SHALL greet them and ask for lead information
2. WHEN the user provides information THEN the agent SHALL extract structured data (name, email, company, website) using Bedrock reasoning LLM
3. IF information is incomplete THEN the agent SHALL ask clarifying questions through the Streamlit chat interface
4. WHEN sufficient information is collected THEN the agent SHALL confirm details and offer to generate an email
5. WHEN the user approves THEN the agent SHALL autonomously execute the research and email generation workflow using Bedrock Agent action groups

### Requirement 11: Bulk Lead Processing via CSV Upload in Streamlit

**User Story:** As a sales operations manager, I want to upload CSV files with multiple leads through Streamlit, so that I can process large batches of leads efficiently.

#### Acceptance Criteria

1. WHEN a CSV file is uploaded via Streamlit file uploader THEN the system SHALL validate the file format and required columns
2. WHEN processing begins THEN the system SHALL provide real-time progress updates via Streamlit progress bars and status messages
3. IF a lead fails processing THEN the system SHALL log the error and continue with remaining leads
4. WHEN all leads are processed THEN the system SHALL display a summary report with success/failure counts in the Streamlit interface
5. WHEN CSV files are uploaded THEN they SHALL be processed in-memory using pandas DataFrames

### Requirement 12: Gmail Integration and Thread Management

**User Story:** As a user, I want the agent to integrate with my Gmail account, so that I can send emails, track conversations, and detect replies seamlessly.

#### Acceptance Criteria

1. WHEN sending emails THEN the system SHALL use Gmail API or Amazon SES with Gmail SMTP
2. WHEN fetching emails THEN the system SHALL retrieve messages from INBOX, Sent, and All Mail folders
3. IF email threads exist THEN the system SHALL preserve Gmail thread IDs and references
4. WHEN replies are detected THEN the system SHALL extract reply content and update lead status
5. WHEN authentication is required THEN the system SHALL use OAuth 2.0 for Gmail API access

### Requirement 13: Error Handling and Resilience

**User Story:** As a system administrator, I want the agent to handle errors gracefully and recover from failures, so that the system remains reliable and provides clear feedback.

#### Acceptance Criteria

1. WHEN external API calls fail THEN the system SHALL retry with exponential backoff up to 3 attempts
2. IF AWS service calls fail THEN the system SHALL log errors to CloudWatch and alert administrators
3. WHEN LLM responses are malformed THEN the system SHALL validate JSON output and request regeneration
4. IF critical errors occur THEN the system SHALL fail gracefully and provide user-friendly error messages
5. WHEN processing batches THEN the system SHALL isolate failures to individual items without affecting the entire batch

### Requirement 14: Monitoring, Logging, and Observability

**User Story:** As a DevOps engineer, I want comprehensive monitoring and logging, so that I can track system performance, debug issues, and ensure reliability.

#### Acceptance Criteria

1. WHEN the agent executes tasks THEN it SHALL log all operations to Amazon CloudWatch Logs
2. WHEN performance metrics are collected THEN they SHALL be sent to CloudWatch Metrics
3. IF errors occur THEN the system SHALL create CloudWatch Alarms for critical failures
4. WHEN tracing requests THEN the system SHALL use AWS X-Ray for distributed tracing
5. WHEN monitoring costs THEN the system SHALL track AWS service usage and provide cost estimates

### Requirement 15: Security and Compliance

**User Story:** As a security officer, I want the agent to follow AWS security best practices, so that sensitive data is protected and compliance requirements are met.

#### Acceptance Criteria

1. WHEN storing credentials THEN the system SHALL use AWS Secrets Manager or Systems Manager Parameter Store
2. WHEN accessing AWS services THEN the system SHALL use IAM roles with least-privilege permissions
3. IF data is stored THEN it SHALL be encrypted at rest using AWS KMS
4. WHEN data is transmitted THEN it SHALL be encrypted in transit using TLS 1.2 or higher
5. WHEN handling PII THEN the system SHALL comply with data privacy regulations (GDPR, CCPA)
6. WHEN users authenticate THEN the system SHALL use Amazon Cognito with MFA support

### Requirement 16: Maintain Existing Architecture and Infrastructure

**User Story:** As a system maintainer, I want to preserve the existing Streamlit frontend and Python backend logic, so that the Bedrock integration enhances rather than replaces the current working system.

#### Acceptance Criteria

1. WHEN integrating Bedrock Agent THEN the system SHALL maintain the existing Streamlit application structure and user interface
2. WHEN Bedrock action groups execute THEN they SHALL call existing Python functions (supervisor_node, scrape_company_node, write_emails_node) without duplicating business logic
3. WHEN the Streamlit frontend interacts with the agent THEN it SHALL continue using existing session state patterns with minimal changes
4. WHEN data is persisted THEN the system SHALL continue using existing JSON file storage (sent_emails.json, followups.json, etc.)
5. WHEN the LangGraph workflow is enhanced THEN it SHALL integrate Bedrock reasoning LLMs while maintaining the existing PipelineState structure
6. WHEN deploying THEN the system SHALL support running Streamlit locally or on cloud infrastructure with Bedrock Agent integration via AWS SDK

### Requirement 17: Deployment and Infrastructure as Code

**User Story:** As a DevOps engineer, I want AWS Bedrock Agent infrastructure defined as code, so that deployments are repeatable, version-controlled, and automated.

#### Acceptance Criteria

1. WHEN deploying Bedrock Agent infrastructure THEN the system SHALL use AWS CDK (Python preferred) or Terraform
2. WHEN deploying Lambda functions for action groups THEN the system SHALL use AWS SAM, CDK, or Serverless Framework with Python runtime
3. WHEN defining the Bedrock Agent THEN the infrastructure code SHALL include: agent configuration, action groups, Lambda functions, IAM roles, and knowledge base setup
4. WHEN environments are created THEN the system SHALL support dev and production configurations with separate Bedrock Agents
5. WHEN updating the agent THEN the system SHALL version agent configurations and support rollback capabilities
6. WHEN the infrastructure is deployed THEN it SHALL output the Bedrock Agent ID and ARN for integration with the Streamlit application
