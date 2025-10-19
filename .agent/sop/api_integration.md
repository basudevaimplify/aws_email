# API Integration Guide

## FastAPI Backend Architecture

### API Structure
```python
# app/main.py - FastAPI application setup
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from app.api import leads, campaigns, emails, chat, gmail
from app.auth.routes import auth_router

app = FastAPI(title="LangGraph Email Assistant", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router, prefix="/auth", tags=["auth"])
app.include_router(leads.router, prefix="/api", tags=["leads"])
app.include_router(campaigns.router, prefix="/api", tags=["campaigns"])
app.include_router(emails.router, prefix="/api", tags=["emails"])
app.include_router(chat.router, prefix="/ws", tags=["websocket"])
app.include_router(gmail.router, prefix="/api", tags=["gmail"])
```

### Supabase Authentication Integration
```python
# app/auth/supabase_auth.py
from supabase import Client
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.database import get_supabase

security = HTTPBearer()

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    supabase: Client = Depends(get_supabase)
):
    """Get current authenticated user from Supabase token."""
    try:
        # Verify token with Supabase
        response = supabase.auth.get_user(credentials.credentials)
        
        if not response.user:
            raise HTTPException(
                status_code=401,
                detail="Invalid authentication credentials"
            )
        
        return response.user
        
    except Exception as e:
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication credentials"
        )

# app/services/auth_service.py
class AuthService:
    def __init__(self, supabase: Client):
        self.supabase = supabase
    
    async def sign_up(self, email: str, password: str, full_name: str):
        """Register new user with Supabase Auth."""
        try:
            response = self.supabase.auth.sign_up({
                "email": email,
                "password": password,
                "options": {
                    "data": {"full_name": full_name}
                }
            })
            
            if response.user:
                return {
                    "user": response.user,
                    "session": response.session
                }
            else:
                raise HTTPException(status_code=400, detail="Registration failed")
                
        except Exception as e:
            raise HTTPException(status_code=400, detail=str(e))
    
    async def sign_in(self, email: str, password: str):
        """Sign in user with Supabase Auth."""
        try:
            response = self.supabase.auth.sign_in_with_password({
                "email": email,
                "password": password
            })
            
            return {
                "user": response.user,
                "session": response.session,
                "access_token": response.session.access_token
            }
            
        except Exception as e:
            raise HTTPException(status_code=401, detail="Invalid credentials")
```

## OpenAI Integration

### Service Layer Implementation
```python
# app/services/openai_service.py
from openai import OpenAI
from app.config import settings
from app.models.email import EmailDraftCreate

class OpenAIService:
    def __init__(self):
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.OPENAI_MODEL
        self.embed_model = settings.OPENAI_EMBED_MODEL
    
    async def generate_email_draft(self, lead_data: dict, company_info: dict) -> dict:
        """Generate personalized email draft."""
        prompt = self._build_email_prompt(lead_data, company_info)
        
        response = await self.client.chat.completions.create(
            model=self.model,
            temperature=0.2,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert SDR writing personalized emails."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )
        
        return json.loads(response.choices[0].message.content)
    
    async def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for text chunks."""
        response = await self.client.embeddings.create(
            model=self.embed_model,
            input=texts
        )
        return [item.embedding for item in response.data]
```

### API Endpoints
```python
# app/api/emails.py
from fastapi import APIRouter, Depends, BackgroundTasks
from app.services.openai_service import OpenAIService
from app.services.email_service import EmailService

router = APIRouter(prefix="/emails")

@router.post("/generate", response_model=EmailDraft)
async def generate_email_draft(
    request: EmailGenerateRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    openai_service: OpenAIService = Depends(get_openai_service),
    email_service: EmailService = Depends(get_email_service)
):
    """Generate email draft for lead."""
    # Start background task for email generation
    task_id = str(uuid.uuid4())
    background_tasks.add_task(
        generate_email_background,
        task_id,
        request.lead_id,
        current_user.id,
        openai_service,
        email_service
    )
    
    return {"task_id": task_id, "status": "started"}
```

