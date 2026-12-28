from functools import lru_cache

from presidio_analyzer import AnalyzerEngine, RecognizerRegistry
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_analyzer.predefined_recognizers import SpacyRecognizer

_SUPPORTED_NLP_ENTITIES = ("PERSON", "LOCATION")

# Common Hinglish words and form-field words that en_core_web_sm often mislabels as PERSON/LOCATION
_NLP_IGNORE_WORDS = frozenset(
    {
        "hai",
        "hain",
        "aur",
        "bhai",
        "mera",
        "meri",
        "mere",
        "kal",
        "aana",
        "karo",
        "krdo",
        "karna",
        "hoga",
        "nhi",
        "nahi",
        "mein",
        "par",
        "se",
        "ko",
        "ka",
        "ki",
        "ke",
        "ye",
        "vo",
        "check",
        "pls",
        "please",
        "customer",
        "patient",
        "phone",
        "mobile",
        "email",
        "bank",
        "account",
        "branch",
        "issue",
        "location",
        "city",
        "delivery",
        "hospital",
        "order",
        "reference",
        "pan",
        "aadhaar",
        "aadhar",
        "adhar",
        "upi",
        "college",
    }
)


@lru_cache(maxsize=1)
def _get_analyzer() -> AnalyzerEngine:
    # Load only SpacyRecognizer so Presidio's built-in US regexes do not conflict with Indian PII rules
    provider = NlpEngineProvider(
        nlp_configuration={
            "nlp_engine_name": "spacy",
            "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}],
        }
    )
    nlp_engine = provider.create_engine()
    registry = RecognizerRegistry(supported_languages=["en"])
    registry.add_recognizer(SpacyRecognizer(supported_language="en"))
    return AnalyzerEngine(
        nlp_engine=nlp_engine,
        registry=registry,
        supported_languages=["en"],
    )


def _is_valid_nlp_span(text: str, start: int, end: int) -> bool:
    span = text[start:end].strip()
    if len(span) < 2:
        return False

    # en_core_web_sm is English-only and mislabels Devanagari verbs as PERSON
    if any("\u0900" <= ch <= "\u097f" for ch in span):
        return False

    # Ignore form field labels like "Customer Phone:" or "Email:"
    after = text[end:].lstrip(" \t")
    if after.startswith(":"):
        return False

    tokens = [t.strip(".,!?;:()[]{}\"'").lower() for t in span.split() if t.strip()]
    if not tokens or all(t in _NLP_IGNORE_WORDS for t in tokens):
        return False

    # Require at least one capitalized token (for ASCII) so lowercase Hinglish verbs are skipped
    if span.isascii() and not any(word[:1].isupper() for word in span.split()):
        return False

    return True


def find_nlp_entities(
    text: str,
    enabled_entities: tuple[str, ...] = _SUPPORTED_NLP_ENTITIES,
) -> list[dict[str, int | str]]:
    target_entities = [e for e in enabled_entities if e in _SUPPORTED_NLP_ENTITIES]
    if not target_entities or not text.strip():
        return []

    analyzer = _get_analyzer()
    results = analyzer.analyze(text=text, entities=target_entities, language="en")

    # Sort longest-first on ties and filter overlaps so downstream masking stays conflict-free
    sorted_results = sorted(results, key=lambda r: (r.start, -(r.end - r.start)))
    filtered: list[dict[str, int | str]] = []
    last_end = -1

    for r in sorted_results:
        if r.start < last_end or r.start >= r.end:
            continue
        if not _is_valid_nlp_span(text, r.start, r.end):
            continue
        filtered.append(
            {
                "entity_type": r.entity_type,
                "start": r.start,
                "end": r.end,
                "confidence": "nlp_model",
                "reason": f"Detected {r.entity_type.lower()} using local spaCy NLP model via Presidio",
            }
        )
        last_end = r.end

    return filtered
