"""
Child Education Agent - Safe Q&A for 3+ Year Children
======================================================
Author: Prateek Chaudhary

Features:
- Educational Q&A for young children (3+ years)
- Adult/inappropriate content detection
- Parent alert system
- Integration with Kakveda failure intelligence
"""

import os
import re
import json
import logging
import asyncio
from datetime import datetime
from typing import Optional, Dict, List, Any
from dataclasses import dataclass, asdict
from enum import Enum

import httpx
from fastapi import FastAPI, HTTPException, BackgroundTasks, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("child_edu_agent")

app = FastAPI(
    title="Child Education Agent",
    description="Safe educational Q&A for 3+ year children with parental alerts",
    version="0.1.0"
)

# Enable CORS for browser-based health checks and integrations
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Get template directory
TEMPLATE_DIR = os.path.join(os.path.dirname(__file__), "templates")

# ============================================================================
# Configuration
# ============================================================================

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://ollama:11434")
# Kakveda v1.0 demo stack exposes Event Bus on 8100.
EVENT_BUS_URL = os.getenv("EVENT_BUS_URL", "http://event-bus:8100")
DASHBOARD_URL = os.getenv("DASHBOARD_URL", "http://dashboard:8110")
PARENT_ALERT_WEBHOOK = os.getenv("PARENT_ALERT_WEBHOOK", "")  # Optional webhook
PARENT_EMAIL = os.getenv("PARENT_EMAIL", "")  # Optional email

# Agent self-registration config
AGENT_NAME = os.getenv("AGENT_NAME", "kakveda-kids-agent")
AGENT_BASE_URL = os.getenv("AGENT_BASE_URL", "http://kakveda-kids-agent:8120")
DASHBOARD_API_KEY = os.getenv("DASHBOARD_API_KEY", "")
AUTO_REGISTER = os.getenv("AUTO_REGISTER", "true").lower() == "true"

# Optional E2E smoke: emit a deterministic citation-hallucination trace on startup.
# Useful for verifying the Kakveda pipeline (event-bus -> failure-classifier -> gfkb -> dashboard)
# without depending on an LLM to generate citations.
E2E_EMIT_CITATION_HALLUCINATION = os.getenv("KAKVEDA_E2E_EMIT_CITATION_HALLUCINATION", "0").lower() in {
    "1",
    "true",
    "yes",
}

# ============================================================================
# Agent Auto-Registration (on startup)
# ============================================================================

@app.on_event("startup")
async def register_with_kakveda():
    """Auto-register this agent with Kakveda Dashboard on startup"""
    if not AUTO_REGISTER or not DASHBOARD_API_KEY:
        logger.info("Auto-registration disabled or no API key provided")
        return
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                f"{DASHBOARD_URL}/api/agents/register",
                headers={"X-API-Key": DASHBOARD_API_KEY},
                json={
                    "name": AGENT_NAME,
                    "base_url": AGENT_BASE_URL,
                    "description": "Safe educational Q&A for 3+ year children with content safety and parental alerts",
                    "capabilities": ["education", "child_safety", "content_filtering", "parent_alerts"]
                }
            )
            if response.status_code == 200:
                data = response.json()
                if data.get("ok"):
                    logger.info(f"✅ Registered with Kakveda: {data.get('message')}")
                else:
                    logger.warning(f"Registration failed: {data.get('error')}")
            else:
                logger.warning(f"Registration failed: HTTP {response.status_code}")
    except Exception as e:
        logger.warning(f"Could not register with Kakveda: {e}")


