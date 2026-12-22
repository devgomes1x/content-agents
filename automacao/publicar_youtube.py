import os
from pathlib import Path
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def get_service():
    secrets = os.getenv("YOUTUBE_CLIENT_SECRETS_FILE", "client_secret.json")
    token_file = os.getenv("YOUTUBE_TOKEN_FILE", "youtube_token.json")
    creds = None
    if Path(token_file).exists():
        creds = Credentials.from_authorized_user_file(token_file, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(secrets, SCOPES)
            creds = flow.run_local_server(port=0)
        Path(token_file).write_text(creds.to_json(), encoding="utf-8")
    return build("youtube", "v3", credentials=creds)


def publicar(video_path, titulo, descricao, tags=None, privacy=None, category_id=None):
    youtube = get_service()
    body = {
        "snippet": {
            "title": titulo[:100],
            "description": descricao,
            "tags": tags or [],
            "categoryId": category_id or os.getenv("YOUTUBE_CATEGORY_ID", "25"),
            "defaultLanguage": "pt-BR",
            "defaultAudioLanguage": "pt-BR",
        },
        "status": {
            "privacyStatus": privacy or os.getenv("YOUTUBE_PRIVACY", "private"),
            "selfDeclaredMadeForKids": False,
        },
    }
    media = MediaFileUpload(video_path, chunksize=-1, resumable=True, mimetype="video/mp4")
    req = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        status, resp = req.next_chunk()
        if status:
            print(f"Upload YouTube: {int(status.progress()*100)}%")
    video_id = resp["id"]
    url = f"https://www.youtube.com/watch?v={video_id}"
    print("YouTube publicado:", url)
    return {"platform": "youtube", "id": video_id, "url": url}