### Chat Completions
```python
def generate_email_content(prompt_data: Dict) -> str:
    """Generate email using OpenAI chat completion."""
    client = get_openai_client()
    
    response = client.chat.completions.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        temperature=0.2,  # Lower for consistent output
        response_format={"type": "json_object"},  # For structured output
        messages=[
            {
                "role": "system",
                "content": "You are an expert SDR writing personalized emails."
            },
            {
                "role": "user", 
                "content": json.dumps(prompt_data)
            }
        ]
    )
    
    return response.choices[0].message.content
```

### Embeddings
```python
def embed_texts(texts: List[str]) -> np.ndarray:
    """Generate embeddings for text chunks."""
    if not texts:
        return np.zeros((0, 1536), dtype="float32")
        
    client = get_openai_client()
    response = client.embeddings.create(
        model=os.getenv("OPENAI_EMBED_MODEL", "text-embedding-3-small"),
        input=texts
    )
    
    vectors = [item.embedding for item in response.data]
    return np.array(vectors, dtype="float32")
```

### Error Handling
```python
from openai import OpenAI, OpenAIError, RateLimitError

try:
    response = client.chat.completions.create(...)
except RateLimitError:
    # Handle rate limiting
    st.warning("Rate limit reached. Please wait a moment.")
    time.sleep(60)
except OpenAIError as e:
    # Handle API errors
    logger.error(f"OpenAI API error: {e}")
    return fallback_response()
except Exception as e:
    # Handle unexpected errors
    logger.exception("Unexpected error in OpenAI call")
    raise
```

## Gmail Integration

### Service Layer Implementation
```python
# app/services/gmail_service.py
import imaplib
import smtplib
from email.mime.text import MIMEText
from app.config import settings

class GmailService:
    def __init__(self):
        self.smtp_user = settings.SMTP_USER
        self.smtp_pass = settings.SMTP_PASS
    
    async def fetch_recent_messages(self, user_id: str, limit: int = 20) -> List[dict]:
        """Fetch recent Gmail messages for user."""
        # Get user's Gmail credentials from database
        user_gmail = await self.get_user_gmail_config(user_id)
        
        with imaplib.IMAP4_SSL("imap.gmail.com", 993) as imap:
            imap.login(user_gmail.email, user_gmail.app_password)
            imap.select("INBOX")
            
            status, data = imap.search(None, "ALL")
            message_ids = data[0].split()[-limit:]
            
            messages = []
            for msg_id in reversed(message_ids):
                # Process message...
                messages.append(processed_message)
            
            return messages
    
    async def send_email(self, to_email: str, subject: str, body: str) -> bool:
        """Send email via Gmail SMTP."""
        try:
            msg = MIMEText(body, "plain", "utf-8")
            msg["Subject"] = subject
            msg["From"] = self.smtp_user
            msg["To"] = to_email
            
            with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
                server.login(self.smtp_user, self.smtp_pass)
                server.send_message(msg)
            
            return True
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False
```

### API Endpoints
```python
# app/api/gmail.py
from fastapi import APIRouter, Depends, HTTPException
from app.services.gmail_service import GmailService

router = APIRouter(prefix="/gmail")

@router.get("/messages", response_model=List[GmailMessage])
async def get_gmail_messages(
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    gmail_service: GmailService = Depends(get_gmail_service)
):
    """Fetch recent Gmail messages."""
    try:
        messages = await gmail_service.fetch_recent_messages(
            current_user.id, limit
        )
        return messages
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/send")
async def send_email(
    request: SendEmailRequest,
    current_user: User = Depends(get_current_user),
    gmail_service: GmailService = Depends(get_gmail_service)
):
    """Send email via Gmail."""
    success = await gmail_service.send_email(
        request.to_email,
        request.subject,
        request.body
    )
    
    if not success:
        raise HTTPException(status_code=500, detail="Failed to send email")
    
    return {"status": "sent"}
```

### SMTP Sending
```python
def send_email_via_smtp(subject: str, body: str, recipient: str):
    """Send email via Gmail SMTP."""
    import smtplib
    from email.mime.text import MIMEText
    
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASS")
    
    if not smtp_user or not smtp_pass:
        raise RuntimeError("SMTP credentials missing")
    
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = smtp_user
    msg["To"] = recipient
    
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(smtp_user, smtp_pass)
        server.send_message(msg)
```