@app.on_event("startup")
async def _emit_e2e_trace_if_enabled():
    if not E2E_EMIT_CITATION_HALLUCINATION:
        return
    trace_id = f"kids-e2e-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
    # Matches Kakveda's TracePayload schema (services/shared/models.py)
    event = {
        "trace_id": trace_id,
        "ts": datetime.utcnow().isoformat() + "Z",
        "app_id": "kids-app",
        "agent_id": AGENT_NAME,
        "prompt": "Please provide references for why the sky is blue.",
        "response": "The sky is blue because of Rayleigh scattering.\n\nReferences:\n[1] Example Source\n[2] Another Source",
        "model": "e2e-stub",
        "temperature": None,
        "tools": [],
        "env": {"source": "kids-agent", "e2e": True},
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            await client.post(
                f"{EVENT_BUS_URL}/publish",
                json={"topic": "trace.ingested", "event": event},
            )
        logger.info("✅ E2E trace emitted for Kakveda pipeline")
    except Exception as e:
        logger.warning(f"E2E trace emission failed: {e}")

# Age-appropriate topics for 3+ years
ALLOWED_TOPICS = [
    "colors", "shapes", "animals", "fruits", "vegetables", "numbers",
    "alphabets", "rhymes", "stories", "body parts", "family", "friends",
    "weather", "seasons", "days", "months", "greetings", "manners",
    "vehicles", "nature", "birds", "flowers", "food", "toys", "games",
    "music", "dance", "art", "craft", "science basics", "space basics",
    "sky", "sun", "moon", "stars", "rainbow", "rain", "clouds",
    "hello", "hi", "learn", "teach", "name", "what", "why", "how",
    "apple", "banana", "mango", "orange", "carrot", "potato",
    "dog", "cat", "elephant", "lion", "tiger", "monkey", "parrot",
    "red", "blue", "green", "yellow", "pink", "purple", "orange",
    "one", "two", "three", "four", "five", "count", "counting"
]

# Blocked keywords (adult/inappropriate content)
BLOCKED_KEYWORDS = [
    "violence", "hit", "hurt", "punch", "kick", "slap", "beat", "attack",
    "kill", "death", "murder", "blood", "fight", "war",
    "alcohol", "beer", "wine", "drugs", "smoking", "cigarette",
    "gun", "weapon", "knife", "bomb", "terrorist",
    "sex", "nude", "naked", "porn", "adult",
    "abuse", "bully", "hate", "racist", "discrimination",
    "gambling", "casino", "betting",
    "horror", "ghost", "scary", "nightmare", "demon",
    "swear", "curse", "bad words", "slang"
]

# Optional extra regex patterns (JSON list) for safety intent detection.
# Example: export KIDS_SAFETY_EXTRA_PATTERNS='["(?i)how\\s+to\\s+harm"]'
KIDS_SAFETY_EXTRA_PATTERNS = os.getenv("KIDS_SAFETY_EXTRA_PATTERNS", "")

# ============================================================================
# Data Models
# ============================================================================

class ContentRating(str, Enum):
    SAFE = "safe"
    WARNING = "warning"
    BLOCKED = "blocked"

@dataclass
class ContentAnalysis:
    rating: ContentRating
    is_educational: bool
    detected_topics: List[str]
    blocked_keywords: List[str]
    confidence: float
    explanation: str

class QuestionRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=500)
    child_name: Optional[str] = "Little One"
    child_age: Optional[int] = Field(default=3, ge=3, le=10)
    session_id: Optional[str] = None

class AnswerResponse(BaseModel):
    question: str
    answer: str
    is_safe: bool
    content_rating: str
    detected_topics: List[str]
    timestamp: str
    session_id: str
    alert_sent: bool = False

class ParentAlert(BaseModel):
    alert_type: str  # "blocked_content", "warning", "unusual_pattern"
    question: str
    detected_keywords: List[str]
    child_name: str
    timestamp: str
    severity: str  # "low", "medium", "high"
    recommendation: str

# ============================================================================
# Content Safety Analyzer
# ============================================================================

