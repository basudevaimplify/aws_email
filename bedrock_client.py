"""AWS Bedrock client wrapper for LLM operations."""
import json
import logging
import os
from functools import lru_cache
from typing import Any, Dict, List, Optional

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

LOGGER = logging.getLogger(__name__)


class BedrockLLMClient:
    """Wrapper for AWS Bedrock Runtime API for LLM operations."""
    
    def __init__(
        self,
        model_id: str = None,
        region: str = None,
        max_retries: int = 3
    ):
        """
        Initialize Bedrock LLM client.
        
        Args:
            model_id: Bedrock model ID (defaults to Claude 3.5 Sonnet)
            region: AWS region (defaults to us-east-1)
            max_retries: Maximum retry attempts for API calls
        """
        self.model_id = model_id or os.getenv(
            "BEDROCK_MODEL_ID",
            "us.anthropic.claude-3-5-sonnet-20241022-v2:0"
        )
        self.region = region or os.getenv("AWS_REGION", "us-east-1")
        
        # Configure boto3 with retry logic
        config = Config(
            retries={'max_attempts': max_retries, 'mode': 'adaptive'},
            read_timeout=300,
            connect_timeout=60
        )
        
        # Use standard AWS credentials (access key/secret or IAM role)
        LOGGER.info("Using standard AWS credentials for Bedrock")
        self.client = boto3.client(
            'bedrock-runtime',
            region_name=self.region,
            config=config
        )
        
        LOGGER.info(f"Initialized Bedrock LLM client with model: {self.model_id}")
    
    def generate_text(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 2048,
        temperature: float = 0.7,
        system_prompt: Optional[str] = None,
        response_format: Optional[str] = None
    ) -> str:
        """
        Generate text using Claude model.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature (0-1)
            system_prompt: Optional system prompt
            response_format: Optional format hint (e.g., 'json')
            
        Returns:
            Generated text content
            
        Raises:
            RuntimeError: If API call fails after retries
        """
        try:
            # Build request body for Claude
            body = {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": max_tokens,
                "temperature": temperature,
                "messages": messages
            }
            
            if system_prompt:
                body["system"] = system_prompt
            
            # Add JSON format hint if requested
            if response_format == "json":
                if system_prompt:
                    body["system"] += "\n\nYou must respond with valid JSON only."
                else:
                    body["system"] = "You must respond with valid JSON only."
            
            LOGGER.debug(f"Calling Bedrock with model: {self.model_id}")
            
            # Retry logic with exponential backoff for throttling
            max_retries = 5
            base_delay = 1
            
            for attempt in range(max_retries):
                try:
                    response = self.client.invoke_model(
                        modelId=self.model_id,
                        body=json.dumps(body)
                    )
                    
                    response_body = json.loads(response['body'].read())
                    
                    # Extract text from Claude response
                    content = response_body.get('content', [])
                    if content and len(content) > 0:
                        text = content[0].get('text', '')
                        LOGGER.debug(f"Generated {len(text)} characters")
                        return text
                    
                    raise RuntimeError("No content in Bedrock response")
                    
                except ClientError as e:
                    error_code = e.response['Error']['Code']
                    error_msg = e.response['Error']['Message']
                    
                    # Handle throttling with exponential backoff
                    if error_code == 'ThrottlingException' and attempt < max_retries - 1:
                        delay = base_delay * (2 ** attempt)
                        LOGGER.warning(f"Throttled by Bedrock API. Retrying in {delay}s (attempt {attempt + 1}/{max_retries})")
                        import time
                        time.sleep(delay)
                        continue
                    
                    LOGGER.error(f"Bedrock API error ({error_code}): {error_msg}")
                    raise RuntimeError(f"Bedrock API call failed: {error_msg}") from e
        
        except Exception as e:
            LOGGER.error(f"Unexpected error calling Bedrock: {e}")
            raise RuntimeError(f"Failed to generate text: {e}") from e
    
    def generate_embeddings(
        self,
        texts: List[str],
        model_id: str = None
    ) -> List[List[float]]:
        """
        Generate embeddings using Bedrock Titan Embeddings.
        
        Args:
            texts: List of texts to embed
            model_id: Embedding model ID (defaults to Titan)
            
        Returns:
            List of embedding vectors
        """
        embed_model = model_id or os.getenv(
            "BEDROCK_EMBED_MODEL_ID",
            "amazon.titan-embed-text-v1"
        )
        
        embeddings = []
        
        try:
            for text in texts:
                body = json.dumps({"inputText": text})
                
                response = self.client.invoke_model(
                    modelId=embed_model,
                    body=body
                )
                
                response_body = json.loads(response['body'].read())
                embedding = response_body.get('embedding', [])
                embeddings.append(embedding)
            
            LOGGER.debug(f"Generated {len(embeddings)} embeddings")
            return embeddings
            
        except Exception as e:
            LOGGER.error(f"Error generating embeddings: {e}")
            raise RuntimeError(f"Failed to generate embeddings: {e}") from e
    
    def chat_completion(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 2048,
        temperature: float = 0.7,
        response_format: Optional[str] = None
    ) -> str:
        """
        Simple chat completion (convenience method).
        
        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            response_format: Optional format hint (e.g., 'json')
            
        Returns:
            Generated response text
        """
        messages = [{"role": "user", "content": prompt}]
        
        return self.generate_text(
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            system_prompt=system_prompt,
            response_format=response_format
        )


