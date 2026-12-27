import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.concurrency import run_in_threadpool

from agents.app.speech import transcribe
from backend.app.core.security import get_current_user
from backend.app.db.models.users import User

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/voice",
    tags=["Voice"],
)

MAX_AUDIO_BYTES = 10 * 1024 * 1024  # Groq's limit is 25 MB; a turn is far less.

# Content type the browser recorded in -> file extension Whisper expects.
EXTENSIONS = {
    "audio/webm": "webm",
    "audio/ogg": "ogg",
    "audio/mp4": "mp4",
    "audio/mpeg": "mp3",
    "audio/wav": "wav",
    "audio/x-wav": "wav",
}


@router.post("/transcribe", status_code=status.HTTP_200_OK)
async def transcribe_audio(
    request: Request,
    current_user: User = Depends(get_current_user),
):
    """Turn one recorded patient utterance (the raw audio as the request
    body) into text. The text is then sent as a normal chat message."""
    content_type = request.headers.get("content-type", "").split(";")[0].strip()
    extension = EXTENSIONS.get(content_type)
    if extension is None:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Unsupported audio format",
        )

    audio = await request.body()
    if len(audio) > MAX_AUDIO_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Recording is too long",
        )
    if len(audio) < 1000:
        return {"text": ""}

    try:
        text = await run_in_threadpool(transcribe, audio, f"speech.{extension}")
    except Exception:
        logger.exception("Transcription failed for user %s", current_user.id)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Could not understand the recording. Please try again.",
        )

    return {"text": text}
