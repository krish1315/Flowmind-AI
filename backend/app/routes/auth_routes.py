from fastapi import APIRouter, Request
from authlib.integrations.starlette_client import OAuth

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
        )
    }
)


@router.get("/login")
async def login(request: Request):

    return await oauth.google.authorize_redirect(
        request,
        GOOGLE_REDIRECT_URI,
        access_type="offline",
        prompt="consent"
    )


@router.get("/callback")
async def auth_callback(request: Request):

    token = await oauth.google.authorize_access_token(request)

    user_info = token.get("userinfo")

    return {
        "email": user_info["email"],
        "name": user_info["name"],
        "access_token": token.get("access_token"),
        "refresh_token": token.get("refresh_token"),
        "full_token_response": token
    }