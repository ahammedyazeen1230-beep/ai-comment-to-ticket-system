from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import engine, Base
from routes import comments, tickets, analyze, settings, auth

# Create all tables on startup
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AI Ticketing System",
    description="Backend API for AI-powered comment-to-ticket support management",
    version="1.0.0",
    debug=True,
)

# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500", "http://localhost:5500"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routes ────────────────────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(comments.router)
app.include_router(tickets.router)
app.include_router(settings.router)
app.include_router(analyze.router)


@app.get("/")
def root():
    return {"message": "AI Ticketing API is running"}


@app.get("/health")
def health():
    return {"status": "ok"}