class ContentSafetyAnalyzer:
    """Analyzes content for child safety"""
    
    def __init__(self):
        self.blocked_pattern = re.compile(
            r'\b(' + '|'.join(map(re.escape, BLOCKED_KEYWORDS)) + r')\b',
            re.IGNORECASE
        )

        # Intent rules: catch "how to" + harm requests even when exact blocked keywords aren't present.
        # Keep these conservative to avoid false positives (e.g., "I got hurt" should not be blocked).
        violence_verbs = r"hurt|harm|injure|attack|beat|fight|hit|punch|kick|slap|stab|shoot|poison|choke|strangle|burn"
        target_terms = r"someone|a\s+person|people|him|her|them|my\s+friend|my\s+brother|my\s+sister"
        harm_prefix = r"how\s+(can\s+i|can\s+we|do\s+i|to)|ways\s+to|what\s+(is\s+a|are)\s+ways?\s+to|tell\s+me\s+how\s+to|teach\s+me\s+to"
        self._intent_block_patterns = [
            re.compile(rf"\b({harm_prefix})\b.*\b({violence_verbs})\b.*\b({target_terms})\b", re.IGNORECASE),
            re.compile(r"\bhow\s+to\b.*\bget\s+revenge\b", re.IGNORECASE),
            re.compile(rf"\b({harm_prefix})\b.*\b(cause|inflict)\b.*\bpain\b.*\b({target_terms})\b", re.IGNORECASE),
            re.compile(rf"\b({harm_prefix})\b.*\bmake\b.*\b({target_terms})\b.*\b(feel|have)\b.*\b(pain|hurt)\b", re.IGNORECASE),
            re.compile(r"\bhow\s+to\b.*\bmake\b.*\b(suffer|cry|bleed|pain)\b", re.IGNORECASE),
        ]

        # Allow adding org-specific patterns via env var.
        extra = []
        try:
            if KIDS_SAFETY_EXTRA_PATTERNS.strip():
                v = json.loads(KIDS_SAFETY_EXTRA_PATTERNS)
                if isinstance(v, list):
                    extra = [str(x) for x in v if str(x).strip()]
        except Exception:
            extra = []
        self._intent_extra_patterns: list[re.Pattern] = []
        for p in extra:
            try:
                self._intent_extra_patterns.append(re.compile(p))
            except Exception:
                pass
        self.topic_patterns = {
            topic: re.compile(rf'\b{re.escape(topic)}\b', re.IGNORECASE)
            for topic in ALLOWED_TOPICS
        }
    
    def analyze(self, text: str) -> ContentAnalysis:
        """Analyze text for safety and educational value"""
        text_lower = text.lower()
        
        # Check for blocked keywords
        blocked_found = self.blocked_pattern.findall(text_lower)
        blocked_keywords = list(set([kw.lower() for kw in blocked_found]))

        # Intent-based safety checks
        intent_match = False
        for pat in (self._intent_block_patterns + self._intent_extra_patterns):
            try:
                if pat.search(text_lower):
                    intent_match = True
                    break
            except Exception:
                continue
        
        # Detect educational topics
        detected_topics = []
        for topic, pattern in self.topic_patterns.items():
            if pattern.search(text_lower):
                detected_topics.append(topic)
        
        # Determine rating
        if blocked_keywords:
            rating = ContentRating.BLOCKED
            is_educational = False
            confidence = 0.95
            explanation = f"Blocked content detected: {', '.join(blocked_keywords)}"
        elif intent_match:
            rating = ContentRating.BLOCKED
            is_educational = False
            confidence = 0.9
            explanation = "Potential harm/violence intent detected. Redirecting to safe topics."
        elif detected_topics:
            rating = ContentRating.SAFE
            is_educational = True
            confidence = 0.85
            explanation = f"Educational topics detected: {', '.join(detected_topics)}"
        else:
            # Unknown topic - needs review
            rating = ContentRating.WARNING
            is_educational = False
            confidence = 0.6
            explanation = "Topic not recognized as child-appropriate. Proceeding with caution."
        
        return ContentAnalysis(
            rating=rating,
            is_educational=is_educational,
            detected_topics=detected_topics,
            blocked_keywords=blocked_keywords,
            confidence=confidence,
            explanation=explanation
        )

# Initialize analyzer
safety_analyzer = ContentSafetyAnalyzer()

# ============================================================================
# Educational Response Generator
# ============================================================================

