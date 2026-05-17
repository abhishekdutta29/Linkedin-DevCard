import asyncio
import os
import json
from mcp_server import fetch_linkedin_profile, analyze_profile, generate_card_html

async def test_end_to_end():
    username = "satyanadella"
    
    print(f"--- Testing End-to-End for {username} ---")
    
    # 1. Fetch Profile
    print("\n1. Calling fetch_linkedin_profile...")
    try:
        profile_data = await fetch_linkedin_profile(username)
        print("Successfully fetched profile data.")
    except Exception as e:
        print(f"FAILED: fetch_linkedin_profile failed with error: {e}")
        return

    # 2. Analyze Profile
    print("\n2. Calling analyze_profile...")
    try:
        analysis = await analyze_profile(profile_data)
        print("Successfully analyzed profile.")
    except Exception as e:
        print(f"FAILED: analyze_profile failed with error: {e}")
        return

    # 3. Generate HTML Card
    print("\n3. Calling generate_card_html...")
    try:
        html_card = generate_card_html(username, profile_data, analysis)
        print("Successfully generated HTML card.")
    except Exception as e:
        print(f"FAILED: generate_card_html failed with error: {e}")
        return

    # 4. Print Results
    print("\n--- Results ---")
    print(f"Card Theme: {analysis.get('card_theme')}")
    print(f"Professional Vibe: {analysis.get('professional_vibe')}")

if __name__ == "__main__":
    if not os.path.exists(".env"):
        print("Warning: .env file not found. API calls will likely fail unless environment variables are set.")
    
    asyncio.run(test_end_to_end())
