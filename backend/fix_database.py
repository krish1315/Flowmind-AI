
from app.database.database import engine, Base
from app.models.user_model import Notification
from app.models.activity_model import ActivityLog
from app.models.recommendation_model import Recommendation

print("Dropping existing tables (to recreate with updated schema)...")
# Drop all tables (or just notifications if you want to preserve data)
Base.metadata.drop_all(bind=engine, tables=[Notification.__table__])
print("Recreating tables...")
Base.metadata.create_all(bind=engine)
print("Done! Database schema updated.")