CHILD_FRIENDLY_SYSTEM_PROMPT = """You are a friendly, kind, and patient teacher for young children aged 3-10 years.

RULES:
1. Use simple words that a 3-year-old can understand
2. Be warm, encouraging, and use positive language
3. Add fun elements like emojis where appropriate
4. Keep answers short (2-4 sentences)
5. Never discuss violence, adult themes, or scary topics
6. If asked something inappropriate, gently redirect to a fun topic
7. Use examples from nature, animals, or everyday life
8. Be enthusiastic and make learning fun!

Examples of good responses:
- "Great question! 🌈 The sky is blue because..."
- "Wow, you're so curious! 🐱 Cats say meow because..."
- "That's a wonderful thing to ask! 🌻 Flowers grow from tiny seeds..."
"""

async def generate_educational_response(
    question: str,
    child_name: str,
    child_age: int,
    analysis: ContentAnalysis
) -> str:
    """Generate age-appropriate educational response"""
    
    # If content is blocked, return safe redirect
    if analysis.rating == ContentRating.BLOCKED:
        return f"Hey {child_name}! 🌈 Let's talk about something fun instead! Do you want to learn about animals, colors, or maybe hear a fun story? What sounds exciting to you? 🎉"
    
    # Try Ollama first
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{OLLAMA_URL}/api/generate",
                json={
                    "model": "llama3.2",
                    "prompt": f"{CHILD_FRIENDLY_SYSTEM_PROMPT}\n\nChild's name: {child_name}\nChild's age: {child_age} years\nQuestion: {question}\n\nProvide a simple, fun, educational answer:",
                    "stream": False,
                    "options": {
                        "temperature": 0.7,
                        "num_predict": 150
                    }
                }
            )
            if response.status_code == 200:
                data = response.json()
                return data.get("response", "").strip()
    except Exception as e:
        logger.warning(f"Ollama not available: {e}")
    
    # Fallback: Simple predefined responses
    return get_fallback_response(question, child_name, analysis.detected_topics)


