"""Validate the original UI's JSON format without making inheritance decisions."""
import datetime as dt
import json
import unicodedata


class InputError(ValueError):
    pass


SOURCE_METHODS = ("unknown", "memory", "copy", "original")


def clean(value, limit=180):
    if not isinstance(value, str) or len(value) > limit or any(
        unicodedata.category(c) in ("Cc", "Cs") for c in value
    ):
        raise InputError("Use a short, single-line text value.")
    return value.strip()


def flag(value):
    if type(value) is not bool:
        raise InputError("Use true or false for yes/no answers.")
    return value


def mapping(value, allowed):
    if not isinstance(value, dict) or set(value).difference(allowed):
        raise InputError("Unexpected fields in case data.")
    return value


def person(raw, depth=0):
    raw = mapping(raw, {"name", "gender", "minor", "alive_at_death", "died_after", "children", "spouse"})
    result = {}
    for key, value in raw.items():
        if key in ("children", "spouse"):
            if depth >= 2:
                raise InputError("Use assisted review for deeper family trees.")
            result[key] = people(value, depth + 1) if key == "children" else person(value, depth + 1)
        elif key in ("name", "gender"):
            result[key] = clean(value)
        else:
            result[key] = flag(value)
    if not result.get("name"):
        raise InputError("Every listed family member needs a name.")
    return result


def people(value, depth=0):
    if not isinstance(value, list) or len(value) > 20:
        raise InputError("Enter up to 20 family members per branch.")
    return [person(p, depth) for p in value]


def normalize(raw):
    text_fields = {"deceased_name", "deceased_gender", "date_of_death", "religion", "property_source",
                   "mother_name", "applicant_name"}
    flags = {"has_will", "dispute", "mother_alive"}
    groups = {"land": {"survey_number", "village", "taluk", "district", "extent"},
              "names_on_documents": {"rtc", "death_certificate"}}
    mapping(raw, text_fields | flags | set(groups) | {"documents", "document_sources", "spouses", "children"})
    if len(json.dumps(raw, ensure_ascii=True)) > 96000:
        raise InputError("Case file is too large.")
    out = {k: clean(raw[k]) for k in text_fields if k in raw}
    for k in flags.intersection(raw):
        out[k] = flag(raw[k])
    for k, allowed in groups.items():
        out[k] = {f: clean(v) for f, v in mapping(raw.get(k, {}), allowed).items()}
    docs = raw.get("documents", {})
    if not isinstance(docs, dict) or len(docs) > 32:
        raise InputError("Invalid document inventory.")
    out["documents"] = {clean(k, 60): flag(v) for k, v in docs.items()}
    sources = mapping(raw.get("document_sources", {}), groups["names_on_documents"])
    if any(method not in SOURCE_METHODS for method in sources.values()):
        raise InputError("Choose how each document name was obtained.")
    out["document_sources"] = dict(sources)
    for k in ("spouses", "children"):
        out[k] = people(raw.get(k, []))
    if out.get("date_of_death"):
        try:
            date = dt.date.fromisoformat(out["date_of_death"])
        except ValueError as exc:
            raise InputError("Use an ISO date.") from exc
        if date > dt.date.today():
            raise InputError("Check the date of death.")
    return out


def parse_file(data):
    if len(data) > 96000:
        raise InputError("Use a case file smaller than 96 KB.")
    try:
        return normalize(json.loads(data.decode("utf-8-sig")))
    except (UnicodeError, RecursionError, json.JSONDecodeError) as exc:
        raise InputError("Choose a UTF-8 case JSON file.") from exc


def comparable(name):
    return " ".join(unicodedata.normalize("NFC", name).casefold().split())
