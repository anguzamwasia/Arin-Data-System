"""NLP sentiment analysis and thematic extraction for transcript reports."""
import re
import logging
from textblob import TextBlob

logger = logging.getLogger(__name__)

CLIMATE_KEYWORDS = {
    "drought": ["drought", "dry", "arid", "water shortage", "no rain"],
    "flooding": ["flood", "flooding", "inundation", "overflow"],
    "food_security": ["food", "hunger", "famine", "crops", "harvest", "starvation"],
    "displacement": ["displaced", "migration", "fled", "homeless", "refugee"],
    "temperature": ["heat", "hot", "temperature", "warming", "cold"],
    "policy": ["policy", "government", "law", "regulation", "agreement"],
    "livelihoods": ["income", "livelihood", "farming", "pastoralism", "livestock"],
    "health": ["disease", "malaria", "cholera", "health", "illness"],
}


def analyse_transcript(text: str) -> dict:
    """
    Perform sentiment analysis and thematic extraction on a transcript.

    Returns:
        dict with keys: sentiment, themes, key_quotes, confidence
    """
    if not text or not text.strip():
        return {
            "sentiment": {"positive": 0.0, "negative": 0.0, "neutral": 1.0},
            "themes": [],
            "key_quotes": [],
            "confidence": "LOW CONFIDENCE - VERIFY SOURCE",
        }

    blob = TextBlob(text)
    sentences = [str(s) for s in blob.sentences]

    # Sentiment aggregation across sentences
    polarity_scores = [TextBlob(s).sentiment.polarity for s in sentences]
    pos = sum(1 for p in polarity_scores if p > 0.05) / max(len(polarity_scores), 1)
    neg = sum(1 for p in polarity_scores if p < -0.05) / max(len(polarity_scores), 1)
    neu = 1.0 - pos - neg

    # Theme detection
    text_lower = text.lower()
    themes = [theme for theme, kws in CLIMATE_KEYWORDS.items() if any(kw in text_lower for kw in kws)]

    # Key quote extraction (most polar sentences, truncated to 200 chars)
    ranked = sorted(sentences, key=lambda s: abs(TextBlob(s).sentiment.polarity), reverse=True)
    key_quotes = [q.strip()[:200] for q in ranked[:5] if len(q.strip()) > 20]

    # Confidence based on transcript length
    word_count = len(text.split())
    if word_count >= 200:
        confidence = "HIGH"
    elif word_count >= 50:
        confidence = "MEDIUM"
    else:
        confidence = "LOW CONFIDENCE - VERIFY SOURCE"

    return {
        "sentiment": {"positive": round(pos, 3), "negative": round(neg, 3), "neutral": round(neu, 3)},
        "themes": themes,
        "key_quotes": key_quotes,
        "confidence": confidence,
    }