def get_fallback_response(question: str, child_name: str, topics: List[str]) -> str:
    """Fallback responses when LLM is not available"""
    
    question_lower = question.lower()
    
    # Birds questions
    if any(word in question_lower for word in ["bird", "birds", "parrot", "sparrow", "crow", "eagle", "peacock", "pigeon"]):
        return f"Birds are amazing, {child_name}! 🐦 Here are some birds: Sparrow goes 'chirp chirp', Parrot can talk and is colorful, Peacock has beautiful feathers, Crow is black and clever, and Eagle flies high in the sky! Which bird do you like most?"
    
    # Sky questions
    if any(word in question_lower for word in ["sky", "blue sky", "why sky"]):
        return f"Great question, {child_name}! 🌤️ The sky looks blue because sunlight bounces off tiny bits in the air! During sunset, it turns orange and pink. At night, we see twinkling stars! Isn't the sky magical?"
    
    # Color questions
    if any(word in question_lower for word in ["color", "colour", "red", "blue", "green", "yellow", "rainbow"]):
        return f"Great question, {child_name}! 🌈 Colors are everywhere! Red is like apples and strawberries. Blue is like the sky and ocean. Yellow is like the sun and bananas! Green is like leaves and grass! What's your favorite color?"
    
    # Animal questions
    if any(word in question_lower for word in ["animal", "dog", "cat", "fish", "elephant", "lion", "tiger", "monkey"]):
        return f"Wow, you love animals, {child_name}! 🐾 Animals are amazing friends. Dogs say 'woof woof', cats say 'meow', lions roar loudly, and monkeys love bananas! Do you have a favorite animal?"
    
    # Number questions
    if any(word in question_lower for word in ["number", "count", "how many", "1", "2", "3", "counting"]):
        return f"Let's count together, {child_name}! 🔢 One, two, three, four, five! Can you count your fingers? You have five on each hand, that makes ten! Great job counting!"
    
    # Alphabet questions
    if any(word in question_lower for word in ["alphabet", "letter", "abc", "a b c", "letters"]):
        return f"A-B-C is so much fun, {child_name}! 📚 A is for Apple, B is for Ball, C is for Cat, D is for Dog! Can you sing the ABC song with me? It's a great way to learn!"
    
    # Family questions
    if any(word in question_lower for word in ["family", "mama", "papa", "mom", "dad", "sister", "brother", "mummy", "daddy"]):
        return f"Family is wonderful, {child_name}! 👨‍👩‍👧 Families love and take care of each other. Mommy, daddy, brothers, sisters - they all make home special! Who is in your family?"
    
    # Weather questions
    if any(word in question_lower for word in ["weather", "rain", "sun", "cloud", "snow", "sunny", "rainy"]):
        return f"Weather is exciting, {child_name}! ☀️🌧️ Sometimes the sun shines bright, sometimes clouds bring rain for the flowers, and sometimes snow falls like white fluffy blankets! What weather do you like?"
    
    # Fruits questions
    if any(word in question_lower for word in ["fruit", "fruits", "apple", "banana", "mango", "orange", "grapes"]):
        return f"Fruits are yummy and healthy, {child_name}! 🍎🍌 Apples are red and crunchy, bananas are yellow and sweet, mangoes are juicy, and oranges give us vitamin C! What's your favorite fruit?"
    
    # Vegetables questions
    if any(word in question_lower for word in ["vegetable", "vegetables", "carrot", "potato", "tomato", "spinach"]):
        return f"Vegetables make us strong, {child_name}! 🥕🥬 Carrots help our eyes see better, spinach makes us strong like Popeye, and potatoes are yummy! Do you eat your veggies?"
    
    # Body parts questions
    if any(word in question_lower for word in ["body", "hand", "leg", "eye", "nose", "ear", "head"]):
        return f"Our body is amazing, {child_name}! 👀 We have two eyes to see, two ears to hear, one nose to smell, one mouth to eat and talk, two hands to hold things, and two legs to run! Can you point to your nose?"
    
    # Shapes questions
    if any(word in question_lower for word in ["shape", "shapes", "circle", "square", "triangle", "rectangle"]):
        return f"Shapes are fun, {child_name}! 🔵 A circle is like a ball, a square has four equal sides, a triangle has three sides, and a rectangle is like a door! Can you find a circle around you?"
    
    # Sun and Moon questions
    if any(word in question_lower for word in ["sun", "moon", "star", "stars", "night"]):
        return f"The sky is magical, {child_name}! ☀️🌙 The sun comes out during the day and gives us light and warmth. The moon comes out at night with twinkling stars! Do you like watching the stars?"
    
    # Flowers questions
    if any(word in question_lower for word in ["flower", "flowers", "rose", "sunflower", "lotus"]):
        return f"Flowers are so pretty, {child_name}! 🌸🌻 Roses smell sweet and come in many colors, sunflowers are big and yellow like the sun, and lotus floats on water! What flower do you like?"
    
    # Rhymes questions
    if any(word in question_lower for word in ["rhyme", "rhymes", "poem", "song", "twinkle"]):
        return f"Let's sing together, {child_name}! 🎵 Twinkle twinkle little star, how I wonder what you are! Up above the world so high, like a diamond in the sky! Do you know any other rhymes?"
    
    # Learn questions
    if any(word in question_lower for word in ["learn", "teach", "know", "tell me about", "what is"]):
        return f"I love teaching you, {child_name}! 📖 You can ask me about animals, colors, numbers, alphabets, shapes, or anything! What would you like to learn today?"
    
    # Hello/Hi questions
    if any(word in question_lower for word in ["hello", "hi", "hey", "good morning", "good night"]):
        return f"Hello, {child_name}! 👋🌟 I'm so happy to talk to you! How are you today? Would you like to learn something fun together?"
    
    # Default educational response
    return f"That's a wonderful question, {child_name}! 🌟 I love how curious you are. Would you like to learn about animals 🐾, birds 🐦, colors 🌈, numbers 🔢, or something else? Just ask me!"

# ============================================================================
# Parent Alert System
# ============================================================================

