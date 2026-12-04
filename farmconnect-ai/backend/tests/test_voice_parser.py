"""Milestone 4 tests: Kannada/Hindi/English spoken numbers and voice intent parser."""

from datetime import date, timedelta

from fastapi.testclient import TestClient

from app.services.voice_numbers import extract_numbers, parse_spoken_number


def test_multilingual_spoken_number_parser() -> None:
    assert parse_spoken_number("ಐದು") == 5
    assert parse_spoken_number("पाँच") == 5
    assert parse_spoken_number("five") == 5
    assert parse_spoken_number("೬೦೦") == 600
    assert parse_spoken_number("ಆರು ನೂರು") == 600
    assert parse_spoken_number("छह सौ") == 600
    assert extract_numbers("5 workers for 600 rupees") == [5, 600]


def test_voice_intent_endpoint_kn_hi_en(client: TestClient) -> None:
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    # English one-shot
    en_res = client.post(
        "/voice/parse-intent",
        json={
            "text": "I need 5 people for paddy transplanting tomorrow, 600 rupees a day",
            "lang": "en",
        },
    )
    assert en_res.status_code == 200
    ef = en_res.json()["fields"]
    assert ef["crop_code"] == "paddy"
    assert ef["task_code"] == "transplanting"
    assert ef["workers_needed"] == 5
    assert ef["wage_amount"] == 600
    assert ef["start_date"] == tomorrow
    assert en_res.json()["clarifying_question"] is None

    # Kannada one-shot
    kn_res = client.post(
        "/voice/parse-intent",
        json={
            "text": "ನಾಳೆ ಭತ್ತ ನಾಟಿಗೆ ಐದು ಜನ 600 ರೂಪಾಯಿ",
            "lang": "kn",
        },
    )
    assert kn_res.status_code == 200
    kf = kn_res.json()["fields"]
    assert kf["crop_code"] == "paddy"
    assert kf["task_code"] == "transplanting"
    assert kf["workers_needed"] == 5
    assert kf["wage_amount"] == 600
    assert kf["start_date"] == tomorrow

    # Hindi partial input returns localized clarifying question
    hi_res = client.post(
        "/voice/parse-intent",
        json={
            "text": "धान रोपाई के लिए पाँच लोग",
            "lang": "hi",
        },
    )
    assert hi_res.status_code == 200
    assert hi_res.json()["fields"]["crop_code"] == "paddy"
    assert hi_res.json()["clarifying_question"] is not None
