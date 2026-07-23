
from app.database.database import engine, Base
from app.models.activity_model import ActivityLog
from app.models.user_model import Notification
from app.models.recommendation_model import Recommendation

print("Dropping existing tables...")
Base.metadata.drop_all(bind=engine, tables=[
    ActivityLog.__table__,
    Notification.__table__,
    Recommendation.__table__
])

print("Recreating tables with updated schema...")
Base.metadata.create_all(bind=engine)

print("Database schema updated successfully!")
