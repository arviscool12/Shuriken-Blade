# Shuriken (Blade Beta) - Product Requirements Document

## Original Problem Statement
Build an AI assistant named "Shuriken" (Blade Beta) that summarizes answers from DuckDuckGo search results without using any external AI API keys. The summaries must be intelligent, coherent, and well-ordered. The app includes a math engine, Gen-Z slang understanding, and a minimalist navy-blue dark-themed UI similar to ChatGPT/Perplexity.

## Architecture
- **Frontend**: React + Tailwind CSS + Shadcn UI (port 3000)
- **Backend**: FastAPI + Motor (async MongoDB) (port 8001)
- **Database**: MongoDB (local)
- **No external AI APIs** - uses Wikipedia API + ddgs library

## Core Features

### Implemented (Complete)
1. **Search & Summarization Engine** - Wikipedia API for primary summaries + DuckDuckGo (ddgs) for supplementary sources
   - Query-aware text cleaning to fix DDG HTML tag stripping concatenation
   - Pronunciation guide removal from Wikipedia extracts
   - Sentence quality scoring to filter noise
   - Secondary wiki lookup using DDG result titles for better coverage
2. **Math Engine** - SymPy-based solver for equations, derivatives, integrals, limits, y/x-intercepts, factoring, domain finding, systems of equations
3. **Slang Translator** - 130+ slang/abbreviation mappings (Gen-Z + internet slang)
4. **Query Classifier** - Distinguishes math, search, greeting, identity queries
5. **Session Management** - Full CRUD for chat sessions with MongoDB persistence
6. **Minimalist UI** - Navy blue dark theme, Perplexity-like layout with source cards
7. **Universal Logo Component** - ShurikenLogo.js with BASE64 placeholder
8. **Clipboard Copy** - With fallback for environments without clipboard API

### API Endpoints
- `POST /api/chat` - Send message and get response
- `POST /api/sessions` - Create session
- `GET /api/sessions` - List sessions
- `GET /api/sessions/{id}` - Get session with messages
- `DELETE /api/sessions/{id}` - Delete session

### DB Schema
- **sessions**: `{id, title, created_at, updated_at}`
- **messages**: `{id, session_id, role, content, type, sources, math_steps, thinking, timestamp}`

## Testing Status
- Backend: 25/25 tests passing (iteration_1.json)
- Frontend: All UI flows working
- Test file: `/app/backend/tests/test_shuriken_api.py`

## Backlog
- **P2**: Expand advanced math (matrix operations, more complex equations)
- **P2**: Instruct user on BASE64 logo placement in ShurikenLogo.js
