from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import asyncio
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone

from search_engine import SearchEngine
from math_engine import solve_query as math_solve
from slang_translator import translate_slang
from query_classifier import classify_query

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Engines
search_engine = SearchEngine()

app = FastAPI()
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


# ---------- Models ----------

class ChatRequest(BaseModel):
    session_id: str
    message: str


class Source(BaseModel):
    title: str = ""
    url: str = ""
    snippet: str = ""


class MathStep(BaseModel):
    step: str = ""
    detail: str = ""


class ChatResponse(BaseModel):
    type: str
    answer: str
    sources: List[Source] = []
    math_steps: List[MathStep] = []
    thinking: str = ""


class SessionCreate(BaseModel):
    title: Optional[str] = "New Chat"


class SessionResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    title: str
    created_at: str
    updated_at: str


# ---------- Chat ----------

@api_router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    session_id = request.session_id
    message = request.message.strip()

    if not message:
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    # Store user message
    user_msg = {
        "id": str(uuid.uuid4()),
        "session_id": session_id,
        "role": "user",
        "content": message,
        "type": "text",
        "sources": [],
        "math_steps": [],
        "thinking": "",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    await db.messages.insert_one({**user_msg})

    # Classify
    query_type, _ = classify_query(message)
    translated = translate_slang(message, is_math=(query_type == 'math'))

    if query_type == 'greeting':
        answer = (
            "Hey! I'm **Shuriken Blade Beta** \u2014 your search and math assistant. "
            "Ask me anything \u2014 I can search the web and summarize answers, solve equations, "
            "find y-intercepts, derivatives, integrals, and more. What would you like to know?"
        )
        response = ChatResponse(type="greeting", answer=answer, thinking="Detected greeting")

    elif query_type == 'identity':
        answer = (
            "I'm **Shuriken** (Blade Beta) \u2014 an intelligent search and math engine.\n\n"
            "**What I can do:**\n"
            "- Search the web and summarize answers with source citations\n"
            "- Solve algebraic equations step-by-step\n"
            "- Find y-intercepts, slopes, derivatives, and integrals\n"
            "- Factor, simplify, and expand expressions\n"
            "- Understand slang and abbreviations\n\n"
            "Think of me as your research and math companion."
        )
        response = ChatResponse(type="identity", answer=answer, thinking="Identity question")

    elif query_type == 'math':
        thinking = f"Detected math query. Processing: {translated}"
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, math_solve, translated)
        steps = [MathStep(step=s['step'], detail=s['detail']) for s in result.get('steps', [])]
        response = ChatResponse(
            type="math",
            answer=result.get('answer', 'Could not solve'),
            math_steps=steps,
            thinking=thinking,
        )

    else:
        # Search
        thinking = f"Searching for: {translated}"
        loop = asyncio.get_event_loop()
        results = await loop.run_in_executor(None, search_engine.search, translated)

        if results:
            summary = search_engine.summarize(translated, results)
            sources = search_engine.get_sources(results, query=translated)
            source_models = [Source(**s) for s in sources]
            thinking += f" | Found {len(results)} results"
            response = ChatResponse(
                type="search",
                answer=summary,
                sources=source_models,
                thinking=thinking,
            )
        else:
            response = ChatResponse(
                type="search",
                answer="I couldn't find relevant results. Try rephrasing or being more specific.",
                thinking="No results found",
            )

    # Store assistant message
    assistant_msg = {
        "id": str(uuid.uuid4()),
        "session_id": session_id,
        "role": "assistant",
        "content": response.answer,
        "type": response.type,
        "sources": [s.model_dump() for s in response.sources],
        "math_steps": [s.model_dump() for s in response.math_steps],
        "thinking": response.thinking,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    await db.messages.insert_one({**assistant_msg})

    # Update session title on first message
    session = await db.sessions.find_one({"id": session_id}, {"_id": 0})
    if session and session.get('title') == 'New Chat':
        title = message[:50] + ('...' if len(message) > 50 else '')
        await db.sessions.update_one(
            {"id": session_id},
            {"$set": {"title": title, "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
    elif session:
        await db.sessions.update_one(
            {"id": session_id},
            {"$set": {"updated_at": datetime.now(timezone.utc).isoformat()}}
        )

    return response


# ---------- Sessions ----------

@api_router.post("/sessions", response_model=SessionResponse)
async def create_session(data: SessionCreate):
    session_data = {
        "id": str(uuid.uuid4()),
        "title": data.title,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    resp = SessionResponse(**session_data)
    await db.sessions.insert_one(session_data)
    return resp


@api_router.get("/sessions", response_model=List[SessionResponse])
async def list_sessions():
    sessions = await db.sessions.find({}, {"_id": 0}).sort("updated_at", -1).to_list(100)
    return [SessionResponse(**s) for s in sessions]


@api_router.get("/sessions/{session_id}")
async def get_session(session_id: str):
    session = await db.sessions.find_one({"id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    messages = await db.messages.find(
        {"session_id": session_id}, {"_id": 0}
    ).sort("timestamp", 1).to_list(1000)
    return {"session": session, "messages": messages}


@api_router.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    await db.sessions.delete_one({"id": session_id})
    await db.messages.delete_many({"session_id": session_id})
    return {"success": True}


@api_router.get("/")
async def root():
    return {"message": "Shuriken Blade Beta API"}


# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
