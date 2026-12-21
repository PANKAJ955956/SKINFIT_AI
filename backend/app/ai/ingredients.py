import re
from app.rag.retriever import retriever


def normalize(s):
    return (
        re.sub(r"[^a-z0-9\u0900-\u097f]+", " ", s.casefold())
        .strip()
        .replace("parfum", "fragrance")
        .replace("glycerol", "glycerin")
    )


def matches(name, allergies):
    return [a for a in allergies if normalize(a) and normalize(a) in normalize(name)]


def parse(label, allergies):
    rows = []
    active = re.search(r"\b(retinol|benzoyl peroxide)\b", normalize(label))
    exfoliant = re.search(
        r"\b(glycolic acid|lactic acid|salicylic acid|exfoliant|scrub)\b",
        normalize(label),
    )
    caution = next(d for d in retriever.docs if d["id"] == "exfoliation")
    for item in re.split(r"[,;\n]", re.sub(r"(?i)^\s*ingredients?\s*:\s*", "", label)):
        if not item.strip():
            continue
        key = normalize(item)
        info = next(
            (
                d
                for d in retriever.docs
                if d["id"]
                == (
                    "barrier"
                    if key.startswith("ceramide")
                    else "hydration"
                    if key == "hyaluronic acid"
                    else ""
                )
            ),
            None,
        )
        rows.append(
            dict(
                name=item.strip(),
                category="barrier lipid"
                if key.startswith("ceramide")
                else "humectant"
                if key == "hyaluronic acid"
                else "unclassified",
                caution=caution["body"]
                if active and exfoliant and active[0] in key
                else None,
                caution_source=caution["source"]
                if active and exfoliant and active[0] in key
                else None,
                matches=matches(item, allergies),
                function=info["body"] if info else "No reviewed entry",
                source=info["source"] if info else None,
            )
        )
    return rows
