"""Spoken number parser for Kannada, Hindi, and English (words + native/Latin digits)."""

import re

KANNADA_TO_ASCII = str.maketrans("೦೧೨೩೪೫೬೭೮೯", "0123456789")
DEVANAGARI_TO_ASCII = str.maketrans("०१२३४५६७८९", "0123456789")

NUMBER_WORDS: dict[str, int] = {
    # English
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20, "thirty": 30,
    "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
    # Kannada
    "ಸೊನ್ನೆ": 0, "ಒಂದು": 1, "ಒಬ್ಬ": 1, "ಎರಡು": 2, "ಇಬ್ಬರು": 2, "ಮೂರು": 3, "ಮೂವರು": 3,
    "ನಾಲ್ಕು": 4, "ನಾಲ್ವರು": 4, "ಐದು": 5, "ಐವರು": 5, "ಆರು": 6, "ಏಳು": 7, "ಎಂಟು": 8,
    "ಒಂಬತ್ತು": 9, "ಹತ್ತು": 10, "ಹನ್ನೆರಡು": 12, "ಹದಿನೈದು": 15,
    "ಇಪ್ಪತ್ತು": 20, "ಮೂವತ್ತು": 30, "ನಲವತ್ತು": 40, "ಐವತ್ತು": 50,
    "ಅರವತ್ತು": 60, "ಎಪ್ಪತ್ತು": 70, "ಎಂಬತ್ತು": 80, "ತೊಂಬತ್ತು": 90,
    "ನೂರು": 100, "ಇನ್ನೂರು": 200, "ಮುನ್ನೂರು": 300, "ನಾನ್ನೂರು": 400,
    "ಐನೂರು": 500, "ಆರುನೂರು": 600, "ಏಳುನೂರು": 700, "ಎಂಟುನೂರು": 800, "ಒಂಬೈನೂರು": 900,
    "ಸಾವಿರ": 1000,
    # Hindi
    "शून्य": 0, "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5,
    "छह": 6, "छः": 6, "सात": 7, "आठ": 8, "नौ": 9, "दस": 10,
    "बारह": 12, "पंद्रह": 15, "बीस": 20, "तीस": 30, "चालीस": 40, "पचास": 50,
    "साठ": 60, "सत्तर": 70, "अस्सी": 80, "नब्बे": 90,
    "सौ": 100, "हजार": 1000, "हज़ार": 1000,
}

HUNDRED_MARKERS = {"hundred", "ನೂರು", "ಸೌ", "सौ"}
THOUSAND_MARKERS = {"thousand", "ಸಾವಿರ", "हजार", "हज़ार"}


def normalize_digits(text: str) -> str:
    return text.translate(KANNADA_TO_ASCII).translate(DEVANAGARI_TO_ASCII)


def extract_numbers(text: str) -> list[int]:
    """Extract numeric quantities from Kannada, Hindi, or English speech transcripts."""
    cleaned = normalize_digits(text).lower()
    tokens = re.findall(r"[^\s,.;:!?₹/]+", cleaned)
    numbers: list[int] = []

    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok.isdigit():
            val = int(tok)
            if i + 1 < len(tokens) and tokens[i + 1] in HUNDRED_MARKERS:
                val *= 100
                i += 1
            elif i + 1 < len(tokens) and tokens[i + 1] in THOUSAND_MARKERS:
                val *= 1000
                i += 1
            numbers.append(val)
        elif tok in NUMBER_WORDS:
            val = NUMBER_WORDS[tok]
            if i + 1 < len(tokens) and tokens[i + 1] in HUNDRED_MARKERS and val < 100:
                val *= 100
                i += 1
            elif i + 1 < len(tokens) and tokens[i + 1] in THOUSAND_MARKERS and val < 100:
                val *= 1000
                i += 1
            numbers.append(val)
        i += 1

    return numbers


def parse_spoken_number(text: str) -> int | None:
    nums = extract_numbers(text)
    return nums[0] if nums else None
