
"""Rule-based stand-in for the chat model.

LLM_MODE=mock uses these functions so the workflow runs
without an API key.

Supports:
- English and Hindi customer replies
- Confirm, cancel, reschedule and do-not-call
- Appliance and problem extraction
- Landmark extraction
- Natural-language time extraction
- Urgent safety issue detection
- LangChain RunnableLambda compatibility
"""

import re

from langchain_core.runnables import RunnableLambda


# --------------------------------------------------
# Available appointment slots
# --------------------------------------------------

SLOTS = (
    "09:00-11:00",
    "11:00-13:00",
    "14:00-16:00",
    "16:00-18:00",
)

SLOT_RANGES = {
    "09:00-11:00": (540, 660),
    "11:00-13:00": (660, 780),
    "14:00-16:00": (840, 960),
    "16:00-18:00": (960, 1080),
}


# --------------------------------------------------
# Urgent safety phrases
# --------------------------------------------------

URGENT_PHRASES = (
    "burning smell",
    "smell of burning",
    "gas smell",
    "smell of gas",
    "sparking",
    "smoke",
    "fire",
    "जलने की गंध",
    "जलने की बदबू",
    "गैस की गंध",
    "गैस की बदबू",
    "चिंगारी",
    "धुआं",
    "आग",
)


# --------------------------------------------------
# Appliance recognition
# --------------------------------------------------

APPLIANCE_WORDS = (
    ("washing_machine", (
        "washing machine",
        "washing_machine",
        "वॉशिंग मशीन",
        "वाशिंग मशीन",
    )),
    ("refrigerator", (
        "refrigerator",
        "fridge",
        "फ्रिज",
        "रेफ्रिजरेटर",
    )),
    ("ac", (
        "air conditioner",
        "एयर कंडीशनर",
        "एसी",
        "ac",
    )),
    ("tubelight", (
        "tubelight",
        "tube light",
        "fluorescent light",
        "ट्यूबलाइट",
        "ट्यूब लाइट",
    )),
    ("fan", (
        "ceiling fan",
        "fan",
        "पंखा",
    )),
    ("geyser", (
        "geyser",
        "water heater",
        "गिज़र",
        "गीजर",
    )),
    ("microwave", (
        "microwave oven",
        "microwave",
        "माइक्रोवेव",
    )),
    ("television", (
        "television",
        "tv",
        "टीवी",
    )),
)


# --------------------------------------------------
# Label extraction
# --------------------------------------------------

def _labeled(text: str, key: str) -> str:
    """Extract labelled values, including labels appearing mid-sentence."""

    pattern = (
        rf"(?i)(?<![\w]){re.escape(key)}\s*:\s*"
        rf"([^|\n\r]+)"
    )

    match = re.search(pattern, text)

    if match:
        return match.group(1).strip(" .,।")

    return ""


# --------------------------------------------------
# Classification patterns
# --------------------------------------------------

_CANCEL_RE = re.compile(
    r"\b(cancel|cancellation|cancelled|canceling)\b|"
    r"रद्द|कैंसिल|कैंसल",
    re.IGNORECASE,
)

_RESCHEDULE_RE = re.compile(
    r"\b(reschedule|rescheduling|change the time)\b|"
    r"समय\s*बदल|टाइम\s*बदल",
    re.IGNORECASE,
)

_CONFIRM_RE = re.compile(
    r"\b(confirm|confirmed|yes|yeah|yep|haan|han)\b|"
    r"कन्फर्म|कंफर्म|ठीक है",
    re.IGNORECASE,
)


# --------------------------------------------------
# Safety detection
# --------------------------------------------------

def _is_urgent(text: str) -> bool:
    """Detect urgent safety-related issues."""

    lowered = text.casefold()

    return any(
        phrase.casefold() in lowered
        for phrase in URGENT_PHRASES
    )


def contains_safety_issue(text: str) -> bool:
    return _is_urgent(text)


# --------------------------------------------------
# Classification agent
# --------------------------------------------------