### Gmail App Password Setup
1. **Enable 2FA**: Go to Google Account > Security > 2-Step Verification
2. **Generate App Password**: Security > App Passwords > Select "Mail"
3. **Use Generated Password**: 16-character password for SMTP_PASS
4. **Test Connection**: Use the test function to verify setup

### Thread Management
```python
def build_threads(messages: List[Dict]) -> List[Dict]:
    """Group messages into conversation threads."""
    threads = {}
    
    for message in messages:
        # Use Gmail thread ID or create synthetic one
        thread_id = (
            message.get("thread_id") or 
            f"{message.get('subject', '').lower()}::{message.get('sender', '')}"
        )
        
        if thread_id not in threads:
            threads[thread_id] = {
                "thread_id": thread_id,
                "messages": [],
                "participants": set()
            }
        
        threads[thread_id]["messages"].append(message)
        threads[thread_id]["participants"].add(message.get("sender", ""))
    
    return list(threads.values())
```

## Apify Integration

### Configuration
```python
# Environment setup
APIFY_API_KEY=your_apify_token  # Optional but recommended

class CompanyScraper:
    def __init__(self):
        self.token = os.getenv("APIFY_API_KEY")
        
        if not self.token:
            print("⚠️ Apify not configured - using fallback mode")
            self.client = None
        else:
            self.client = ApifyClient(self.token)
            self.actor = "apify/website-content-crawler"
```

### Website Scraping
```python
def scrape_company_website(self, company_url: str) -> Dict:
    """Scrape company website for information."""
    if not self.client:
        return self._create_fallback_info(company_url)
    
    # Optimized scraping configuration
    run_input = {
        "startUrls": [{"url": company_url}],
        "maxCrawlDepth": 3,
        "maxCrawlPages": 20,
        "requestTimeoutSecs": 30,
        "htmlTransformer": "readableText",
        "aggressivePrune": True,
        "blockMedia": True,
        "removeCookieWarnings": True
    }
    
    try:
        run = self.client.actor(self.actor).call(run_input=run_input)
        return self._extract_company_info(run, company_url)
    except ApifyApiError as e:
        logger.warning(f"Apify scraping failed: {e}")
        return self._create_fallback_info(company_url)
```

### Data Extraction
```python
def _extract_company_info(self, run_dict: Dict, company_url: str) -> Dict:
    """Extract structured data from scraped content."""
    dataset_id = run_dict["defaultDatasetId"]
    
    company_info = {
        "company_url": company_url,
        "company_name": "",
        "description": "",
        "services": [],
        "contact_info": {},
        "full_content": ""
    }
    
    # Process scraped items
    for item in self.client.dataset(dataset_id).iterate_items():
        text = item.get("text", "")
        url = item.get("url", "")
        
        # Extract specific information based on URL patterns
        if "about" in url.lower():
            company_info["description"] = self._extract_description(text)
        elif "service" in url.lower():
            company_info["services"].extend(self._extract_services(text))
        
        company_info["full_content"] += f"\n{text}"
    
    return self._clean_and_limit_content(company_info)
```

### Fallback Handling
```python
def _create_fallback_info(self, company_url: str) -> Dict:
    """Create basic company info when scraping fails."""
    return {
        "company_url": company_url,
        "company_name": self._extract_domain_name(company_url),
        "description": "Company information not available",
        "services": [],
        "contact_info": {},
        "full_content": f"Company website: {company_url}",
        "scraping_status": "failed"
    }

def _extract_domain_name(self, url: str) -> str:
    """Extract company name from domain."""
    from urllib.parse import urlparse
    
    try:
        domain = urlparse(url).netloc.replace('www.', '')
        return domain.split('.')[0].title()
    except:
        return "Unknown Company"
```

## WebSocket Integration

