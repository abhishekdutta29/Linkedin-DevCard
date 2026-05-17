import os
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from dotenv import load_dotenv

# Import ADK components with corrected paths
from google.adk import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.memory import InMemoryMemoryService

from agent import linkedin_card_agent

load_dotenv()

# Initialize FastAPI app
app = FastAPI(title="LinkedIn Dev Card Generator API")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup directories
BASE_DIR = Path(__file__).parent
STATIC_DIR = BASE_DIR / "static"
CARDS_DIR = STATIC_DIR / "cards"
CARDS_DIR.mkdir(parents=True, exist_ok=True)

# Serve static files
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# Setup ADK services
session_service = InMemorySessionService()
memory_service = InMemoryMemoryService()

# Create the Runner bound to the agent and services
# Note: google-adk Runner requires 'app_name' if 'app' is not provided
runner = Runner(
    app_name="LinkedInDevCardGenerator",
    agent=linkedin_card_agent,
    session_service=session_service,
    memory_service=memory_service
)

class GenerateRequest(BaseModel):
    username: str

class GenerateResponse(BaseModel):
    card_url: str
    summary: str

@app.get("/")
async def read_index():
    frontend_path = BASE_DIR.parent / "frontend" / "index.html"
    if not frontend_path.exists():
        frontend_path = BASE_DIR / "index.html"
    return FileResponse(frontend_path)

@app.post("/generate", response_model=GenerateResponse)
async def generate_card(request: GenerateRequest):
    username = request.username.strip()
    if not username:
        raise HTTPException(status_code=400, detail="Username is required")

    # Clean username if it's a URL
    if "/in/" in username:
        username = username.split("/in/")[-1].split("?")[0].strip("/")
    elif "/" in username:
        username = username.split("/")[-1].split("?")[0].strip("/")

    try:
        # Run the agent with a specific session ID
        result = runner.run(
            text=f"Generate a dev card for {username}",
            session_id=f"session_{username}"
        )
        
        card_path = f"/static/cards/{username}.html"
        
        return GenerateResponse(
            card_url=card_path,
            summary=result.text if hasattr(result, 'text') else str(result)
        )
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/card/{username}")
async def get_card(username: str):
    card_file = CARDS_DIR / f"{username}.html"
    if not card_file.exists():
        raise HTTPException(status_code=404, detail="Card not found")
    return FileResponse(card_file)

@app.get("/health")
async def health_check():
    return {"status": "ok", "agent": linkedin_card_agent.name}

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8080))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