def mock_classify_call(text: str) -> str:
    """Classify customer responses."""

    cleaned = text.strip()
    lowered = cleaned.casefold()

    if not cleaned:
        return "wrong_input"

    # Do not call
    dnc_phrases = (
        "do not call",
        "don't call",
        "dont call",
        "stop calling",
        "do-not-call",
        "dnc",
    )

    if any(phrase in lowered for phrase in dnc_phrases):
        return "do_not_call"

    if any(
        phrase in cleaned
        for phrase in (
            "कॉल मत",
            "फोन मत",
            "दोबारा फोन मत",
            "कॉल न करें",
        )
    ):
        return "do_not_call"

    # No answer
    if lowered in ("no answer", "no_answer", "no-answer"):
        return "no_answer"

    # Cancellation has priority.
    if _CANCEL_RE.search(cleaned):
        return "cancel"

    # Reschedule
    if _RESCHEDULE_RE.search(cleaned):
        return "reschedule"

    # Numeric menu options
    if re.fullmatch(r"\s*1\s*[.!)]?\s*", cleaned):
        return "confirm"

    if re.fullmatch(r"\s*2\s*[.!)]?\s*", cleaned):
        return "cancel"

    if re.fullmatch(r"\s*3\s*[.!)]?\s*", cleaned):
        return "reschedule"

    # Confirmation
    if _CONFIRM_RE.search(cleaned):
        return "confirm"

    if re.match(
        r"^(हाँ|हां|जी|जी हाँ)(?:\s|$|[,!.])",
        cleaned,
    ):
        return "confirm"

    # FAQ
    if (
        "?" in cleaned
        or any(
            word in lowered
            for word in (
                "price",
                "cost",
                "charge",
                "how much",
                "warranty",
                "policy",
            )
        )
        or any(
            word in cleaned
            for word in (
                "कितना",
                "कीमत",
                "खर्च",
                "वारंटी",
            )
        )
    ):
        return "faq"

    return "wrong_input"


# --------------------------------------------------
# Appliance extraction
# --------------------------------------------------

def _find_appliance(text: str, known_appliance: str) -> str:
    """Identify appliance from customer text or database."""

    labeled = _labeled(text, "appliance")

    candidates = [
        labeled,
        text,
        known_appliance,
    ]

    for candidate in candidates:

        lowered = candidate.casefold().strip()

        normalized = lowered.replace(" ", "_")

        if normalized in (
            "washing_machine",
            "refrigerator",
            "ac",
            "tubelight",
            "fan",
            "geyser",
            "microwave",
            "television",
        ):
            return normalized

        for appliance, words in APPLIANCE_WORDS:

            if any(
                word.casefold() in lowered
                for word in words
            ):
                return appliance

    return known_appliance


# --------------------------------------------------
# Time extraction
# --------------------------------------------------

def _find_slot(text: str) -> str:
    """Recognize predefined slots and natural time expressions."""

    labeled = (
        _labeled(text, "slot")
        or _labeled(text, "preferred_slot")
        or _labeled(text, "time")
    )

    search_text = f"{text} {labeled}".casefold()

    # Exact predefined slots
    for slot in SLOTS:
        if slot in search_text:
            return slot

    # Hindi time normalization
    search_text = re.sub(
        r"(सुबह|प्रातः)\s*(\d{1,2})\s*बजे?",
        r"\2 am",
        search_text,
    )

    search_text = re.sub(
        r"(शाम|दोपहर|रात)\s*(\d{1,2})\s*बजे?",
        r"\2 pm",
        search_text,
    )

    # HH:MM 24-hour format
    match = re.search(
        r"(?<!\d)([01]?\d|2[0-3])"
        r"\s*:\s*([0-5]\d)"
        r"(?!\d)",
        search_text,
    )

    if match:
        hour = int(match.group(1))
        minute = int(match.group(2))

    else:
        # 4 PM, 4pm, 4:30 PM, 10 AM
        match = re.search(
            r"(?<!\d)(1[0-2]|[1-9])"
            r"(?:\s*:\s*([0-5]\d))?"
            r"\s*(am|pm)\b",
            search_text,
            re.IGNORECASE,
        )

        if not match:
            return ""

        hour = int(match.group(1))
        minute = int(match.group(2) or 0)
        period = match.group(3).lower()

        if period == "pm" and hour != 12:
            hour += 12

        elif period == "am" and hour == 12:
            hour = 0

    requested_minutes = hour * 60 + minute

    for slot, (start, end) in SLOT_RANGES.items():

        if start <= requested_minutes < end:
            return slot

    return ""