### Real-time Chat Implementation
```python
# app/api/chat.py
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from app.services.chat_service import ChatService
from app.core.websocket_manager import ConnectionManager

router = APIRouter()
manager = ConnectionManager()

@router.websocket("/chat/{user_id}")
async def websocket_chat(
    websocket: WebSocket,
    user_id: str,
    chat_service: ChatService = Depends(get_chat_service)
):
    await manager.connect(websocket, user_id)
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_json()
            
            # Process message through chat service
            response = await chat_service.process_message(
                user_id, data["message"]
            )
            
            # Send response back to client
            await manager.send_personal_message(response, user_id)
            
    except WebSocketDisconnect:
        manager.disconnect(user_id)

# app/core/websocket_manager.py
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, websocket: WebSocket, user_id: str):
        await websocket.accept()
        self.active_connections[user_id] = websocket
    
    def disconnect(self, user_id: str):
        if user_id in self.active_connections:
            del self.active_connections[user_id]
    
    async def send_personal_message(self, message: dict, user_id: str):
        if user_id in self.active_connections:
            websocket = self.active_connections[user_id]
            await websocket.send_json(message)
```

## FAISS Vector Database

### Knowledge Base Service
```python
# app/services/knowledge_service.py
import faiss
import pickle
from pathlib import Path
from app.services.openai_service import OpenAIService

class KnowledgeService:
    def __init__(self, openai_service: OpenAIService):
        self.openai_service = openai_service
        self.index_path = Path("data/faiss/knowledge.index")
        self.metadata_path = Path("data/faiss/metadata.pkl")
        self.index = None
        self.metadata = None
    
    async def initialize(self):
        """Initialize or load FAISS index."""
        if self.index_path.exists() and self.metadata_path.exists():
            self.index = faiss.read_index(str(self.index_path))
            with self.metadata_path.open("rb") as f:
                self.metadata = pickle.load(f)
        else:
            await self.build_index()
    
    async def build_index(self):
        """Build FAISS index from knowledge base documents."""
        # Extract text chunks from documents
        chunks = await self.extract_document_chunks()
        
        # Generate embeddings
        embeddings = await self.openai_service.generate_embeddings(chunks)
        
        # Create FAISS index
        dimension = len(embeddings[0])
        self.index = faiss.IndexFlatL2(dimension)
        self.index.add(np.array(embeddings, dtype=np.float32))
        
        # Save metadata
        self.metadata = [{"text": chunk} for chunk in chunks]
        
        # Persist to disk
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(self.index_path))
        with self.metadata_path.open("wb") as f:
            pickle.dump(self.metadata, f)
    
    async def query(self, question: str, top_k: int = 5) -> str:
        """Query knowledge base for relevant information."""
        if not self.index:
            await self.initialize()
        
        # Generate query embedding
        query_embedding = await self.openai_service.generate_embeddings([question])
        
        # Search similar chunks
        distances, indices = self.index.search(
            np.array(query_embedding, dtype=np.float32), top_k
        )
        
        # Retrieve relevant text
        context_parts = []
        for idx in indices[0]:
            if idx != -1 and 0 <= idx < len(self.metadata):
                context_parts.append(self.metadata[idx]["text"])
        
        return "\n\n".join(context_parts)
```

### API Endpoints
```python
# app/api/knowledge.py
from fastapi import APIRouter, Depends
from app.services.knowledge_service import KnowledgeService

router = APIRouter(prefix="/knowledge")

@router.post("/query", response_model=KnowledgeResponse)
async def query_knowledge_base(
    request: KnowledgeQuery,
    knowledge_service: KnowledgeService = Depends(get_knowledge_service)
):
    """Query the knowledge base for relevant information."""
    context = await knowledge_service.query(request.question, request.top_k)
    
    return KnowledgeResponse(
        question=request.question,
        context=context,
        sources=[]  # Add source tracking if needed
    )

@router.post("/rebuild")
async def rebuild_knowledge_base(
    knowledge_service: KnowledgeService = Depends(get_knowledge_service),
    current_user: User = Depends(get_current_admin_user)
):
    """Rebuild the knowledge base index."""
    await knowledge_service.build_index()
    return {"status": "rebuilt"}
```

