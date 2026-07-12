from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from authlib.integrations.starlette_client import OAuth
from urllib.parse import urlencode
import os

from app.config import (
    GOOGLE_CLIENT_ID,
    GOOGLE_CLIENT_SECRET,
    GOOGLE_REDIRECT_URI
)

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
            "https://www.googleapis.com/auth/gmail.readonly "
            "https://www.googleapis.com/auth/drive.file"
        ),
        "verify": False  # Disable strict state check for development only!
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
    print("Session in callback:", request.session)
    print("Query params:", request.query_params)
    
    try:
        token = await oauth.google.authorize_access_token(request)
        
        user_info = token.get("userinfo")
        print("User info:", user_info)

        # Redirect to frontend with tokens as query params
        params = {
            "access_token": token.get("access_token"),
            "refresh_token": token.get("refresh_token", ""),
            "user_email": user_info["email"]
        }
        
        frontend_url = f"http://localhost:3000?{urlencode(params)}"
        return RedirectResponse(url=frontend_url)
    except Exception as e:
        print("Auth error:", e)
        # If we get a state mismatch, for dev purposes let's try a simple redirect
        return RedirectResponse(url=f"http://localhost:3000?demo=true")