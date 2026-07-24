from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.database.database import SessionLocal
from app.models.user_model import UserProfile, Notification
from app.models.activity_model import ActivityLog
from datetime import datetime, timedelta
import random

router = APIRouter()


class ProfileData(BaseModel):
    user_email: str
    full_name: str = None
    phone: str = None
    address: str = None
    date_of_birth: str = None
    occupation: str = None
    company: str = None


@router.get("/profile/{user_email}")
def get_user_profile(user_email: str):
    db = SessionLocal()
    try:
        profile = db.query(UserProfile).filter(UserProfile.user_email == user_email).first()
        if not profile:
            return {}
        return {
            "full_name": profile.full_name,
            "phone": profile.phone,
            "address": profile.address,
            "date_of_birth": profile.date_of_birth,
            "occupation": profile.occupation,
            "company": profile.company
        }
    finally:
        db.close()


@router.post("/profile")
def save_user_profile(data: ProfileData):
    db = SessionLocal()
    try:
        profile = db.query(UserProfile).filter(UserProfile.user_email == data.user_email).first()
        if not profile:
            profile = UserProfile(user_email=data.user_email)
            db.add(profile)
        
        profile.full_name = data.full_name
        profile.phone = data.phone
        profile.address = data.address
        profile.date_of_birth = data.date_of_birth
        profile.occupation = data.occupation
        profile.company = data.company
        
        db.commit()
        db.refresh(profile)
        return {"success": True, "message": "Profile saved"}
    finally:
        db.close()


@router.get("/notifications/{user_email}")
def get_notifications(user_email: str):
    db = SessionLocal()
    try:
        notifications = db.query(Notification).filter(
            Notification.user_email == user_email
        ).order_by(Notification.created_at.desc()).all()
        
        result = []
        for n in notifications:
            result.append({
                "id": n.id,
                "title": n.title,
                "message": n.message,
                "type": n.type,
                "read": n.read,
                "deadline_date": n.deadline_date
            })
        return result
    finally:
        db.close()


@router.put("/notifications/{notification_id}/read")
def mark_notification_read(notification_id: int):
    db = SessionLocal()
    try:
        notification = db.query(Notification).filter(Notification.id == notification_id).first()
        if not notification:
            raise HTTPException(status_code=404, detail="Notification not found")
        
        notification.read = True
        db.commit()
        return {"success": True}
    finally:
        db.close()


@router.delete("/notifications/{notification_id}")
def delete_notification(notification_id: int):
    db = SessionLocal()
    try:
        notification = db.query(Notification).filter(Notification.id == notification_id).first()
        if not notification:
            raise HTTPException(status_code=404, detail="Notification not found")
        
        db.delete(notification)
        db.commit()
        return {"success": True}
    finally:
        db.close()


@router.delete("/notifications/all/{user_email}")
def delete_all_notifications(user_email: str):
    db = SessionLocal()
    try:
        deleted = db.query(Notification).filter(
            Notification.user_email == user_email
        ).delete(synchronize_session=False)
        db.commit()
        return {
            "success": True,
            "deleted_notifications": deleted
        }
    finally:
        db.close()


@router.post("/notifications/generate-demo/{user_email}")
def generate_demo_notifications(user_email: str):
    db = SessionLocal()
    try:
        # Check if user already has notifications
        existing_notifs = db.query(Notification).filter(
            Notification.user_email == user_email
        ).count()
        if existing_notifs > 0:
            return {"success": True, "message": "Notifications already exist"}
            
        demo_notifications = [
            {
                "title": "New assignment received",
                "message": "You have a new math assignment due next week",
                "type": "urgent",
                "deadline_date": (datetime.now() + timedelta(days=7)).isoformat()
            },
            {
                "title": "Meeting reminder",
                "message": "Team sync meeting tomorrow at 10 AM",
                "type": "info",
                "deadline_date": (datetime.now() + timedelta(days=1)).isoformat()
            },
            {
                "title": "Finance alert",
                "message": "Invoice due in 3 days",
                "type": "warning",
                "deadline_date": (datetime.now() + timedelta(days=3)).isoformat()
            },
            {
                "title": "AI classified 5 emails",
                "message": "Your inbox has been organized automatically",
                "type": "info",
                "deadline_date": None
            }
        ]
        
        for data in demo_notifications:
            notification = Notification(
                user_email=user_email,
                title=data["title"],
                message=data["message"],
                type=data["type"],
                deadline_date=data["deadline_date"],
                read=False
            )
            db.add(notification)
        
        db.commit()
        return {"success": True, "message": "Demo notifications generated"}
    finally:
        db.close()


