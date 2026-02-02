# Kakveda Kids Agent 🎒

**Safe Educational Q&A for Young Children (3+ years)**

An AI-powered educational assistant that provides age-appropriate answers while protecting children from inappropriate content.

## Features

✅ **Educational Q&A** - Age-appropriate answers for curious kids  
✅ **Content Safety** - Blocks inappropriate/adult content  
✅ **Parent Alerts** - Notifies parents of concerning queries  
✅ **Beautiful UI** - Colorful, kid-friendly interface  
✅ **LLM Powered** - Uses Ollama for natural responses  
✅ **Fallback Mode** - Works without LLM using predefined responses  

## Quick Start

### Option 1: Run with Docker

```bash
docker build -t kakveda-kids .
docker run -p 8120:8120 kakveda-kids
```

Open: **http://localhost:8120**

### Option 2: Run with Python

```bash
pip install -r requirements.txt
python app.py
```

Open: **http://localhost:8120**

### Option 3: Run with Docker Compose

```bash
docker-compose up -d
```

Open: **http://localhost:8120**

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /` | Kids UI |
| `POST /api/ask` | Ask a question |
| `GET /api/topics` | Allowed topics |
| `GET /health` | Health check |

## Example API Call

```bash
curl -X POST http://localhost:8120/api/ask \
  -H "Content-Type: application/json" \
  -d '{
    "question": "Why is the sky blue?",
    "child_name": "Arya",
    "child_age": 4
  }'
```

## Environment Variables

```bash
OLLAMA_URL=http://localhost:11434
PARENT_ALERT_WEBHOOK=https://your-webhook.com
PARENT_EMAIL=parent@example.com
```

---

**Author:** Prateek Chaudhary  
**Website:** https://kakveda.com  
**License:** Apache 2.0
