from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware
from fastapi.middleware.cors import CORSMiddleware
from app.routes.auth_routes import router as auth_router
from app.config import SESSION_SECRET_KEY
from app.routes.gmail_routes import router as gmail_router
from app.database.database import engine
from app.models.activity_model import ActivityLog
from app.routes.ai_routes import router as ai_router
from app.models.recommendation_model import Recommendation
from app.models.user_model import UserProfile, Notification
from app.routes.automation_routes import (
    router as automation_router
)
from app.routes.user_routes import router as user_router

app = FastAPI()

ActivityLog.metadata.create_all(bind=engine)
Recommendation.metadata.create_all(bind=engine)
UserProfile.metadata.create_all(bind=engine)
Notification.metadata.create_all(bind=engine)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],  # Frontend URLs
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET_KEY,
    same_site="lax",
    https_only=False
)

app.include_router(ai_router, prefix="/ai")
app.include_router(gmail_router, prefix="/gmail")
app.include_router(auth_router, prefix="/auth")
app.include_router(
    automation_router,
    prefix="/automation"
)
app.include_router(user_router, prefix="/user")

@app.get("/")
def home():
    return {"message": "FlowMind AI Backend Running"}