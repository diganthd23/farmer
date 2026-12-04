"""Localized error codes and consistent API error response shapes."""

from typing import Any

from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse

ERROR_MESSAGES: dict[str, dict[str, str]] = {
    "INVALID_OTP": {
        "en": "The code did not match. Please try again.",
        "kn": "ಕೋಡ್ ಹೊಂದಾಣಿಕೆಯಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
        "hi": "कोड मेल नहीं खाया। कृपया फिर से प्रयास करें।",
    },
    "OTP_EXPIRED": {
        "en": "The code expired. Ask for a new code.",
        "kn": "ಕೋಡ್ ಅವಧಿ ಮುಗಿದಿದೆ. ಹೊಸ ಕೋಡ್ ಕೇಳಿ.",
        "hi": "कोड समाप्त हो गया है। नया कोड मंगाएं।",
    },
    "UNAUTHORIZED": {
        "en": "Please sign in first.",
        "kn": "ದಯವಿಟ್ಟು ಮೊದಲು ಲಾಗಿನ್ ಆಗಿ.",
        "hi": "कृपया पहले लॉग इन करें।",
    },
    "FORBIDDEN_ROLE": {
        "en": "You do not have permission for this action.",
        "kn": "ಈ ಕೆಲಸಕ್ಕೆ ನಿಮಗೆ ಅನುಮತಿ ಇಲ್ಲ.",
        "hi": "आपको इस कार्य की अनुमति नहीं है।",
    },
    "NOT_FOUND": {
        "en": "Item not found.",
        "kn": "ಮಾಹಿತಿ ಕಂಡುಬಂದಿಲ್ಲ.",
        "hi": "जानकारी नहीं मिली।",
    },
    "CONFLICT": {
        "en": "This action was already completed or conflicts with another booking.",
        "kn": "ಈ ಕೆಲಸ ಈಗಾಗಲೇ ಆಗಿದೆ ಅಥವಾ ಬೇರೆ ಬುಕಿಂಗ್‌ನೊಂದಿಗೆ ತಾಕಲಾಡುತ್ತಿದೆ.",
        "hi": "यह काम पहले ही हो चुका है या किसी दूसरी बुकिंग से टकरा रहा है।",
    },
    "RATE_LIMITED": {
        "en": "Too many tries. Please wait a minute.",
        "kn": "ಹೆಚ್ಚು ಪ್ರಯತ್ನಗಳಾಗಿವೆ. ಒಂದು ನಿಮಿಷ ಕಾಯಿರಿ.",
        "hi": "बहुत अधिक प्रयास हुए। कृपया एक मिनट प्रतीक्षा करें।",
    },
    "VALIDATION_ERROR": {
        "en": "Some details are missing or incorrect.",
        "kn": "ಕೆಲವು ಮಾಹಿತಿ ತಪ್ಪಾಗಿದೆ ಅಥವಾ ಬಾಕಿ ಇದೆ.",
        "hi": "कुछ जानकारी गलत या अधूरी है।",
    },
    "CONSENT_REQUIRED": {
        "en": "Please accept location and data consent first.",
        "kn": "ದಯವಿಟ್ಟು ಮೊದಲು ಸ್ಥಳ ಮತ್ತು ಮಾಹಿತಿ ಅನುಮತಿಯನ್ನು ಒಪ್ಪಿಕೊಳ್ಳಿ.",
        "hi": "कृपया पहले स्थान और डेटा सहमति स्वीकार करें।",
    },
}


class AppError(HTTPException):
    """Structured exception carrying an error code, HTTP status, and optional next action."""

    def __init__(
        self,
        code: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        detail_en: str | None = None,
        next_step: str | None = None,
        extra: dict[str, Any] | None = None,
    ) -> None:
        self.code = code
        self.next_step = next_step
        self.extra = extra or {}
        localized = ERROR_MESSAGES.get(
            code,
            {"en": detail_en or code, "kn": detail_en or code, "hi": detail_en or code},
        ).copy()
        if detail_en:
            localized["en"] = detail_en
        self.localized = localized
        super().__init__(status_code=status_code, detail=localized["en"])


def pick_lang(request: Request) -> str:
    lang = request.query_params.get("lang") or request.headers.get("Accept-Language", "kn")
    short = lang.split(",")[0].split("-")[0].strip().lower()
    return short if short in {"kn", "hi", "en"} else "kn"


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    lang = pick_lang(request)
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code,
                "message": exc.localized.get(lang, exc.localized["en"]),
                "messages": exc.localized,
                "next_step": exc.next_step,
                "details": exc.extra,
            }
        },
    )
