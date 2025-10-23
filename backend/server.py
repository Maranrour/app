from fastapi import FastAPI, APIRouter, UploadFile, File, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List
import uuid
from datetime import datetime, timezone
from landingai_ade import LandingAIADE
import tempfile


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Initialize LandingAI ADE client
ade_client = LandingAIADE(
    apikey=os.environ.get("VISION_AGENT_API_KEY")
)

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# Define Models
class Document(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    filename: str
    parsed_content: str
    file_size: int
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class DocumentResponse(BaseModel):
    id: str
    filename: str
    parsed_content: str
    file_size: int
    timestamp: str


@api_router.get("/")
async def root():
    return {"message": "PDF Parser API"}


@api_router.post("/parse-pdf", response_model=DocumentResponse)
async def parse_pdf(file: UploadFile = File(...)):
    """Parse a PDF file and extract structured data"""
    
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    try:
        # Read the uploaded file
        content = await file.read()
        file_size = len(content)
        
        # Save temporarily to pass to API
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as temp_file:
            temp_file.write(content)
            temp_path = temp_file.name
        
        # Parse the document using LandingAI ADE
        parse_response = ade_client.parse(
            document=Path(temp_path),
            model="dpt-2"
        )
        
        # Clean up temp file
        os.unlink(temp_path)
        
        # Extract markdown content from response
        parsed_content = ""
        if hasattr(parse_response, 'markdown'):
            parsed_content = parse_response.markdown
        elif hasattr(parse_response, 'text'):
            parsed_content = parse_response.text
        elif isinstance(parse_response, dict):
            parsed_content = parse_response.get('markdown', parse_response.get('text', str(parse_response)))
        else:
            parsed_content = str(parse_response)
        
        # Create document object
        doc = Document(
            filename=file.filename,
            parsed_content=parsed_content,
            file_size=file_size
        )
        
        # Save to MongoDB
        doc_dict = doc.model_dump()
        doc_dict['timestamp'] = doc_dict['timestamp'].isoformat()
        await db.documents.insert_one(doc_dict)
        
        return DocumentResponse(
            id=doc.id,
            filename=doc.filename,
            parsed_content=doc.parsed_content,
            file_size=doc.file_size,
            timestamp=doc_dict['timestamp']
        )
        
    except Exception as e:
        logger.error(f"Error parsing PDF: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error processing PDF: {str(e)}")


@api_router.get("/documents", response_model=List[DocumentResponse])
async def get_documents():
    """Get all parsed documents"""
    documents = await db.documents.find({}, {"_id": 0}).sort("timestamp", -1).to_list(1000)
    return documents


@api_router.get("/documents/{doc_id}", response_model=DocumentResponse)
async def get_document(doc_id: str):
    """Get a specific document by ID"""
    document = await db.documents.find_one({"id": doc_id}, {"_id": 0})
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return document


# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()