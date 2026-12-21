import re, asyncio
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from app.ai.ingredients import parse
from app.rag.retriever import retriever
from app.llm.provider import EvidenceSelector


class State(TypedDict, total=False):
    query: str
    last: str
    route: str
    context: dict
    hi: bool
    language: str
    answer: str
    citations: list
    external: bool
    evidence: bool


routes = {
    "safety": r"diagnos|prescri|dose|medicine|starv|deficit|वजन घटा|दवा|इलाज|breath|swollen tongue|throat swelling|saans|सांस|साँस",
    "quality": r"blur|lighting|capture|quality|धुंध",
    "skin": r"report|scan|posture|रिपोर्ट|स्कैन",
    "progress": r"progress|history|streak|प्रगति",
    "ingredients": r"ingredients?:|inci:|सामग्री:",
    "routine": r"routine|morning|evening|सुबह|रात|subah|raat|रूटीन",
    "products": r"product|recommend|shop|उत्पाद",
    "wellness": r"meal|food|nutrition|diet|exercise|खाना|आहार|khana",
    "profile": r"onboard|profile|start|प्रोफ़ाइल",
}


def supervisor(s: State):
    q = s["query"].lower()
    if re.fullmatch(r"(tell me more|why|and why|more|और|kyun)\??", q):
        q = s.get("last", "").lower()
    lang = s.get("language", "auto")
    if lang == "auto":
        lang = (
            "hi"
            if re.search(r"[\u0900-\u097f]", q)
            else "hinglish"
            if re.search(
                r"\b(meri|mera|kaise|kya|batao|subah|raat|hai|mujhe|paani|daag)\b", q
            )
            else "en"
        )
    return dict(
        language=lang,
        query=q,
        external=s.get("external", False) and q == s["query"].lower(),
        hi=lang == "hi",
        route=next((k for k, p in routes.items() if re.search(p, q)), "research"),
    )


async def research(s: State):
    if not s["evidence"]:
        return {}
    query = "routine" if s["route"] == "routine" else s["query"]
    docs, cites = await asyncio.to_thread(retriever.retrieve, query)
    if not docs:
        return {}
    i = (
        await EvidenceSelector().select(query, docs)
        if s["external"] and len(docs) > 1
        else 0
    )
    return dict(answer=cites[i].get(s["language"]) or docs[i], citations=[cites[i]])


def safety(s):
    if re.search("breath|swollen tongue|throat swelling|saans|सांस|साँस", s["query"]):
        return dict(
            answer="Call local emergency services now for breathing difficulty or throat swelling. साँस लेने में परेशानी हो तो तुरंत आपातकालीन सहायता लें।",
            citations=[
                dict(
                    source="https://www.nhs.uk/conditions/anaphylaxis/",
                    snippet="Emergency symptoms",
                )
            ],
        )
    return dict(
        answer="I cannot diagnose, prescribe or set a restrictive diet. Please speak with a clinician. डॉक्टर से सलाह लें।"
    )


def ingredients(s):
    if not hasattr(retriever, "docs"):
        retriever.ingest_documents()
    rows = parse(s["query"].split(":", 1)[-1], s["context"].get("allergies", []))
    return dict(
        answer=" · ".join(
            r["name"] + " — " + ("Declared match" if r["matches"] else r["function"])
            for r in rows
        )
        + " · Check the full label. Matches are incomplete.",
        citations=[
            dict(source=r["source"], snippet=r["function"]) for r in rows if r["source"]
        ],
    )


def contextual(s):
    result = s["context"].get(s["route"])
    if not result and s["language"] == "hinglish":
        return dict(
            answer="Privacy mein profile access check karein aur pehle record add karein."
        )
    return dict(
        answer=result
        or (
            "प्रोफ़ाइल की अनुमति और रिकॉर्ड जाँचें।"
            if s["hi"]
            else "Check profile permission in Privacy and add a record first."
        )
    )


def gate(s):
    if not s.get("answer") or (
        s["route"] in ("routine", "research") and not s.get("citations")
    ):
        if s["language"] == "hinglish":
            return dict(answer="Is sawaal ke liye reviewed source nahi mila.")
        return dict(
            answer="इस विषय पर जाँचा हुआ स्रोत उपलब्ध नहीं है।"
            if s["hi"]
            else "I don’t have a reviewed source for this question."
        )
    return {}


graph = StateGraph(State)
graph.add_node("supervisor", supervisor)
graph.add_edge(START, "supervisor")
tools = dict(
    safety=safety,
    ingredients=ingredients,
    research=research,
    routine=research,
    profile=lambda s: dict(
        answer="What does your skin feel like after washing? धोने के बाद त्वचा कैसी लगती है? Save your choices in Profile."
    ),
    quality=lambda s: dict(
        answer="Face a window, hold still and keep one face in frame. सामने से रोशनी लें और कैमरा स्थिर रखें।"
    ),
    skin=contextual,
    progress=contextual,
    products=contextual,
    wellness=contextual,
)
for name, fn in tools.items():
    graph.add_node(name, fn)
    graph.add_edge(name, "gate")
graph.add_conditional_edges("supervisor", lambda s: s["route"], list(tools))
graph.add_node("gate", gate)
graph.add_edge("gate", END)
copilot = graph.compile()
