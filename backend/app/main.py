from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from contextlib import asynccontextmanager

from app.routes.auth_routes import router as auth_router
from app.routes.calendar_routes import router as calendar_router
from app.routes.drive_routes import router as drive_router
from app.config import SESSION_SECRET_KEY
from app.routes.gmail_routes import router as gmail_router
from app.database.database import engine
from app.models.activity_model import ActivityLog
from app.routes.ai_routes import router as ai_router
from app.models.recommendation_model import Recommendation
from app.models.user_model import UserProfile, Notification
from app.models.calendar_event_model import CalendarEvent
from app.models.drive_upload_model import DriveFolder, DriveUpload
from app.routes.automation_routes import (
    router as automation_router
)
from app.routes.user_routes import router as user_router
from app.services.email_sync_service import sync_all_users_emails
from app.services.database_cleanup_service import cleanup_database
from app.services.google_calendar_service import backfill_calendar_events_all_users
from app.services.google_drive_service import retry_failed_uploads_for_user

# Create scheduler instance
scheduler = BackgroundScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start the scheduler on app startup
    scheduler.add_job(
        sync_all_users_emails,
        'interval',
        minutes=15,  # Run every 15 minutes
        id='email_sync_job',
        replace_existing=True
    )
    # Add daily cleanup job - run at 23:59 every day (end of day)
    scheduler.add_job(
        cleanup_database,
        CronTrigger(hour=23, minute=59),
        id='database_cleanup_job',
        replace_existing=True
    )
    # Daily calendar backfill: retry transient failures + catch up rows created
    # before this feature was deployed, at 00:30 (30 min after cleanup).
    scheduler.add_job(
        lambda: backfill_calendar_events_all_users(retry_failed=True),
        CronTrigger(hour=0, minute=30),
        id='calendar_backfill_job',
        replace_existing=True
    )

    # Daily drive backfill: run a user-level scan that will re-attempt drive
    # uploads when the next 15-min sync job re-fetches emails that still have
    # DriveUpload.status='failed'. We just run the explicit retry_failed counter
    # helper for observability.
    async def _daily_drive_touch():
        from app.database.database import SessionLocal
        from app.models.user_model import UserProfile
        db = SessionLocal()
        try:
            for u in db.query(UserProfile).filter(UserProfile.refresh_token.isnot(None)).all():
                try:
                    retry_failed_uploads_for_user(u.user_email)
                except Exception as exc:  # noqa: BLE001
                    print(f"[drive] daily touch failed for {u.user_email}: {exc}")
        finally:
            db.close()

    def _drive_touch_sync():
        import asyncio
        try:
            asyncio.get_event_loop()
            asyncio.ensure_future(_daily_drive_touch())
        except Exception:  # noqa: BLE001
            import asyncio as _aio
            _aio.run(_daily_drive_touch())

    scheduler.add_job(
        _drive_touch_sync,
        CronTrigger(hour=0, minute=45),
        id='drive_daily_touch_job',
        replace_existing=True
    )

    scheduler.start()
    print(
        "Background schedulers started: "
        "email sync every 15 mins, DB cleanup daily at 23:59, "
        "calendar backfill daily at 00:30, drive counter-touch at 00:45"
    )

    yield  # Application runs here

    # Shutdown scheduler on app exit
    scheduler.shutdown()
    print("Scheduler shut down")


app = FastAPI(lifespan=lifespan)

ActivityLog.metadata.create_all(bind=engine)
Recommendation.metadata.create_all(bind=engine)
UserProfile.metadata.create_all(bind=engine)
Notification.metadata.create_all(bind=engine)
CalendarEvent.metadata.create_all(bind=engine)
DriveFolder.metadata.create_all(bind=engine)
DriveUpload.metadata.create_all(bind=engine)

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
app.include_router(calendar_router, prefix="/calendar")
app.include_router(drive_router, prefix="/drive")
app.include_router(
    automation_router,
    prefix="/automation"
)
app.include_router(user_router, prefix="/user")

@app.get("/")
def home():
    return {"message": "FlowMind AI Backend Running"}
