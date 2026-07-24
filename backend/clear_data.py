
from app.database.database import SessionLocal
from app.models.activity_model import ActivityLog
from app.models.recommendation_model import Recommendation
from app.models.user_model import Notification, UserProfile

db = SessionLocal()
try:
    # Delete all data from all tables
    db.query(ActivityLog).delete()
    db.query(Recommendation).delete()
    db.query(Notification).delete()
    db.query(UserProfile).delete()
    db.commit()
    print("All data cleared successfully!")
except Exception as e:
    print(f"Error clearing data: {e}")
    db.rollback()
finally:
    db.close()
