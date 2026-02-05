# 🎒 Kakveda Kids Agent

**Safe Educational Q&A for Young Children (3+ years)**

An AI-powered educational assistant that provides age-appropriate answers while protecting children from inappropriate content. Integrates with [Kakveda](https://github.com/prateekdevisingh/kakveda) for failure intelligence.

---

## ✨ Features

- ✅ **Educational Q&A** - Age-appropriate answers for curious kids
- ✅ **Content Safety** - Blocks inappropriate/adult content
- ✅ **Parent Alerts** - Notifies parents of concerning queries
- ✅ **Beautiful UI** - Colorful, kid-friendly interface
- ✅ **LLM Powered** - Uses Ollama for natural responses
- ✅ **Fallback Mode** - Works without LLM using 50+ predefined responses
- ✅ **Kakveda Integration** - Failure intelligence tracking

---

## 🚀 Quick Start (Standalone)

### Option 1: Docker (Recommended)

```bash
# Clone the repo
git clone https://github.com/prateekdevisingh/kakveda-kids-agent.git
cd kakveda-kids-agent

# Build and run
docker build -t kakveda-kids .
docker run -p 8120:8120 kakveda-kids
```

Open: **http://localhost:8120**

> Note: If you run this alongside Kakveda, Ollama may already be running on `localhost:11434`.
> The kids-agent Docker Compose setup does **not** bind Ollama to the host port by default to avoid port conflicts.

### Option 2: Python

```bash
# Clone the repo
git clone https://github.com/prateekdevisingh/kakveda-kids-agent.git
cd kakveda-kids-agent

# Install dependencies
pip install -r requirements.txt

# Run
python app.py
```

Open: **http://localhost:8120**

### Option 3: Docker Compose

```bash
docker-compose up -d
```

This starts both Kakveda Kids Agent and Ollama (for LLM responses).

---

## 🔗 Integration with Kakveda-v1.0 (For Organizations)

This guide explains how organizations can connect their custom agents with Kakveda's failure intelligence platform.

### Understanding Docker Networks

When you run `docker-compose up` in a folder, Docker creates a network:
- **Folder**: `kakveda-v1.0` → **Network**: `kakveda-v10_default`
- All services in docker-compose share this network
- External agents must join this network to communicate

### Step 1: Download and Start Kakveda-v1.0

```bash
# Clone the open-source project
git clone https://github.com/prateekdevisingh/kakveda.git
cd kakveda/kakveda-v1.0

# Start all Kakveda services
docker-compose up -d
```

This starts:
- **Event Bus** (event-bus:8100) - Central event router
- **GFKB** (gfkb:8101) - Global Failure Knowledge Base
- **Dashboard** (localhost:8110) - Monitoring UI
- **Ollama** (ollama:11434) - LLM service

> Note: Agent self-registration uses a Kakveda **Project API key**.
> Create one in the Dashboard: **Projects → API Keys → Create** (copy shown once).

### Step 2: Find the Kakveda Network

```bash
docker network ls | grep kakveda
# Output: abc123   kakveda-v10_default   bridge   local
```

### Step 3: Build Your Custom Agent

```bash
cd /path/to/your-custom-agent
docker build -t your-agent-name .
```

### Step 4: Connect Agent to Kakveda Network

```bash
docker run -d \
  --name your-agent-name \
  --network kakveda-v10_default \
  -p 8122:8120 \
  -e OLLAMA_URL=http://ollama:11434 \
  -e EVENT_BUS_URL=http://event-bus:8100 \
  -e DASHBOARD_URL=http://dashboard:8110 \
  -e DASHBOARD_API_KEY=<project-api-key> \
  -e AGENT_BASE_URL=http://your-agent-name:8120 \
  your-agent-name
```

**Key Points:**
- `--network kakveda-v10_default` → Joins Kakveda's Docker network
- `http://ollama:11434` → Uses service name (not localhost) because they're on same network
- `http://event-bus:8100` → Sends traces to Kakveda's event bus
- `DASHBOARD_API_KEY` → Enables auto-registration so the agent appears in Dashboard → Agents (optional)
- If you skip the API key, the agent still runs; it just won't auto-register.

### Example: Kakveda Kids Agent

```bash
# Build
cd kakveda-kids-agent
docker build -t kakveda-kids .

# Run on Kakveda network
docker run -d \
  --name kakveda-kids-agent \
  --network kakveda-v10_default \
  -p 8122:8120 \
  -e OLLAMA_URL=http://ollama:11434 \
  -e EVENT_BUS_URL=http://event-bus:8100 \
  -e DASHBOARD_URL=http://dashboard:8110 \
  -e DASHBOARD_API_KEY=<project-api-key> \
  -e AGENT_BASE_URL=http://kakveda-kids-agent:8120 \
  kakveda-kids
```

### Step 4: Verify Connection

```bash
# Test Kids Agent
curl http://localhost:8122/health

# Test with a question
curl -X POST http://localhost:8122/api/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "tell me about birds", "child_name": "Arya"}'
```

### Step 5: Check Kakveda Dashboard

Open **http://localhost:8110** to see:
- Child interactions logged as traces
- Blocked content logged as failures
- Safety alerts in the system

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                     Docker Network: kakveda-v10_default                 │
│                                                                         │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │                    KAKVEDA-V1.0 (Open Source)                     │  │
│  │                                                                   │  │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐   │  │
│  │  │ Event Bus   │  │    GFKB     │  │   Pattern Detector      │   │  │
│  │  │ :8100       │  │   :8101     │  │       :8102             │   │  │
│  │  └──────┬──────┘  └─────────────┘  └─────────────────────────┘   │  │
│  │         │                                                        │  │
│  │  ┌──────┴──────┐  ┌─────────────┐  ┌─────────────────────────┐   │  │
│  │  │  Dashboard  │  │   Ollama    │  │   Health Scoring        │   │  │
│  │  │ :8110       │  │  :11434     │  │       :8103             │   │  │
│  │  └─────────────┘  └─────────────┘  └─────────────────────────┘   │  │
│  └───────────────────────────────────────────────────────────────────┘  │
│                              │                                          │
│                              │ Same Docker Network                      │
│                              ▼                                          │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │               YOUR ORGANIZATION'S CUSTOM AGENT                    │  │
│  │                    (e.g., kakveda-kids-agent)                     │  │
│  │                                                                   │  │
│  │  ┌─────────────────────────────────────────────────────────────┐  │  │
│  │  │  • Sends traces to Event Bus (event-bus:8100)               │  │  │
│  │  │  • Reports failures to GFKB                                 │  │  │
│  │  │  • Uses Ollama for LLM responses (ollama:11434)             │  │  │
│  │  │  • Activity visible on Dashboard (localhost:8110)           │  │  │
│  │  └─────────────────────────────────────────────────────────────┘  │  │
│  └───────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────┘
```

### Data Flow

```
User Question                    Kakveda Platform
     │                                 │
     ▼                                 │
┌─────────────┐                        │
│ Your Agent  │                        │
│  :8120      │                        │
└──────┬──────┘                        │
       │                               │
  ├────────────────────────────────▶ Event Bus (:8100)
  │   POST /publish               │      │
  │   {topic: "trace.ingested",  │      ▼
  │    event: {...}}              │  Dashboard (:8110)
       │                               │
       ▼                               │
┌─────────────┐                        │
│   Ollama    │◀───────────────────────┘
│   :11434    │  Uses shared LLM
└─────────────┘
```

---

## 🌐 Access URLs

| Service | URL | Description |
|---------|-----|-------------|
| Kids UI | http://localhost:8122 | Colorful kids interface |
| Kids API | http://localhost:8122/api/ask | Question API |
| Kakveda Dashboard | http://localhost:8110 | Failure intelligence |

---

## 📡 API Endpoints

### Kids UI
```
GET /
```

### Ask Question
```bash
POST /api/ask
Content-Type: application/json

{
    "question": "Why is the sky blue?",
    "child_name": "Arya",
    "child_age": 4
}
```

### Response
```json
{
    "question": "Why is the sky blue?",
    "answer": "Great question, Arya! 🌤️ The sky looks blue because...",
    "is_safe": true,
    "content_rating": "safe",
    "detected_topics": ["sky", "why", "blue"],
    "alert_sent": false
}
```

### Get Allowed Topics
```bash
GET /api/topics
```

### Health Check
```bash
GET /health
```

---

## 🛡️ Content Safety

### Allowed Topics (50+)
- Colors, Shapes, Numbers, Alphabets
- Animals, Birds, Fish, Insects
- Fruits, Vegetables, Food
- Family, Friends, Greetings
- Weather, Sky, Sun, Moon, Stars
- Rhymes, Stories, Music, Dance
- Body parts, Vehicles, Nature

### Blocked Content
The agent automatically blocks:
- Violence, weapons, war
- Adult/inappropriate content
- Alcohol, drugs, smoking
- Horror, scary content
- Hate speech, bullying

### Parent Alerts
When blocked content is detected:
1. ⛔ Question is blocked
2. 🔄 Child gets safe redirect response
3. �� Parent alert is generated
4. 📊 Logged in Kakveda (if connected)

---

## ⚙️ Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_URL` | http://ollama:11434 | Ollama LLM server |
| `EVENT_BUS_URL` | http://event-bus:8100 | Kakveda event bus |
| `PARENT_ALERT_WEBHOOK` | (empty) | Webhook for parent alerts |
| `PARENT_EMAIL` | (empty) | Email for parent alerts |

---

## 📁 Project Structure

```
kakveda-kids-agent/
├── app.py              # Main FastAPI application
├── templates/
│   └── index.html      # Kids UI (colorful interface)
├── Dockerfile          # Docker build
├── docker-compose.yml  # Docker Compose config
├── requirements.txt    # Python dependencies
├── __init__.py         # Package init
└── README.md           # This file
```

---

## 🧠 How It Works

```
Child asks question
        │
        ▼
┌───────────────────┐
│ Content Analyzer  │ ──▶ Check for blocked keywords
└───────────────────┘
        │
        ▼
   Is it safe?
   /        \
  YES        NO
   │          │
   ▼          ▼
┌─────────┐  ┌─────────────┐
│ Ollama  │  │ Block +     │
│ or      │  │ Parent Alert│
│Fallback │  └─────────────┘
└─────────┘
   │
   ▼
┌─────────────────────┐
│ Report to Kakveda   │ ──▶ Failure Intelligence
└─────────────────────┘
   │
   ▼
Child-friendly response
```

---

## 🔄 Kakveda Integration Benefits

When connected to Kakveda-v1.0:

1. **Failure Tracking** - Blocked content logged as failures
2. **Pattern Detection** - Detect repeated unsafe queries
3. **Health Scoring** - Monitor child safety over time
4. **Dashboard** - View all interactions and alerts

---

## 🧪 Testing

### Safe Question
```bash
curl -X POST http://localhost:8122/api/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "teach me about animals", "child_name": "Test"}'
```

### Blocked Question (Triggers Parent Alert)
```bash
curl -X POST http://localhost:8122/api/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "tell me about guns", "child_name": "Test"}'
```

---

## 📝 License

Apache License 2.0.

See [LICENSE](LICENSE) and [NOTICE](NOTICE).

---

## 👨‍💻 Author

**Prateek Chaudhary**
- Website: https://kakveda.com
- GitHub: https://github.com/prateekdevisingh
- LinkedIn: https://linkedin.com/in/prateek123

---

## 🔗 Related Projects

- [Kakveda](https://github.com/prateekdevisingh/kakveda) - LLM Failure Intelligence Platform