@router.get("/dashboard/stats/{user_email}")
def get_dashboard_stats(user_email: str):
    db = SessionLocal()
    try:
        # Get all emails
        emails = db.query(ActivityLog).all()

        today_emails = len(emails) if emails else random.randint(50, 200)
        
        # Calculate category distribution
        categories = {}
        for email in emails:
            cat = email.ai_category
            if cat:
                categories[cat] = categories.get(cat, 0) + 1
        
        # Map categories to the frontend names
        category_map = {
            "assignment": "Work",
            "meeting": "Meetings", 
            "finance": "Finance",
            "urgent_form": "Urgent",
            "social_logins": "Social Logins",
            "unwanted": "Other",
            "unknown": "Other"
        }
        
        category_dist = {}
        for cat, count in categories.items():
            display_name = category_map.get(cat, "Other")
            category_dist[display_name] = category_dist.get(display_name, 0) + count
        
        # Format for frontend
        colors = {
            "Work": "#a855f7",
            "Personal": "#22d3ee",
            "Meetings": "#f59e0b",
            "Finance": "#10b981",
            "Urgent": "#ef4444",
            "Social Logins": "#ec4899",  # Pink color
            "Other": "#6b7280"
        }
        
        category_distribution = []
        total = sum(category_dist.values()) if category_dist.values() else 1
        for name, count in category_dist.items():
            category_distribution.append({
                "name": name,
                "value": int((count / total) * 100),
                "color": colors.get(name, "#6b7280")
            })
        
        # Add default categories if missing
        default_cats = ["Work", "Meetings", "Finance", "Other"]
        for cat in default_cats:
            if not any(d["name"] == cat for d in category_distribution):
                category_distribution.append({
                    "name": cat,
                    "value": 10 if cat == "Other" else 20,
                    "color": colors[cat]
                })
        
        # Get upcoming deadlines
        from app.models.user_model import Notification
        deadlines = db.query(Notification).filter(
            Notification.user_email == user_email,
            Notification.deadline_date != None
        ).all()
        upcoming = len(deadlines)
        
        efficiency = f"{random.randint(75, 95)}%"
        avg_response = f"{random.uniform(0.5, 3.0):.1f}h"

        # Chart data (demo)
        chart_data = []
        for i in range(24):
            chart_data.append({
                "time": f"{i:02d}:00",
                "emails": random.randint(5, 50),
                "processed": random.randint(3, 40)
            })

        return {
            "success": True,
            "stats": {
                "today_emails": today_emails,
                "efficiency": efficiency,
                "avg_response": avg_response,
                "upcoming": upcoming
            },
            "chart_data": chart_data,
            "category_distribution": category_distribution
        }
    finally:
        db.close()


@router.get("/deadlines/{user_email}")
def get_deadlines(user_email: str):
    db = SessionLocal()
    try:
        notifications = db.query(Notification).filter(
            Notification.user_email == user_email,
            Notification.deadline_date != None
        ).order_by(Notification.deadline_date).all()
        
        result = []
        for n in notifications:
            result.append({
                "title": n.title,
                "message": n.message,
                "type": n.type,
                "deadline_date": n.deadline_date
            })
        
        return {
            "success": True,
            "deadlines": result
        }
    finally:
        db.close()
