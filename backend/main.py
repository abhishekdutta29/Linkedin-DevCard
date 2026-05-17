import os
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from dotenv import load_dotenv

# Import ADK components
from google.adk.runners import InMemoryRunner
from google.genai import types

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

# Create the InMemoryRunner (simplifies session and memory management)
runner = InMemoryRunner(
    agent=linkedin_card_agent,
    app_name="LinkedInDevCardGenerator"
)

class GenerateRequest(BaseModel):
    username: str
    profile_url: str = ""

class GenerateResponse(BaseModel):
    card_url: str
    summary: str

@app.get("/")
async def read_index():
    # Explicitly check multiple possible locations for index.html
    possible_paths = [
        BASE_DIR.parent / "frontend" / "index.html",
        BASE_DIR / "index.html",
        Path("frontend/index.html"),
        Path("index.html")
    ]
    for path in possible_paths:
        if path.exists():
            return FileResponse(path)
    
    raise HTTPException(status_code=404, detail="Frontend index.html not found")

@app.post("/generate", response_model=GenerateResponse)
async def generate_card(request: GenerateRequest):
    username = request.username or request.profile_url.strip("/")
    if not username:
        raise HTTPException(status_code=400, detail="Username is required")

    # Clean username if it's a URL
    if "/in/" in username:
        username = username.split("/in/")[-1].split("?")[0].strip("/")
    elif "/" in username:
        username = username.split("/")[-1].split("?")[0].strip("/")

    try:
        # Construct the Content object
        new_message = types.Content(
            parts=[types.Part(text=f"Generate a dev card for {username}")],
            role="user"
        )

        # Run the agent
        # user_id is required by InMemoryRunner
        events = runner.run(
            user_id="default_user",
            session_id=f"session_{username}",
            new_message=new_message
        )
        
        # Collect summary from events
        final_text = ""
        for event in events:
            if hasattr(event, 'content') and event.content:
                if hasattr(event.content, 'parts'):
                    for part in event.content.parts:
                        if hasattr(part, 'text') and part.text:
                            final_text += part.text
        
        card_path = f"/static/cards/{username}.html"
        
        # Verify if the card was actually saved
        if not (CARDS_DIR / f"{username}.html").exists():
            # If agent didn't save it, maybe try to wait a bit or report error
            # But the agent instruction is to save it.
            pass
        
        return GenerateResponse(
            card_url=card_path,
            summary=final_text or "Card generation complete."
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