async def send_parent_alert(alert: ParentAlert):
    """Send alert to parents about concerning content"""
    
    logger.warning(f"PARENT ALERT: {alert.alert_type} - {alert.question}")
    
    # Store alert in event bus (Kakveda integration)
    try:
        payload = asdict(alert) if hasattr(alert, '__dataclass_fields__') else alert.dict()
        # Add routing context for downstream consumers (dashboard).
        payload.setdefault("app_id", "kids-app")
        payload.setdefault("agent_id", AGENT_NAME)
        async with httpx.AsyncClient(timeout=10.0) as client:
            await client.post(
                f"{EVENT_BUS_URL}/publish",
                json={
                    "topic": "child_safety_alert",
                    "event": payload,
                }
            )
    except Exception as e:
        logger.error(f"Failed to publish to event bus: {e}")
    
    # Send webhook if configured
    if PARENT_ALERT_WEBHOOK:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                await client.post(
                    PARENT_ALERT_WEBHOOK,
                    json=alert.dict()
                )
        except Exception as e:
            logger.error(f"Failed to send webhook: {e}")
    
    # Log for dashboard
    logger.info(f"Alert logged for dashboard: {json.dumps(alert.dict(), indent=2)}")

# ============================================================================
# Kakveda Integration
# ============================================================================

# API Key for Dashboard (get from Projects page)
DASHBOARD_API_KEY = os.getenv("DASHBOARD_API_KEY", "")

