# Voice-First Design (`useVoice`, `VoiceService`, Intent & Number Parsers)

## Frontend Architecture (`frontend/src/voice/`)
- **`VoiceService` interface:** Abstracts browser STT (`SpeechRecognition`) and TTS (`speechSynthesis`) for `kn-IN`, `hi-IN`, and `en-IN`. Swapping to a server-side provider (Bhashini / AI4Bharat, Google Cloud Speech, Azure) requires implementing `VoiceService` in `VoiceService.ts` and toggling `NEXT_PUBLIC_VOICE_PROVIDER=server`.
- **`useVoice()` hook:** Manages listening state, auto-read on screen load (default ON in low-literacy mode), repeat, and voice command routing via `commands.json`.
- **Fallback & Low-Confidence Handling:**
  - If microphone permission is denied or STT is unsupported, the app speaks a calm fallback message and keeps every flow 100% operable by large icon taps.
  - If transcript confidence < 0.45, the app asks *"Did you say...?"* with green-tick / red-cross confirmation.
  - **Tulu Note:** Browser speech engines do not natively support Tulu (`tcy`); Settings explicitly displays a note that Kannada voice (`kn-IN`) is used as fallback.

## Backend Voice Parsers (`backend/app/services/`)
- **Number Parser (`voice_numbers.py`):** Converts Kannada (`ಐದು`, `ಆರು ನೂರು`, `೬೦೦`), Hindi (`पाँच`, `छह सौ`, `५`), and English (`five`, `six hundred`) words and native digits into integers.
- **Intent Parser (`voice_intent.py`):** Extracts `crop_code`, `task_code`, `workers_needed`, `start_date`, and `wage_amount` using multilingual keyword dictionaries by default (zero API keys), with optional `LLM_PROVIDER` behind env flags.
- **Privacy:** `VoiceSession` logs only transcript length, confidence, and structured fields—**raw audio is never recorded or stored**.
