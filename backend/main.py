import asyncio
import os
import sys
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))
load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env.local'))
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'agent'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'db'))
from graph import run_agent, format_history
from match import rank_sitters
from db import (
    insert_application, count_applications, list_applications,
    waitlist_email_exists, insert_waitlist_email, count_waitlist,
    upsert_sitter, list_sitters, get_sitter,
    insert_pet, list_pets,
    insert_booking, list_bookings_for_owner, list_bookings_for_sitter, update_booking_status,
    insert_message, list_messages,
)

BASE_WAITLIST_COUNT = 47

app = FastAPI(title="Petlyo AI Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str
    history: list = []
    pet_data: dict = {}
    sitters: list = []

class WaitlistEntry(BaseModel):
    email: str

class SitterApplication(BaseModel):
    name: str
    city: str
    experience: str
    homeType: str
    ratePerDay: str = ''
    presence: str = ''
    availability: list = []
    specialties: list = []
    bio: str = ''
    email: str
    phone: str = ''

class PetCreate(BaseModel):
    owner_email: str
    pet_name: str
    species: str = ''
    breed: str = ''
    notes: str = ''

class BookingCreate(BaseModel):
    owner_email: str = ''
    sitter_id: int | None = None
    pet_id: int | None = None
    start_date: str | None = None
    end_date: str | None = None
    note: str = ''
    action: str = ''
    booking_id: int | None = None

class MessageCreate(BaseModel):
    booking_id: int
    sender_email: str
    content: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/waitlist")
def join_waitlist(entry: WaitlistEntry):
    if waitlist_email_exists(entry.email):
        return {"status": "already_on_list", "total": count_waitlist() + BASE_WAITLIST_COUNT}
    insert_waitlist_email(entry.email)
    return {"status": "added", "total": count_waitlist() + BASE_WAITLIST_COUNT}

@app.get("/waitlist/count")
def waitlist_count():
    return {"total": count_waitlist() + BASE_WAITLIST_COUNT}


@app.post("/apply")
def apply(app_data: SitterApplication):
    row = {
        'name':         app_data.name,
        'city':         app_data.city,
        'experience':   app_data.experience,
        'home_type':    app_data.homeType,
        'rate_per_day': app_data.ratePerDay,
        'presence':     app_data.presence,
        'availability': app_data.availability,
        'specialties':  app_data.specialties,
        'bio':          app_data.bio,
        'email':        app_data.email,
        'phone':        app_data.phone,
    }
    insert_application(row)
    upsert_sitter(row)
    return {"status": "received", "total": count_applications()}


@app.get("/applications")
def get_applications():
    return list_applications()


@app.get("/sitters")
def get_sitters():
    return list_sitters()


class MatchSittersRequest(BaseModel):
    pet_data: dict = {}

@app.post("/match-sitters")
def match_sitters(req: MatchSittersRequest):
    sitters = list_sitters()
    return rank_sitters(req.pet_data, sitters)


@app.get("/pets")
def get_pets(email: str):
    return list_pets(email)


@app.post("/pets")
def create_pet(pet: PetCreate):
    pet_id = insert_pet({
        'owner_email': pet.owner_email,
        'pet_name':    pet.pet_name,
        'species':     pet.species,
        'breed':       pet.breed,
        'notes':       pet.notes,
    })
    return {"id": pet_id}


@app.get("/bookings")
def get_bookings(email: str, role: str = 'owner'):
    if role == 'sitter':
        return list_bookings_for_sitter(email)
    return list_bookings_for_owner(email)


@app.post("/bookings")
def create_or_respond_booking(payload: BookingCreate):
    if payload.action and payload.booking_id:
        status = 'accepted' if payload.action == 'accept' else 'declined'
        update_booking_status(payload.booking_id, status)
        return {"status": status}

    sitter = get_sitter(payload.sitter_id)
    if not sitter:
        raise HTTPException(status_code=404, detail="Sitter not found")

    booking_id = insert_booking({
        'owner_email':  payload.owner_email,
        'sitter_id':    payload.sitter_id,
        'sitter_email': sitter['email'],
        'pet_id':       payload.pet_id,
        'start_date':   payload.start_date,
        'end_date':     payload.end_date,
        'note':         payload.note,
    })
    return {"id": booking_id, "status": "pending"}


@app.get("/messages")
def get_messages(booking_id: int):
    return list_messages(booking_id)


@app.post("/messages")
def create_message(msg: MessageCreate):
    insert_message({
        'booking_id':   msg.booking_id,
        'sender_email': msg.sender_email,
        'content':      msg.content,
    })
    return {"status": "sent"}


class BehaviorRequest(BaseModel):
    petName: str = 'Your pet'
    species: str = 'pet'
    traits: list = []
    eating: str = 'eating normally'
    energy: str = 'normal energy level'
    location: str = 'resting calmly'
    sounds: str = 'quiet or purring'
    posture: str = 'relaxed and loose body posture'

class CareGuideRequest(BaseModel):
    petData: dict = {}

@app.post("/careguide")
def care_guide(req: CareGuideRequest):
    groq_key = os.getenv('GROQ_API_KEY', '').strip()
    if not groq_key:
        raise HTTPException(status_code=500, detail='GROQ_API_KEY not set')

    p        = req.petData
    name     = p.get('petName', 'Your pet')
    species  = p.get('species', 'pet')
    breed    = p.get('breed', '')
    age      = p.get('age', '')
    traits   = ', '.join(p.get('traits', [])) or 'balanced'
    env      = ', '.join(p.get('environment', [])) or 'standard home'
    feeding  = p.get('feedingSchedule', '')
    exercise = p.get('exercise', '')
    meds     = p.get('medication', '')
    notes    = p.get('extraNotes', '')

    prompt = f"""You are writing a professional, warm pet care guide for a sitter. Generate a complete care guide for this pet.

Pet details: Name: {name}, Species: {species}, Breed: {breed or 'N/A'}, Age: {age or 'N/A'}, Traits: {traits}, Environment: {env}, Feeding: {feeding or 'N/A'}, Exercise: {exercise or 'N/A'}, Medications: {meds or 'none'}, Notes: {notes or 'none'}

Write a care guide with EXACTLY these section headers in ALL CAPS followed by a colon:
PERSONALITY: FEEDING: DAILY ROUTINE: STRESS SIGNALS: COMFORT & SAFETY: MEDICATIONS: EMERGENCY: OWNER'S NOTE:

Each section 2-4 sentences. Warm, professional. Use {name}'s name throughout."""

    from langchain_groq import ChatGroq
    from langchain_core.messages import HumanMessage
    llm = ChatGroq(model='openai/gpt-oss-120b', api_key=groq_key, temperature=0.7, max_tokens=800)
    result = llm.invoke([HumanMessage(content=prompt)])
    return {'guide': result.content.strip(), 'petName': name, 'species': species}


@app.post("/behavior")
def behavior_checkin(req: BehaviorRequest):
    groq_key = os.getenv('GROQ_API_KEY', '').strip()
    if not groq_key:
        raise HTTPException(status_code=500, detail='GROQ_API_KEY not set')

    trait_str = ', '.join(req.traits) if req.traits else 'no specific traits noted'
    prompt = f"""You are an expert animal behaviorist providing a pet wellness check-in report.

Pet details:
- Name: {req.petName}
- Species: {req.species}
- Known traits/personality: {trait_str}

Current behavioral observations from the sitter:
- Eating: {req.eating}
- Energy level: {req.energy}
- Where they are / hiding behavior: {req.location}
- Sounds they are making: {req.sounds}
- Body posture: {req.posture}

Write a warm, professional behavioral wellness report for the pet owner. Structure it as:

1. A MOOD SCORE from 0-100 (just the number, on its own line, prefixed with "SCORE:")
2. A STATUS label: one of "Thriving", "Content", "Unsettled", or "Needs Attention" (prefixed with "STATUS:")
3. A 2-3 sentence behavioral assessment written warmly and personally using the pet's name
4. 1-2 specific, actionable recommendations for the sitter

Keep the tone warm, reassuring when appropriate, and honest when concerns exist. Use the pet's name throughout."""

    from langchain_groq import ChatGroq
    from langchain_core.messages import HumanMessage
    llm = ChatGroq(model='openai/gpt-oss-120b', api_key=groq_key, temperature=0.7, max_tokens=400)
    result = llm.invoke([HumanMessage(content=prompt)])
    text = result.content.strip()

    score = 72; status = 'Content'
    for line in text.splitlines():
        if line.startswith('SCORE:'):
            try: score = int(line.replace('SCORE:', '').strip())
            except: pass
        if line.startswith('STATUS:'):
            status = line.replace('STATUS:', '').strip()
    lines = [l for l in text.splitlines() if not l.startswith('SCORE:') and not l.startswith('STATUS:') and l.strip()]
    return {'score': score, 'status': status, 'report': '\n'.join(lines).strip()}


@app.post("/chat")
async def chat(req: ChatRequest):
    try:
        history = format_history(req.history[-10:])
        reply   = await asyncio.to_thread(
            run_agent, req.pet_data, req.sitters, req.message, history
        )
        return {"reply": reply}

    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent error: {str(e)}")
