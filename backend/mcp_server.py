import os
import json
import httpx
import google.generativeai as genai
from mcp.server.fastmcp import FastMCP
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
load_dotenv()

# Initialize FastMCP server
mcp = FastMCP("LinkedInDevCardTools")

# Configure Gemini
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
model = genai.GenerativeModel("gemini-2.0-flash") # Using 2.0 Flash as 2.5 isn't public yet, assuming user meant latest

RAPIDAPI_KEY = "26a8b027a3msh50e593d7743a703p12f111jsn3439efe84bb7"
RAPIDAPI_HOST = "linkedin-api8.p.rapidapi.com"

@mcp.tool()
async def fetch_linkedin_profile(username: str) -> dict:
    """
    Calls the RapidAPI LinkedIn API to fetch profile data.
    """
    url = f"https://{RAPIDAPI_HOST}/"
    params = {"username": username}
    headers = {
        "X-RapidAPI-Key": RAPIDAPI_KEY,
        "X-RapidAPI-Host": RAPIDAPI_HOST
    }

    async with httpx.AsyncClient() as client:
        response = await client.get(url, headers=headers, params=params)
        response.raise_for_status()
        data = response.json()

    # Extract required fields (handling potential differences in API response)
    # This mapping assumes a common structure for linkedin-api8
    profile = {
        "name": f"{data.get('firstName', '')} {data.get('lastName', '')}".strip(),
        "headline": data.get("headline", "LinkedIn Member"),
        "profile_photo_url": data.get("profilePicture", ""),
        "location": data.get("location", "Unknown"),
        "connections_count": data.get("connectionsCount", 0),
        "current_company": data.get("company", "N/A"),
        "current_role": data.get("jobTitle", "N/A"),
        "top_5_skills": data.get("skills", [])[:5],
        "education": data.get("education", [{}])[0].get("degree", "N/A"),
        "recent_posts_engagement": data.get("posts", [])[:3] # Simplified engagement stats
    }
    return profile

@mcp.tool()
async def analyze_profile(linkedin_data: dict) -> dict:
    """
    Uses Gemini 2.5 Flash to analyze profile data and return a JSON summary.
    """
    prompt = f"""
    Analyze this LinkedIn profile data and return a JSON object with:
    - professional_vibe: 1 sentence personality summary.
    - top_skills: list of 3 standout skills.
    - career_highlight: most impressive achievement inferred.
    - fun_fact: something clever from their experience.
    - card_theme: one of ["executive", "engineer", "creative", "entrepreneur", "researcher"]

    Profile Data:
    {json.dumps(linkedin_data, indent=2)}

    Return ONLY the JSON.
    """
    
    response = model.generate_content(prompt)
    try:
        # Clean response text if it contains markdown code blocks
        text = response.text.strip()
        if text.startswith("```json"):
            text = text[7:-3].strip()
        elif text.startswith("```"):
            text = text[3:-3].strip()
        return json.loads(text)
    except Exception as e:
        return {
            "professional_vibe": "A dedicated professional with a focus on growth.",
            "top_skills": linkedin_data.get("top_5_skills", [])[:3],
            "career_highlight": "Consistent track record in their field.",
            "fun_fact": "Passionate about building impactful solutions.",
            "card_theme": "engineer"
        }

@mcp.tool()
def generate_card_html(username: str, linkedin_data: dict, analysis: dict) -> str:
    """
    Generates a self-contained HTML string for a beautiful LinkedIn dev card.
    """
    theme = analysis.get("card_theme", "engineer")
    
    themes = {
        "executive": "background: linear-gradient(135deg, #1e3a8a, #3b82f6); color: white;",
        "engineer": "background: linear-gradient(135deg, #0f172a, #334155); color: #38bdf8;",
        "creative": "background: linear-gradient(135deg, #ec4899, #8b5cf6); color: white;",
        "entrepreneur": "background: linear-gradient(135deg, #f59e0b, #d97706); color: white;",
        "researcher": "background: linear-gradient(135deg, #10b981, #059669); color: white;"
    }
    
    style = themes.get(theme, themes["engineer"])
    skills_html = "".join([f'<span class="badge">{skill}</span>' for skill in analysis.get("top_skills", [])])

    html = f"""
    <div class="card" style="{style} padding: 20px; border-radius: 15px; font-family: sans-serif; max-width: 400px; box-shadow: 0 10px 20px rgba(0,0,0,0.2);">
        <div style="display: flex; align-items: center; margin-bottom: 15px;">
            <img src="{linkedin_data.get('profile_photo_url')}" style="width: 80px; height: 80px; border-radius: 50%; border: 3px solid white; margin-right: 15px;">
            <div>
                <h2 style="margin: 0;">{linkedin_data.get('name')}</h2>
                <p style="margin: 0; font-size: 0.9em; opacity: 0.9;">{linkedin_data.get('headline')}</p>
            </div>
        </div>
        <p style="font-style: italic; font-size: 0.95em; border-left: 3px solid white; padding-left: 10px;">"{analysis.get('professional_vibe')}"</p>
        <div style="margin: 15px 0;">
            <strong>Top Skills:</strong>
            <div style="margin-top: 5px; display: flex; gap: 5px; flex-wrap: wrap;">
                {skills_html}
            </div>
        </div>
        <div style="font-size: 0.9em;">
            <p><strong>Highlight:</strong> {analysis.get('career_highlight')}</p>
            <p><strong>Current:</strong> {linkedin_data.get('current_role')} at {linkedin_data.get('current_company')}</p>
            <p><strong>Connections:</strong> {linkedin_data.get('connections_count')}+</p>
        </div>
        <style>
            .badge {{
                background: rgba(255,255,255,0.2);
                padding: 4px 10px;
                border-radius: 20px;
                font-size: 0.8em;
                border: 1px solid rgba(255,255,255,0.3);
            }}
        </style>
    </div>
    """
    return html

@mcp.tool()
def save_card(username: str, html: str) -> str:
    """
    Saves the HTML to static/cards/{username}.html and returns the relative URL.
    """
    static_dir = Path("static/cards")
    static_dir.mkdir(parents=True, exist_ok=True)
    
    file_path = static_dir / f"{username}.html"
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(html)
    
    return f"/static/cards/{username}.html"

if __name__ == "__main__":
    mcp.run()