@lru_cache(maxsize=1)
def get_bedrock_client() -> BedrockLLMClient:
    """Get cached Bedrock LLM client instance."""
    return BedrockLLMClient()


# Backward compatibility: provide OpenAI-like interface
class BedrockOpenAIAdapter:
    """
    Adapter to make Bedrock client compatible with OpenAI client interface.
    Allows gradual migration from OpenAI to Bedrock.
    """
    
    def __init__(self):
        self.bedrock_client = get_bedrock_client()
    
    class ChatCompletions:
        """Mimics OpenAI chat.completions interface."""
        
        def __init__(self, bedrock_client: BedrockLLMClient):
            self.bedrock_client = bedrock_client
        
        def create(
            self,
            model: str,
            messages: List[Dict[str, str]],
            temperature: float = 0.7,
            max_tokens: int = 2048,
            response_format: Optional[Dict[str, str]] = None,
            **kwargs
        ):
            """Create chat completion (OpenAI-compatible)."""
            # Extract system message if present
            system_prompt = None
            user_messages = []
            
            for msg in messages:
                if msg.get('role') == 'system':
                    system_prompt = msg.get('content')
                else:
                    user_messages.append(msg)
            
            # Determine response format
            format_type = None
            if response_format and response_format.get('type') == 'json_object':
                format_type = 'json'
            
            # Call Bedrock
            text = self.bedrock_client.generate_text(
                messages=user_messages,
                max_tokens=max_tokens,
                temperature=temperature,
                system_prompt=system_prompt,
                response_format=format_type
            )
            
            # Return OpenAI-like response structure
            class Choice:
                def __init__(self, text):
                    self.message = type('Message', (), {'content': text})()
            
            class Response:
                def __init__(self, text):
                    self.choices = [Choice(text)]
            
            return Response(text)
    
    class Embeddings:
        """Mimics OpenAI embeddings interface."""
        
        def __init__(self, bedrock_client: BedrockLLMClient):
            self.bedrock_client = bedrock_client
        
        def create(self, model: str, input: List[str], **kwargs):
            """Create embeddings (OpenAI-compatible)."""
            embeddings = self.bedrock_client.generate_embeddings(input)
            
            # Return OpenAI-like response structure
            class EmbeddingData:
                def __init__(self, embedding):
                    self.embedding = embedding
            
            class Response:
                def __init__(self, embeddings):
                    self.data = [EmbeddingData(emb) for emb in embeddings]
            
            return Response(embeddings)
    
    @property
    def chat(self):
        """Access chat completions."""
        class Chat:
            def __init__(self, bedrock_client):
                self.completions = BedrockOpenAIAdapter.ChatCompletions(bedrock_client)
        
        return Chat(self.bedrock_client)
    
    @property
    def embeddings(self):
        """Access embeddings."""
        return self.Embeddings(self.bedrock_client)


def get_llm_client(use_bedrock: bool = None):
    """
    Get LLM client (Bedrock or OpenAI based on configuration).
    
    Args:
        use_bedrock: Deprecated parameter, always uses Bedrock now.
    
    Returns:
        LLM client with OpenAI-compatible interface (Bedrock)
    """
    LOGGER.info("Using AWS Bedrock for LLM operations")
    return BedrockOpenAIAdapter()
