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

## 🔗 Integration with Kakveda-v1.0

To connect Kakveda Kids Agent with Kakveda's failure intelligence platform:

### Step 1: Start Kakveda-v1.0 Services

```bash
cd /path/to/kakveda/kakveda-v1.0
docker-compose up -d event-bus gfkb pattern-detector failure-classifier health-scoring dashboard ollama
```

### Step 2: Build Kakveda Kids Agent

```bash
cd /path/to/kakveda-kids-agent
docker build -t kakveda-kids .
```

### Step 3: Run Kids Agent on Kakveda Network

```bash
docker run -d \
  --name kakveda-kids-agent \
  --network kakveda-v10_default \
  -p 8122:8120 \
  -e OLLAMA_URL=http://ollama:11434 \
  -e EVENT_BUS_URL=http://event-bus:8100 \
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

Apache 2.0

---

## 👨‍💻 Author

**Prateek Chaudhary**
- Website: https://kakveda.com
- GitHub: https://github.com/prateekdevisingh
- LinkedIn: https://linkedin.com/in/prateek123

---

## 🔗 Related Projects

- [Kakveda](https://github.com/prateekdevisingh/kakveda) - LLM Failure Intelligence Platform