# --------------------------------------------------
# Landmark extraction
# --------------------------------------------------

def _find_landmark(text: str) -> str:
    """Extract the customer's landmark."""

    labeled = _labeled(text, "landmark")

    if labeled:
        return labeled

    patterns = (
        r"\bnear\s+([^|,\n.]+)",
        r"\blandmark\s+(?:is\s+)?([^|,\n.]+)",
        r"(?:के पास|पास में)\s*([^|।,\n]+)",
    )

    for pattern in patterns:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE,
        )

        if match:
            return match.group(1).strip(" .।,")

    return ""


# --------------------------------------------------
# Problem extraction
# --------------------------------------------------

def _find_problem(text: str) -> str:
    """Extract problem while preserving Hindi wording."""

    labeled = _labeled(text, "problem")

    if labeled:
        return labeled

    lowered = text.casefold()

    # Urgent problems
    for phrase in URGENT_PHRASES:

        if phrase.casefold() in lowered:
            return phrase

    # Preserve the original Hindi wording.
    hindi_problems = (
        "फ्रिज ठंडा नहीं कर रहा",
        "फ्रिज ठंडा नहीं हो रहा",
        "एसी ठंडा नहीं कर रहा",
        "एसी ठंडा नहीं हो रहा",
        "ठंडा नहीं कर रहा",
        "ठंडा नहीं हो रहा",
        "कूलिंग नहीं हो रही",
        "काम नहीं कर रहा",
        "काम नहीं हो रहा",
        "चल नहीं रहा",
        "चल नहीं रही",
        "पानी लीक हो रहा है",
        "पानी टपक रहा है",
        "आवाज कर रहा है",
        "आवाज़ कर रहा है",
        "स्पिन नहीं कर रहा",
        "स्टार्ट नहीं हो रहा",
    )

    for phrase in hindi_problems:

        if phrase in text:
            return phrase

    # English problems
    english_problems = (
        ("not cooling", "not cooling"),
        ("not working", "not working"),
        ("not starting", "not starting"),
        ("not spinning", "not spinning"),
        ("making noise", "making noise"),
        ("leaking water", "leaking water"),
        ("water leakage", "leaking water"),
        ("not heating", "not heating"),
        ("not turning on", "not turning on"),
    )

    for phrase, result in english_problems:

        if phrase in lowered:
            return result

    return ""


# --------------------------------------------------
# Detail extraction agent
# --------------------------------------------------

def mock_extract_details(payload: dict) -> dict:
    """Extract structured customer details."""

    text = str(payload.get("text") or "")

    language = payload.get("language") or "en"

    known_appliance = (
        payload.get("known_appliance") or ""
    )

    current_slot = (
        payload.get("current_slot") or ""
    )

    outcome = payload.get("outcome") or ""

    # Language detection
    detected_language = (
        "hi"
        if re.search(r"[\u0900-\u097F]", text)
        else language
    )

    # Extract customer details
    appliance = _find_appliance(
        text,
        known_appliance,
    )

    problem = _find_problem(text)

    landmark = _find_landmark(text)

    parsed_slot = _find_slot(text)

    # Confirmation retains existing slot unless
    # the customer explicitly provides another time.
    if outcome == "reschedule":
        preferred_slot = parsed_slot
    else:
        preferred_slot = parsed_slot or current_slot

    urgent = _is_urgent(text)

    # Check required information
    complete = bool(
        appliance
        and problem
        and landmark
        and preferred_slot
    )

    return {
        "language": detected_language,
        "appliance": appliance,
        "problem": problem,
        "landmark": landmark,
        "preferred_slot": preferred_slot,
        "urgent": urgent,
        "complete": complete,
    }


# --------------------------------------------------
# LangChain-compatible runnable objects
# --------------------------------------------------

classify_reply = RunnableLambda(
    mock_classify_call
)

extract_details = RunnableLambda(
    mock_extract_details
)
