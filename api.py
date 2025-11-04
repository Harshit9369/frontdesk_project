from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import database as db
from livekit.api import AccessToken, VideoGrants
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

db.init_database()

LIVEKIT_URL = os.getenv("LIVEKIT_URL")
LIVEKIT_API_KEY = os.getenv("LIVEKIT_API_KEY")
LIVEKIT_API_SECRET = os.getenv("LIVEKIT_API_SECRET")

# INITIALIZING THE MODELS HERE:

class TokenRequest(BaseModel):
    room: str
    username: str


class TokenResponse(BaseModel):
    accessToken: str


class HelpRequest(BaseModel):
    id: int
    question: str
    customer_id: int
    status: str
    created_at: str
    participant_id: Optional[str]


class AnswerRequest(BaseModel):
    answer: str
    integrate_kb: bool = False
    kb_category: Optional[str] = None
    kb_key: Optional[str] = None


class SystemStats(BaseModel):
    total_requests: int
    pending_requests: int
    resolved_requests: int
    timeout_requests: int
    avg_response_time_seconds: int
    knowledge_base_size: int
    total_customers: int

# ROUTES AND STUFF:

@app.post("/api/token", response_model=TokenResponse)
async def get_token(req: TokenRequest):
    try:
        token = AccessToken(LIVEKIT_API_KEY, LIVEKIT_API_SECRET) \
            .with_identity(req.username) \
            .with_name(req.username) \
            .with_grants(VideoGrants(
                room_join=True,
                room=req.room,
            )).to_jwt()
        
        return TokenResponse(accessToken=token)
    except Exception as e:
        print(f"Token error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/requests/pending", response_model=List[HelpRequest])
async def get_pending_requests():
    """Get all pending help requests."""
    requests = db.list_help_requests(status='pending')
    return [HelpRequest(**dict(r)) for r in requests]


@app.get("/api/requests/resolved", response_model=List[HelpRequest])
async def get_resolved_requests():
    """Get all resolved requests."""
    requests = db.list_help_requests(status='resolved')
    return [HelpRequest(**dict(r)) for r in requests]


@app.get("/api/requests/history", response_model=List[HelpRequest])
async def get_request_history():
    """Get all requests (pending + resolved + timeout)."""
    requests = db.list_help_requests()
    return [HelpRequest(**dict(r)) for r in requests]


@app.post("/api/requests/{request_id}/answer")
async def answer_request(request_id: int, answer_req: AnswerRequest):
    """Answer a help request and optionally add to knowledge base."""
    success = db.resolve_help_request(
        request_id=request_id,
        answer=answer_req.answer,
        integrate_to_kb=answer_req.integrate_kb,
        kb_category=answer_req.kb_category,
        kb_key=answer_req.kb_key
    )
    
    if not success:
        raise HTTPException(status_code=404, detail="Request not found")
    
    return {"success": True, "message": "Request resolved, customer will be notified"}

@app.get("/api/knowledge-base")
async def get_knowledge_base():
    """Get all KB entries grouped by category."""
    entries = db.get_all_kb_entries()
    
    grouped = {}
    for entry in entries:
        category = entry['category']
        if category not in grouped:
            grouped[category] = []
        grouped[category].append(entry)
    
    return grouped


@app.post("/api/knowledge-base/add")
async def add_kb_entry(data: dict):
    """Add new KB entry."""
    success = db.add_to_knowledge_base(
        category=data.get('category'),
        key=data.get('key'),
        value=data.get('value')
    )
    
    if not success:
        raise HTTPException(status_code=500, detail="Failed to add KB entry")
    
    return {"success": True}

@app.get("/api/stats", response_model=SystemStats)
async def get_stats():
    """Get system statistics."""
    stats = db.get_system_stats()
    return SystemStats(**stats)



@app.get("/api/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok", "message": "Luxe Salon AI Receptionist API"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
