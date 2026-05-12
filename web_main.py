import os
import uuid
import json
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Response, Cookie, Depends, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from database import SessionLocal, UserSession
from extractor.preprocessor import process_image_in_memory
from extractor.vision_client import VisionClient
from dotenv import load_dotenv

# Security: Rate Limiting
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

# Load environment variables from .env file
load_dotenv()

# Initialize Rate Limiter (uses IP address by default)
limiter = Limiter(key_func=get_remote_address)

app = FastAPI()
# Add rate limiter exception handler
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

MAX_BYTES = 50 * 1024 * 1024  # 50MB

# Lazy singleton — initialized once on first successful call
_vision_client = None

def get_vision_client():
    """Reads env var fresh each call. Returns (client, error_msg)."""
    global _vision_client
    if _vision_client:
        return _vision_client, None

    creds = os.environ.get('GOOGLE_APPLICATION_CREDENTIALS')
    print(f"[DIAG] GOOGLE_APPLICATION_CREDENTIALS = {creds!r}")
    if not creds:
        return None, "GOOGLE_APPLICATION_CREDENTIALS is not set. Set it in your system environment and restart the server."
    if not os.path.exists(creds):
        return None, f"Credentials file not found at path: '{creds}'. Please check the path is correct."
    try:
        _vision_client = VisionClient()
        print("[DIAG] VisionClient initialized successfully.")
        return _vision_client, None
    except Exception as e:
        return None, f"VisionClient init failed: {e}"

os.makedirs("frontend/dist/assets", exist_ok=True)
if not os.path.exists("frontend/dist/index.html"):
    with open("frontend/dist/index.html", "w") as f:
        f.write("<html><body>Building frontend...</body></html>")

if os.path.exists("frontend/dist/assets"):
    app.mount("/assets", StaticFiles(directory="frontend/dist/assets"), name="assets")

from fastapi import Request

@app.get("/")
@limiter.limit("30/minute") # Max 30 requests per minute per IP
def read_root(request: Request, response: Response, session_id: str | None = Cookie(default=None), db: Session = Depends(get_db)):
    if not session_id:
        session_id = str(uuid.uuid4())
        new_session = UserSession(session_id=session_id, bytes_used=0)
        db.add(new_session)
        db.commit()
    response.set_cookie(
        key="session_id",
        value=session_id,
        httponly=False,
        secure=False,
        samesite="lax"
    )
    return FileResponse("frontend/dist/index.html")

@app.websocket("/ws/upload")
async def websocket_upload(
    websocket: WebSocket,
    session_id: str | None = Query(default=None),
    db: Session = Depends(get_db)
):
    await websocket.accept()

    # Session handling
    if not session_id:
        session_id = str(uuid.uuid4())
        user_session = UserSession(session_id=session_id, bytes_used=0)
        db.add(user_session)
        db.commit()
    else:
        user_session = db.query(UserSession).filter(UserSession.session_id == session_id).first()
        if not user_session:
            user_session = UserSession(session_id=session_id, bytes_used=0)
            db.add(user_session)
            db.commit()

    # Lazy Vision client check — happens per connection, not at startup
    vision_client, init_error = get_vision_client()
    if not vision_client:
        await websocket.send_json({"error": f"Server config error: {init_error}"})
        await websocket.close()
        return

    try:
        while True:
            data_str = await websocket.receive_text()
            metadata = json.loads(data_str)
            files_count = metadata.get("file_count", 0)
            total_size = metadata.get("total_size", 0)

            if user_session.bytes_used + total_size > MAX_BYTES:
                remaining = (MAX_BYTES - user_session.bytes_used) / 1024 / 1024
                await websocket.send_json({"error": f"Session quota exceeded. Remaining: {remaining:.2f} MB"})
                continue

            await websocket.send_json({"status": "ready", "message": "Ready to receive files"})

            results = []

            for i in range(files_count):
                file_bytes = await websocket.receive_bytes()
                file_size = len(file_bytes)

                user_session.bytes_used += file_size
                db.commit()

                await websocket.send_json({
                    "progress": True,
                    "current": i + 1,
                    "total": files_count,
                    "message": f"Processing image {i + 1} of {files_count}..."
                })

                try:
                    processed_bytes, base64_debug = process_image_in_memory(file_bytes)
                    extraction = await vision_client.extract_text(processed_bytes)

                    results.append({
                        "id": i,
                        "text": extraction.get("text"),
                        "language": extraction.get("language"),
                        "debug_image": base64_debug
                    })
                except Exception as e:
                    results.append({"id": i, "error": str(e)})

            await websocket.send_json({"complete": True, "results": results})

    except WebSocketDisconnect:
        pass
    except Exception as e:
        try:
            await websocket.close(code=1011, reason=str(e))
        except Exception:
            pass
