"""Voice intent parsing endpoint (stores only metadata, never raw audio)."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.deps import get_optional_user
from app.db.session import get_db
from app.models.operations import VoiceSession
from app.models.user import User
from app.services.voice_intent import parse_voice_intent
from app.services.voice_numbers import parse_spoken_number

router = APIRouter(prefix="/voice", tags=["voice"])


class VoiceIntentIn(BaseModel):
    text: str = Field(..., min_length=1, max_length=500)
    lang: str = "kn"
    context: str = "post_job"


@router.post("/parse-intent")
async def parse_intent_endpoint(
    payload: VoiceIntentIn,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict:
    result = await parse_voice_intent(payload.text, lang=payload.lang, context=payload.context)
    db.add(
        VoiceSession(
            user_id=user.id if user else None,
            lang=payload.lang,
            context_screen=payload.context,
            transcript_len=len(payload.text),
            confidence=result["confidence"],
            parsed_intent=result["fields"],
        )
    )
    db.commit()
    return result


@router.post("/parse-number")
def parse_number_endpoint(payload: VoiceIntentIn) -> dict:
    val = parse_spoken_number(payload.text)
    return {"value": val, "text": payload.text, "lang": payload.lang}
