import json
import os
import re

from prompt import format_pet


def _get_match_llm():
    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    if not groq_key:
        raise RuntimeError("No LLM configured. Add GROQ_API_KEY.")
    from langchain_groq import ChatGroq
    return ChatGroq(model="openai/gpt-oss-120b", api_key=groq_key, temperature=0.3, max_tokens=2000)


def _format_real_sitter(s: dict) -> str:
    specialties = ", ".join(s.get("specialties") or []) or "none listed"
    presence = {
        "yes": "home all day",
        "mostly": "mostly home, back by early afternoon",
        "no": "away most of the day",
    }.get(s.get("presence"), "unspecified")
    return (
        f"id={s['id']} | {s['name']} | {s.get('city') or 'unspecified city'} | "
        f"{s.get('experience') or 'unspecified'} experience | "
        f"{s.get('home_type') or 'unspecified home type'} | {presence} | "
        f"specialties: {specialties} | "
        f"bio: \"{(s.get('bio') or '').strip() or 'none provided'}\""
    )


def rank_sitters(pet_data: dict, sitters: list) -> list:
    if not sitters:
        return []

    pet_str = format_pet(pet_data) or "No specific pet details provided."
    sitters_str = "\n".join(_format_real_sitter(s) for s in sitters)

    prompt = f"""You are a pet-sitter matching assistant. Given a pet's profile and a list of real,
registered sitters, rank the sitters from best to worst fit for this specific pet.

PET PROFILE:
{pet_str}

SITTERS:
{sitters_str}

Return ONLY a JSON array (no markdown, no commentary), sorted best match first, in exactly this shape:
[{{"sitter_id": <id>, "score": <0-100 integer>, "reason": "<one sentence, specific to this pet and sitter>"}}]

You MUST include every sitter listed above exactly once, using their exact id. Base the score on how well
each sitter's home type, presence, experience, specialties, and bio genuinely fit this pet's traits,
environment needs, and notes."""

    llm = _get_match_llm()
    result = llm.invoke(prompt)
    text = result.content.strip()

    match = re.search(r"\[.*\]", text, re.DOTALL)
    raw = json.loads(match.group(0) if match else text)

    sitters_by_id = {s["id"]: s for s in sitters}
    ranked = []
    for entry in raw:
        sitter = sitters_by_id.get(entry.get("sitter_id"))
        if not sitter:
            continue
        ranked.append({
            **sitter,
            "matchScore": entry.get("score", 0),
            "matchReason": entry.get("reason", ""),
        })

    ranked.sort(key=lambda s: s["matchScore"], reverse=True)
    return ranked