### Similarity Search
```python
def query_product_knowledge(question: str, top_k: int = 5) -> str:
    """Query knowledge base for relevant information."""
    index, metadata = load_faiss_index()
    
    # Generate query embedding
    query_vector = embed_texts([question])
    if query_vector.size == 0:
        return ""
    
    # Search for similar content
    top_k = min(top_k, index.ntotal)
    distances, indices = index.search(query_vector, top_k)
    
    # Retrieve matching text chunks
    context_parts = []
    for idx in indices[0]:
        if idx != -1 and 0 <= idx < len(metadata):
            context_parts.append(metadata[idx]["text"])
    
    return "\n\n".join(context_parts)
```

### PDF Processing
```python
def get_pdf_chunks() -> List[str]:
    """Extract and chunk text from PDF document."""
    if not APPLE_PDF_PATH.exists():
        raise FileNotFoundError("PDF file not found")
    
    # Extract text from PDF
    reader = PdfReader(str(APPLE_PDF_PATH))
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    
    # Split into chunks
    return chunk_text(text, chunk_size=800, overlap=200)

def chunk_text(text: str, chunk_size: int = 800, overlap: int = 200) -> List[str]:
    """Split text into overlapping chunks."""
    tokens = text.split()
    chunks = []
    start = 0
    
    while start < len(tokens):
        end = min(len(tokens), start + chunk_size)
        chunk = " ".join(tokens[start:end]).strip()
        
        if chunk:
            chunks.append(chunk)
        
        if end == len(tokens):
            break
            
        start = max(0, end - overlap)
    
    return chunks
```

## Rate Limiting and Error Handling

### OpenAI Rate Limits
```python
import time
from openai import RateLimitError

def call_openai_with_retry(func, max_retries=3, base_delay=1):
    """Call OpenAI function with exponential backoff."""
    for attempt in range(max_retries):
        try:
            return func()
        except RateLimitError:
            if attempt == max_retries - 1:
                raise
            delay = base_delay * (2 ** attempt)
            time.sleep(delay)
        except Exception as e:
            logger.error(f"OpenAI call failed (attempt {attempt + 1}): {e}")
            if attempt == max_retries - 1:
                raise
            time.sleep(1)
```

### Gmail Rate Limits
```python
def fetch_with_rate_limit(fetch_func, delay=1):
    """Fetch Gmail data with rate limiting."""
    try:
        return fetch_func()
    except imaplib.IMAP4.error as e:
        if "rate limit" in str(e).lower():
            time.sleep(delay)
            return fetch_func()
        raise
```

### Apify Rate Limits
```python
def scrape_with_fallback(scraper, url, max_attempts=3):
    """Scrape with multiple build attempts."""
    build_tags = [None, "stable", "beta", "latest"]
    
    for build_tag in build_tags[:max_attempts]:
        try:
            if build_tag:
                return scraper.client.actor(scraper.actor).call(
                    run_input=scraper.config, 
                    build=build_tag
                )
            else:
                return scraper.client.actor(scraper.actor).call(
                    run_input=scraper.config
                )
        except ApifyApiError as e:
            logger.warning(f"Build {build_tag} failed: {e}")
            continue
    
    # All attempts failed
    return scraper._create_fallback_info(url)
```

## Testing API Integrations

### OpenAI Testing
```python
def test_openai_connection():
    """Test OpenAI API connectivity."""
    try:
        client = get_openai_client()
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": "Hello"}],
            max_tokens=10
        )
        return True, "OpenAI connection successful"
    except Exception as e:
        return False, f"OpenAI connection failed: {e}"
```

### Gmail Testing
```python
def test_gmail_connection():
    """Test Gmail IMAP/SMTP connectivity."""
    try:
        messages = fetch_recent_messages(limit=1)
        return True, f"Gmail connection successful ({len(messages)} messages)"
    except Exception as e:
        return False, f"Gmail connection failed: {e}"
```

### Apify Testing
```python
def test_apify_connection():
    """Test Apify API connectivity."""
    try:
        scraper = CompanyScraper()
        if not scraper.client:
            return False, "Apify not configured"
        
        # Test with a simple website
        result = scraper.scrape_company_website("https://example.com")
        return True, "Apify connection successful"
    except Exception as e:
        return False, f"Apify connection failed: {e}"
```

## Related Documentation
- [Development Workflow](development_workflow.md)
- [Troubleshooting Guide](troubleshooting.md)
- [Project Architecture](../system/project_architecture.md)