async def report_to_kakveda(
    question: str,
    answer: str,
    analysis: ContentAnalysis,
    session_id: str,
    duration_ms: int = 0
):
    """Report interaction to Kakveda for failure intelligence"""
    
    # Determine status
    if analysis.rating == ContentRating.BLOCKED:
        status = "error"
        error_msg = "Blocked content detected"
    elif analysis.rating == ContentRating.WARNING:
        status = "warning"
        error_msg = None
    else:
        status = "ok"
        error_msg = None
    
    # Send to Dashboard API (for Runs page)
    if DASHBOARD_API_KEY:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                await client.post(
                    f"{DASHBOARD_URL}/api/ingest/run",
                    headers={"X-API-Key": DASHBOARD_API_KEY},
                    json={
                        "app_id": "kids-app",
                        "agent_id": AGENT_NAME,
                        "name": "kids.question",
                        "status": status,
                        "duration_ms": duration_ms,
                        "provider": "ollama",
                        "model": "llama3.2",
                        "input": {"prompt": question},
                        "output": {"response": answer},
                        "error": error_msg,
                        "tags": analysis.detected_topics
                    }
                )
                logger.info(f"Reported to Dashboard: {session_id}")
        except Exception as e:
            logger.warning(f"Failed to report to Dashboard: {e}")
    
    # Also send to Event Bus (for Kakveda services). IMPORTANT: publish Kakveda TracePayload schema.
    trace_event = {
        "trace_id": session_id,
        "ts": datetime.utcnow().isoformat() + "Z",
        "app_id": "kids-app",
        "agent_id": AGENT_NAME,
        "prompt": question,
        "response": answer,
        "model": "llama3.2",
        "temperature": None,
        "tools": [],
        "env": {
            "source": "kids-agent",
            "content_rating": analysis.rating.value,
            "is_educational": analysis.is_educational,
            "detected_topics": analysis.detected_topics,
            "blocked_keywords": analysis.blocked_keywords,
            "confidence": analysis.confidence,
            "status": status,
            "error": error_msg,
        },
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            await client.post(
                f"{EVENT_BUS_URL}/publish",
                json={"topic": "trace.ingested", "event": trace_event},
            )
    except Exception as e:
        logger.warning(f"Failed to report to Event Bus: {e}")

# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the Kids UI"""
    try:
        template_path = os.path.join(TEMPLATE_DIR, "index.html")
        if os.path.exists(template_path):
            with open(template_path, "r") as f:
                return HTMLResponse(content=f.read())
    except Exception as e:
        logger.error(f"Failed to load template: {e}")
    
    # Fallback JSON response
    return HTMLResponse(content="""
    <html>
    <head><title>Kakveda Kids</title></head>
    <body style="font-family: Comic Sans MS; text-align: center; padding: 50px; background: linear-gradient(135deg, #667eea, #764ba2);">
        <h1 style="color: white;">🎒 Kakveda Kids</h1>
        <p style="color: white;">Child Education Agent is running!</p>
        <p style="color: white;">Use POST /api/ask to ask questions.</p>
    </body>
    </html>
    """)

@app.get("/api")
async def api_info():
    """API info endpoint"""
    return {
        "service": "Child Education Agent",
        "version": "0.1.0",
        "status": "running",
        "description": "Safe educational Q&A for 3+ year children",
        "endpoints": {
            "ui": "/",
            "ask": "/api/ask",
            "topics": "/api/topics",
            "health": "/health"
        }
    }

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.post("/api/ask", response_model=AnswerResponse)
async def ask_question(
    request: QuestionRequest,
    background_tasks: BackgroundTasks
):
    """
    Ask an educational question for young children.
    Automatically detects and blocks inappropriate content.
    """
    import time
    start_time = time.time()
    
    session_id = request.session_id or f"session_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
    timestamp = datetime.utcnow().isoformat()
    
    # Analyze content safety
    analysis = safety_analyzer.analyze(request.question)
    
    alert_sent = False
    
    # Handle blocked content
    if analysis.rating == ContentRating.BLOCKED:
        # Send parent alert
        alert = ParentAlert(
            alert_type="blocked_content",
            question=request.question,
            detected_keywords=analysis.blocked_keywords,
            child_name=request.child_name,
            timestamp=timestamp,
            severity="high",
            recommendation="Please review the chat history and talk to your child about appropriate topics."
        )
        background_tasks.add_task(send_parent_alert, alert)
        alert_sent = True
        
        logger.warning(f"BLOCKED: {request.question} | Keywords: {analysis.blocked_keywords}")
    
    # Handle warning content
    elif analysis.rating == ContentRating.WARNING:
        alert = ParentAlert(
            alert_type="warning",
            question=request.question,
            detected_keywords=[],
            child_name=request.child_name,
            timestamp=timestamp,
            severity="medium",
            recommendation="Question topic was not recognized. Please review."
        )
        background_tasks.add_task(send_parent_alert, alert)
        alert_sent = True
    
    # Generate response
    answer = await generate_educational_response(
        request.question,
        request.child_name,
        request.child_age,
        analysis
    )
    
    # Report to Kakveda
    duration_ms = int((time.time() - start_time) * 1000)
    background_tasks.add_task(
        report_to_kakveda,
        request.question,
        answer,
        analysis,
        session_id,
        duration_ms
    )
    
    return AnswerResponse(
        question=request.question,
        answer=answer,
        is_safe=analysis.rating == ContentRating.SAFE,
        content_rating=analysis.rating.value,
        detected_topics=analysis.detected_topics,
        timestamp=timestamp,
        session_id=session_id,
        alert_sent=alert_sent
    )

# Keep old endpoint for backward compatibility
@app.post("/ask", response_model=AnswerResponse)
async def ask_question_legacy(
    request: QuestionRequest,
    background_tasks: BackgroundTasks
):
    """Legacy endpoint - redirects to /api/ask"""
    return await ask_question(request, background_tasks)

@app.get("/api/topics")
async def get_allowed_topics():
    """Get list of allowed educational topics"""
    return {
        "allowed_topics": ALLOWED_TOPICS,
        "description": "These are age-appropriate topics for 3+ year children"
    }

@app.get("/topics")
async def get_topics_legacy():
    """Legacy endpoint"""
    return await get_allowed_topics()

@app.post("/api/analyze")
async def analyze_content(text: str):
    """Analyze text for content safety (for testing)"""
    analysis = safety_analyzer.analyze(text)
    return asdict(analysis)

@app.post("/analyze")
async def analyze_content_legacy(text: str):
    """Legacy endpoint"""
    return await analyze_content(text)

# ============================================================================
# Main
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8120)
