from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from google.adk import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.memory import InMemoryMemoryService
from agent import github_card_agent
import os

app = FastAPI()

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files for cards
os.makedirs("static/cards", exist_ok=True)
app.mount("/card", StaticFiles(directory="static/cards"), name="cards")

# ADK Services and Runner
session_service = InMemorySessionService()
memory_service = InMemoryMemoryService()
runner = Runner(
    app_name="GitHubCardGenerator",
    agent=github_card_agent,
    session_service=session_service,
    memory_service=memory_service
)

class GenerateRequest(BaseModel):
    username: str

@app.post("/generate")
async def generate_card(request: GenerateRequest):
    try:
        session_id = request.username
        
        # Run the agent and wait for completion
        # Runner.run returns an async iterator of events
        final_message = ""
        async for event in runner.run(
            input=f"Generate a dev card for {request.username}",
            session_id=session_id
        ):
            # We can log events or handle streaming here if needed
            # For now we just wait for the final response
            if hasattr(event, 'text') and event.text:
                final_message = event.text
        
        # The agent should have called the tools, so the file should exist.
        card_url = f"/card/{request.username}.html"
        static_path = os.path.join("static", "cards", f"{request.username}.html")
        
        html_content = ""
        if os.path.exists(static_path):
            with open(static_path, "r", encoding="utf-8") as f:
                html_content = f.read()
        
        return {
            "status": "success",
            "card_url": card_url,
            "html": html_content,
            "message": final_message
        }
    except Exception as e:
        print(f"Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
