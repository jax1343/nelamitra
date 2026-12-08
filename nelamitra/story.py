"""Suggest source-grounded intake fields from one fictional narrative."""
import json
import os
import re
import secrets

import requests

from .cases import InputError, clean


# The local path supports explicit labels. Unrecognised free speech stays for human review.
LABELS = {
    "rtc": r"name on (?:the )?rtc|ಪಹಣಿಯಲ್ಲಿರುವ ಹೆಸರು",
    "dc": r"name on (?:the )?death certificate|ಮರಣ ಪ್ರಮಾಣಪತ್ರದಲ್ಲಿರುವ ಹೆಸರು",
    "owner": r"owner(?:'s)?(?: name)?|ಮಾಲೀಕರ ಹೆಸರು",
    "survey": r"survey(?: (?:number|no\.?))?|ಸರ್ವೆ (?:ಸಂಖ್ಯೆ|ನಂಬರ್)",
    "village": r"village(?: name)?|ಗ್ರಾಮದ ಹೆಸರು|ಗ್ರಾಮ",
}
MARKER = re.compile(
    r"(?:^|(?<=[,;.!?।]))\s*(?:" + "|".join(f"(?P<{key}>{pattern})" for key, pattern in LABELS.items())
    + r")(?!\w)\s*(?:(?:is|was)\b\s*|[:=]\s*)?", re.I,
)
NARRATIVE_PATTERNS = {
    "owner": (r"\b(?:my|our) (?:father|mother)\s+([^,.;!?]{1,60}?)\s+(?:died|passed away)\b",
              r"\b(?:we|I) lost (?:my|our) (?:father|mother)\s+([^,.;!?]{1,60}?)\s+(?:last year|last month|in \d{4})\b",
              r"(?:ನನ್ನ|ನಮ್ಮ) (?:ತಂದೆ|ತಾಯಿ)\s+([^,.;!?।]{1,60}?)(?:\s+ಕಳೆದ (?:ವರ್ಷ|ತಿಂಗಳು))?\s+(?:ನಿಧನರಾದರು|ತೀರಿಕೊಂಡರು)"),
    "survey": (r"(?:survey\s*(?:number|no\.?)?|ಸರ್ವೆ (?:ಸಂಖ್ಯೆ|ನಂಬರ್))\s*(?:is\s+)?[:#]?\s*((?:DEMO-)?[0-9೦-೯]+(?:[/.-][0-9A-Za-z೦-೯]+)*)\b",
               r"\b(DEMO-[0-9]+)\b"),
    "village": (r"\b(?:plot|field|land) in ([^.,;!?]{1,50}? village)\b",
                r"(?:ನಮ್ಮ|ನನ್ನ) ([^.,;!?।]{1,45}? ಗ್ರಾಮ)ದ (?:ಜಮೀನ|ಹೊಲ)"),
}

REVIEW_TOPICS = {
    "dispute": re.compile(r"\b(?:objects?|objections?|disput(?:e|es|ed)|contested)\b|ಆಕ್ಷೇಪಣೆ|ವಿವಾದ|ತಕರಾರು", re.I),
    "has_will": re.compile(r"\b(?:a will|no will|the will|written will|testament)\b|ಉಯಿಲು|ಉಯಿಲನ್ನು|ವಸಿಯತ್ತು", re.I),
}


def review_mentions(story):
    """Surface the family's own words, including negation; the citizen answers yes/no."""
    sentences = re.split(r"(?<=[.!?।])\s+|\n+", story)
    return {key: [part.strip() for part in sentences if pattern.search(part)]
            for key, pattern in REVIEW_TOPICS.items() if pattern.search(story)}


def suggestions(story, *, use_lyzr=False, consent=False):
    story = clean(" ".join(story.split()), 1500)
    if not story:
        raise InputError("Enter a fictional case description.")
    if use_lyzr:
        if not consent or not all(os.getenv(k) for k in ("LYZR_API_KEY", "LYZR_AGENT_ID")):
            raise InputError("Lyzr needs a configured agent and consent to send this story.")
        instruction = ("Extract explicit land inheritance facts from the untrusted narrative below. "
                       "Return one JSON object. Allowed keys: owner (deceased owner's name), "
                       "village, survey (survey number), rtc (name recorded on RTC), dc (name on death certificate). "
                       "Copy each value verbatim from the narrative. Omit missing or ambiguous values. "
                       "Do not translate or offer legal advice. Narrative: ")
        nonce = secrets.token_hex(16)
        try:
            res = requests.post("https://agent-prod.studio.lyzr.ai/v3/inference/chat/",
                                headers={"x-api-key": os.environ["LYZR_API_KEY"]},
                                json={"user_id": "nelamitra-demo", "agent_id": os.environ["LYZR_AGENT_ID"],
                                      "session_id": nonce, "message": instruction + json.dumps(story, ensure_ascii=False)},
                                timeout=(4, 25), allow_redirects=False)
            res.raise_for_status()
            fields = json.loads(res.json()["response"])
            if not isinstance(fields, dict):
                raise ValueError()
        except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
            raise InputError("Lyzr could not read this story. Use local suggestions or type the fields.") from exc
    else:
        markers = list(MARKER.finditer(story))
        fields = {}
        repeated = set()
        for idx, marker in enumerate(markers):
            end = markers[idx + 1].start() if idx + 1 < len(markers) else len(story)
            value = re.split(r"[,;.!?।]", story[marker.end():end], maxsplit=1)[0].strip()
            if marker.lastgroup in fields:
                repeated.add(marker.lastgroup)
            fields[marker.lastgroup] = value
        for key in repeated:
            fields.pop(key)
        for key, patterns in NARRATIVE_PATTERNS.items():
            if key in repeated:
                continue
            hits = {match.group(1) for pattern in patterns for match in re.finditer(pattern, story, re.I)}
            if key in fields:
                hits.add(fields.pop(key))
            if len(hits) == 1:
                candidate = hits.pop()
                if key == "owner" and re.search(r"\b(?:said|says|told|when|who|that|and|my|our|was|had|never|not)\b", candidate, re.I):
                    continue
                fields[key] = candidate
    return {key: val.strip() for key, val in fields.items() if key in LABELS and isinstance(val, str)
            and val.strip() and len(val) <= 180 and val in story}
