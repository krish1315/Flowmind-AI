from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from authlib.integrations.starlette_client import OAuth
from urllib.parse import urlencode, urlparse, parse_qs
import requests
import json
from datetime import datetime, timezone

from app.config import (
    GOOGLE_CLIENT_ID,
    GOOGLE_CLIENT_SECRET,
    GOOGLE_REDIRECT_URI
)
from app.database.database import SessionLocal
from app.models.user_model import UserProfile

router = APIRouter()

oauth = OAuth()

oauth.register(
    name="google",
    client_id=GOOGLE_CLIENT_ID,
    client_secret=GOOGLE_CLIENT_SECRET,
    server_metadata_url=(
        "https://accounts.google.com/"
        ".well-known/openid-configuration"
    ),
    client_kwargs={
        "scope": (
            "openid email profile "
            "https://mail.google.com/ "
            "https://www.googleapis.com/auth/drive.file "
            "https://www.googleapis.com/auth/calendar"
        ),
    }
)


@router.get("/login")
async def login(request: Request):
    print("Session before redirect:", request.session)
    return await oauth.google.authorize_redirect(
        request,
        GOOGLE_REDIRECT_URI,
        access_type="offline",
        prompt="consent"
    )


@router.get("/callback")
async def auth_callback(request: Request):
    print("=== Auth callback hit ===")
    print("Session in callback:", request.session)
    query_params = dict(request.query_params)
    print("Query params:", query_params)
    
    try:
        # Exchange code for tokens manually (bypasses state check)
        code = query_params.get("code")
        if not code:
            raise Exception("No authorization code found")

        token_url = "https://oauth2.googleapis.com/token"
        
        token_data = {
            "code": code,
            "client_id": GOOGLE_CLIENT_ID,
            "client_secret": GOOGLE_CLIENT_SECRET,
            "redirect_uri": GOOGLE_REDIRECT_URI,
            "grant_type": "authorization_code"
        }
        
        print("Exchanging code for tokens...")
        response = requests.post(token_url, data=token_data)
        response.raise_for_status()
        token_response = response.json()
        print("Got token response:", list(token_response.keys()))
        
        # Get user info using the access token
        user_info_url = "https://www.googleapis.com/oauth2/v2/userinfo"
        headers = {
            "Authorization": f"Bearer {token_response['access_token']}"
        }
        
        user_response = requests.get(user_info_url, headers=headers)
        user_response.raise_for_status()
        user_info = user_response.json()
        print("User info:", user_info)

        # =========================
        # SAVE USER AND TOKENS TO DATABASE
        # =========================
        db = SessionLocal()
        try:
            user_email = user_info["email"]
            
            # Check if user exists
            existing_user = db.query(UserProfile).filter(
                UserProfile.user_email == user_email
            ).first()
            
            if existing_user:
                # Update tokens and login timestamp
                existing_user.access_token = token_response.get("access_token")
                if token_response.get("refresh_token"):
                    existing_user.refresh_token = token_response.get("refresh_token")
                existing_user.login_timestamp = datetime.now(timezone.utc)
            else:
                # Create new user
                new_user = UserProfile(
                    user_email=user_email,
                    access_token=token_response.get("access_token"),
                    refresh_token=token_response.get("refresh_token", ""),
                    login_timestamp=datetime.now(timezone.utc)
                )
                db.add(new_user)
            
            db.commit()
        except Exception as db_error:
            db.rollback()
            print(f"DB error: {db_error}")
        finally:
            db.close()

        # Redirect to frontend with tokens as query params
        params = {
            "access_token": token_response.get("access_token"),
            "refresh_token": token_response.get("refresh_token", ""),
            "user_email": user_info["email"]
        }
        
        print("Redirect params:", params)
        frontend_url = f"http://localhost:3000?{urlencode(params)}"
        print("Redirecting to:", frontend_url)
        return RedirectResponse(url=frontend_url)
    except Exception as e:
        print("=== Auth error ===")
        print("Error type:", type(e))
        print("Error message:", str(e))
        import traceback
        print("Traceback:", traceback.format_exc())
        # For demo purposes
        return RedirectResponse(url=f"http://localhost:3000?demo=true")