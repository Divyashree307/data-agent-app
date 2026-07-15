from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import os
from dotenv import load_dotenv

# Import agent functions
from agent import run_agent, get_schema

# Load environment variables from .env file
load_dotenv()

app = FastAPI(title="Conversational Data Agent API")

# Enable CORS for frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For local development, allow all
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class QueryRequest(BaseModel):
    query: str

@app.get("/api/health")
def health_check():
    # Check if database exists
    db_path = os.path.join(os.path.dirname(__file__), "data.db")
    db_exists = os.path.exists(db_path)
    
    # Check if API Keys are configured
    gemini_configured = os.getenv("GEMINI_API_KEY") is not None
    openai_configured = os.getenv("OPENAI_API_KEY") is not None
    
    return {
        "status": "healthy",
        "database_connected": db_exists,
        "mode": "LLM Agent" if (gemini_configured or openai_configured) else "Mock Agent (No API Key)",
        "gemini_api_key_configured": gemini_configured,
        "openai_api_key_configured": openai_configured
    }

@app.get("/api/db-info")
def get_db_info():
    try:
        schema = get_schema()
        return {"schema": schema}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/chat")
def chat_endpoint(request: QueryRequest):
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")
        
    try:
        agent_response = run_agent(request.query)
        return agent_response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    # Get port from environment or default to 8000
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)