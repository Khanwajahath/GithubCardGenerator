from mcp.server.fastmcp import FastMCP
import requests
import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

mcp = FastMCP("GitHub Card Generator Tools")

@mcp.tool()
def scrape_github(username: str) -> dict:
    """Scrape GitHub user profile and top repositories."""
    user_url = f"https://api.github.com/users/{username}"
    repos_url = f"https://api.github.com/users/{username}/repos?sort=stars&per_page=100"
    
    headers = {
        "Accept": "application/vnd.github.v3+json"
    }
    
    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"token {token}"
    
    user_resp = requests.get(user_url, headers=headers)
    if user_resp.status_code != 200:
        return {"error": f"User {username} not found"}
    
    user_data = user_resp.json()
    
    repos_resp = requests.get(repos_url, headers=headers)
    repos_data = repos_resp.json() if repos_resp.status_code == 200 else []
    
    # Sort repos by stars and take top 6
    top_repos = sorted(repos_data, key=lambda x: x.get("stargazers_count", 0), reverse=True)[:6]
    
    # Aggregate languages
    languages = {}
    for repo in repos_data:
        lang = repo.get("language")
        if lang:
            languages[lang] = languages.get(lang, 0) + 1
    
    sorted_langs = sorted(languages.items(), key=lambda x: x[1], reverse=True)
    top_languages = [lang for lang, count in sorted_langs[:5]]
    
    return {
        "name": user_data.get("name"),
        "bio": user_data.get("bio"),
        "location": user_data.get("location"),
        "avatar_url": user_data.get("avatar_url"),
        "public_repos": user_data.get("public_repos"),
        "followers": user_data.get("followers"),
        "top_repos": [
            {
                "name": r.get("name"),
                "stars": r.get("stargazers_count"),
                "language": r.get("language"),
                "description": r.get("description")
            } for r in top_repos
        ],
        "top_languages": top_languages
    }

@mcp.tool()
def analyze_profile(github_data: dict) -> dict:
    """Analyze GitHub data using Gemini to determine developer vibe and theme."""
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        return {"error": "GOOGLE_API_KEY not set"}
    
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-1.5-flash") # Using 1.5-flash as default
    
    prompt = f"""
    Analyze this GitHub profile data and return a JSON object with:
    - developer_vibe: A 1-sentence personality description.
    - top_skills: A list of exactly 3 skills based on their repos and languages.
    - fun_fact: Something clever or funny inferred from their repos or bio.
    - card_theme: One of ["hacker", "builder", "researcher", "designer", "open-source-hero"].
    
    Data:
    {github_data}
    
    Return ONLY the JSON.
    """
    
    try:
        response = model.generate_content(prompt)
        # Basic JSON extraction from response text
        import json
        text = response.text
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0].strip()
        elif "```" in text:
            text = text.split("```")[1].split("```")[0].strip()
        
        return json.loads(text)
    except Exception as e:
        print(f"Gemini error: {e}")
        return {
            "developer_vibe": "A mysterious developer wandering the digital realms.",
            "top_skills": ["Coding", "Git", "Exploration"],
            "fun_fact": "This developer's code is so clean it sparkles.",
            "card_theme": "hacker",
            "error": str(e)
        }

@mcp.tool()
def generate_card_html(username: str, github_data: dict, analysis: dict) -> str:
    """Generate a self-contained HTML string for the dev card."""
    theme = analysis.get("card_theme", "hacker")
    
    themes = {
        "hacker": {"bg": "#0d1117", "text": "#58a6ff", "accent": "#238636", "border": "#30363d"},
        "builder": {"bg": "#f6f8fa", "text": "#24292f", "accent": "#0969da", "border": "#d0d7de"},
        "researcher": {"bg": "#ffffff", "text": "#1a1a1a", "accent": "#6e40aa", "border": "#e1e4e8"},
        "designer": {"bg": "#fff5f5", "text": "#d73a49", "accent": "#f9826c", "border": "#ffcccb"},
        "open-source-hero": {"bg": "#f0f9ff", "text": "#0366d6", "accent": "#28a745", "border": "#c8e1ff"}
    }
    
    colors = themes.get(theme, themes["hacker"])
    
    skills_badges = "".join([f'<span class="badge" style="background: {colors["accent"]}; color: white; padding: 4px 8px; border-radius: 12px; margin-right: 5px; font-size: 12px;">{s}</span>' for s in analysis.get("top_skills", [])])
    
    repos_html = "".join([
        f'<div class="repo" style="border: 1px solid {colors["border"]}; padding: 10px; margin-top: 10px; border-radius: 6px;">'
        f'<div style="font-weight: bold;">{r["name"]} <span style="font-weight: normal; font-size: 12px;">⭐ {r["stars"]}</span></div>'
        f'<div style="font-size: 12px; color: #666;">{r["description"] or "No description"}</div>'
        f'<div style="font-size: 12px; margin-top: 5px;"><b>{r["language"] or ""}</b></div>'
        f'</div>'
        for r in github_data.get("top_repos", [])[:3]
    ])
    
    html = f"""
    <div class="dev-card" style="background: {colors["bg"]}; color: {colors["text"]}; border: 2px solid {colors["border"]}; padding: 20px; border-radius: 12px; max-width: 400px; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif;">
        <div style="display: flex; align-items: center; margin-bottom: 20px;">
            <img src="{github_data.get("avatar_url")}" style="width: 80px; height: 80px; border-radius: 50%; border: 2px solid {colors["accent"]}; margin-right: 15px;">
            <div>
                <h2 style="margin: 0;">{github_data.get("name") or username}</h2>
                <div style="font-size: 14px; opacity: 0.8;">@{username}</div>
            </div>
        </div>
        <p style="font-style: italic; margin-bottom: 15px;">"{analysis.get("developer_vibe")}"</p>
        <div style="margin-bottom: 15px;">{skills_badges}</div>
        <div style="display: flex; gap: 20px; margin-bottom: 20px; font-size: 14px;">
            <span><b>{github_data.get("public_repos")}</b> Repos</span>
            <span><b>{github_data.get("followers")}</b> Followers</span>
        </div>
        <h3 style="border-bottom: 1px solid {colors["border"]}; padding-bottom: 5px; font-size: 16px;">Top Repositories</h3>
        {repos_html}
        <div style="margin-top: 20px; font-size: 11px; text-align: right; opacity: 0.6;">
            Fun Fact: {analysis.get("fun_fact")}
        </div>
    </div>
    """
    return html

@mcp.tool()
def save_card(username: str, html: str) -> str:
    """Save the generated card HTML to the static directory."""
    # Use an environment variable or default to a relative path
    static_base = os.getenv("STATIC_DIR", os.path.join(os.path.dirname(__file__), "static"))
    static_dir = os.path.join(static_base, "cards")
    os.makedirs(static_dir, exist_ok=True)
    
    file_path = os.path.join(static_dir, f"{username}.html")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(html)
    
    return f"/card/{username}.html"

if __name__ == "__main__":
    mcp.run()
