# Kakveda Kids Agent - Setup Guide

This guide covers setting up the **Kakveda Kids Agent** in two modes:
1. **Standalone Mode** (default) - Works independently
2. **Integration Mode** - Connects to the main Kakveda v1.0 Enterprise stack

---

## 🚀 Quick Start (Standalone Mode)

For new customers who just want to run the Kids Agent independently:

```bash
cd kakveda-kids-agent
docker-compose up -d
```

That's it! The agent will:
- Start on port `8120`
- Use its own local Ollama instance for LLM inference
- Run completely independently

### Verify it's working:
```bash
curl http://localhost:8120/health
```

---

## 🔗 Advanced Setup (Integration with Kakveda Enterprise)

To connect the Kids Agent to the main Kakveda v1.0 Enterprise stack:

### Step 1: Ensure Kakveda Enterprise is running

```bash
cd kakveda-v1.0-enterprise
docker-compose up -d
```

Verify the network was created:
```bash
docker network ls | grep kakveda-v1.0-enterprise_default
```

### Step 2: Configure Kids Agent for integration

Create a `.env` file in the `kakveda-kids-agent` directory:

```bash
cat > .env << 'EOF'
# Enable integration with Kakveda Enterprise
KAKVEDA_EXTERNAL_NETWORK=true
KAKVEDA_NETWORK_NAME=kakveda-v1.0-enterprise_default

# Point to enterprise stack services
EVENT_BUS_URL=http://event-bus:8100
DASHBOARD_URL=http://dashboard:8110
DASHBOARD_API_KEY=your-api-key-here
AUTO_REGISTER=true

# Use enterprise's Ollama to share models
OLLAMA_URL=http://ollama:11434

# Agent identity
AGENT_NAME=kakveda-kids-agent
AGENT_BASE_URL=http://kakveda-kids:8120
EOF
```

### Step 3: Start the Kids Agent

```bash
docker-compose up -d
```

### Step 4: Verify integration

Check that the agent registered in Kakveda:
```bash
curl http://localhost:8110/agents | grep kakveda-kids
```

---

## 📋 Environment Variables

See `.env.example` for all available options.

### Key Variables:

| Variable | Purpose | Default |
|----------|---------|---------|
| `KAKVEDA_EXTERNAL_NETWORK` | Connect to external Kakveda network | `false` |
| `KAKVEDA_NETWORK_NAME` | Name of external network | `kakveda-kids-network` |
| `EVENT_BUS_URL` | Failure event bus endpoint | `http://event-bus:8100` |
| `DASHBOARD_URL` | Kakveda dashboard URL | `http://dashboard:8110` |
| `DASHBOARD_API_KEY` | API key for auto-registration | (empty) |
| `AUTO_REGISTER` | Auto-register agent on startup | `false` |
| `AGENT_NAME` | Agent name in dashboard | `kakveda-kids-agent` |
| `AGENT_BASE_URL` | Agent's public URL | `http://kakveda-kids:8120` |
| `OLLAMA_URL` | LLM inference endpoint | `http://kids-ollama:11434` |

---

## 🐛 Troubleshooting

### Error: "Network kakveda-v1.0-enterprise_default could not be found"

**Cause**: Integration mode is enabled but the Kakveda Enterprise network doesn't exist.

**Fix - Option A (Standalone mode)**:
```bash
# Don't set KAKVEDA_EXTERNAL_NETWORK or set it to false
unset KAKVEDA_EXTERNAL_NETWORK
docker-compose down
docker-compose up -d
```

**Fix - Option B (Create network manually)**:
```bash
docker network create kakveda-v1.0-enterprise_default
docker-compose down
docker-compose up -d
```

**Fix - Option C (Start Kakveda Enterprise first)**:
```bash
cd ../kakveda-v1.0-enterprise
docker-compose up -d
cd ../kakveda-kids-agent
docker-compose up -d
```

### Port already in use

If port `8120` is already in use, expose a different port:
```bash
# Edit docker-compose.yml
# Change:   - "8120:8120"
# To:       - "9120:8120"
docker-compose up -d
```

Then access the agent at `http://localhost:9120`

### Ollama not responding

Verify the Ollama service:
```bash
# If using standalone Ollama
docker-compose exec kids-ollama ollama list

# If using enterprise Ollama
docker-compose exec -T kids-ollama curl http://ollama:11434/api/version
```

---

## 🎯 Use Cases

### New Customer (No Enterprise stack needed)
```bash
cd kakveda-kids-agent
docker-compose up -d
# Done! Agent is live at http://localhost:8120
```

### Existing Kakveda Enterprise Customer
```bash
# In kakveda-v1.0-enterprise folder
docker-compose up -d

# In kakveda-kids-agent folder
echo "KAKVEDA_EXTERNAL_NETWORK=true" > .env
echo "KAKVEDA_NETWORK_NAME=kakveda-v1.0-enterprise_default" >> .env
echo "AUTO_REGISTER=true" >> .env
docker-compose up -d
```

### Air-gapped / No Enterprise Stack
```bash
cd kakveda-kids-agent
# Don't set any integration variables
docker-compose up -d
# Agent runs completely standalone with local Ollama
```

---

## 📞 Support

For issues or questions:
1. Check logs: `docker-compose logs -f kakveda-kids`
2. Verify network: `docker network ls`
3. Check service health: `curl http://localhost:8120/health`
