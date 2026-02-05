# Kakveda Kids-Agent v0.1.1 Release Notes
**Release Date:** 5 February 2026

## Overview
v0.1.1 is a **stability and integration release** focused on seamless integration with Kakveda v0.2.3. All networking and port-conflict issues have been resolved.

## Key Fixes

### ✅ Docker Network Integration
- Kids-agent now attaches to Kakveda's docker network (external reference: `kakveda-v10_default`)
- Service hostnames correctly resolve: `event-bus:8100`, `dashboard:8110`, `kids-ollama:11434`
- Enables seamless event publishing without DNS failures

### ✅ Port Conflict Resolution  
- Ollama service no longer binds to host port 11434
- Changed from `ports: "11434:11434"` to internal `expose: "11434"`
- Prevents "port already allocated" errors when Kakveda's Ollama is running

### ✅ Service Naming
- Local Ollama renamed from `ollama` → `kids-ollama` (avoids collision with Kakveda's Ollama)
- Container properly resolves via Docker network DNS

### ✅ Documentation
- Clarified integration steps with correct API key generation
- Event-bus publish endpoint corrected: `POST /publish` with payload `{topic, event}`
- Added troubleshooting for port conflicts and Ollama availability

## What Changed

### docker-compose.yml
- **Network Attachment**: Added external network `kakveda` (references `kakveda-v10_default`)
- **Environment Variables**: 
  - `EVENT_BUS_URL=http://event-bus:8100` (from `http://host.docker.internal:8100`)
  - `DASHBOARD_URL=http://dashboard:8110` (from `http://host.docker.internal:8110`)
  - `OLLAMA_URL=http://kids-ollama:11434` (from `http://ollama:11434`)
- **Ollama Service**: Renamed to `kids-ollama`, removed host port binding
- **Extra Hosts**: Added `host.docker.internal:host-gateway` for Linux compatibility

### README.md
- Integration section now includes API key generation workflow
- Event-bus endpoint corrected in code examples
- New section: "Running Alongside Kakveda" with port/network notes

## Verified Scenarios

✅ **Standalone Deployment (with Kakveda)**
- Both stacks run on same host without conflicts
- Kids-agent events publish to Kakveda event-bus
- Traces appear in Kakveda dashboard within seconds

✅ **Health Checks**
- `GET http://localhost:8120/health` returns `{"status":"healthy"}`
- Dashboard Agents page can ping kids-agent
- No DNS resolution failures

✅ **Auto-Registration**
- With `DASHBOARD_API_KEY` + `AUTO_REGISTER=true`, agent registers in dashboard
- Base URL automatically set to `http://kakveda-kids:8120`

## Breaking Changes
None. Fully compatible with Kakveda v0.2.3+.

## Installation & Testing

### Quick Start
```bash
# Ensure Kakveda is running first
cd /path/to/kakveda-v1.0
docker-compose up -d --build

# Then start kids-agent
cd /path/to/kakveda-kids-agent
export DASHBOARD_API_KEY='<your_api_key>'
export AUTO_REGISTER=true
docker-compose up -d --build

# Verify
docker ps | grep kakveda-kids
docker logs kakveda-kids-agent_kakveda-kids_1 | tail -20
```

### Test API
```bash
curl -s http://localhost:8120/api/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"Why is the sky blue?","child_name":"Aarav","child_age":6}'
```

### Check Dashboard Integration
1. Go to `http://localhost:8110`
2. Navigate to **Agents** page
3. Click **Health** on "kakveda-kids-agent" → should show ✓ healthy
4. Check **Runs** tab → filter by `app_id=kids-app` → should see recent traces

## Environment Variables

| Variable | Default | Purpose |
|----------|---------|---------|
| `EVENT_BUS_URL` | `http://event-bus:8100` | Kakveda event-bus endpoint |
| `DASHBOARD_URL` | `http://dashboard:8110` | Kakveda dashboard endpoint |
| `OLLAMA_URL` | `http://kids-ollama:11434` | Local Ollama or remote endpoint |
| `DASHBOARD_API_KEY` | (empty) | Project API key for registration |
| `AUTO_REGISTER` | `false` | Auto-register with dashboard on startup |
| `AGENT_NAME` | `kakveda-kids-agent` | Display name in agent registry |
| `AGENT_BASE_URL` | `http://kakveda-kids:8120` | Public URL for health checks |

## Commit History
- `f85bd0f`: Fix standalone kids-agent Docker network integration with Kakveda
- `295d2a1`: Fix Ollama port conflict in compose
- `5fad67e`: Fix LICENSE to standard Apache 2.0 text

## Known Limitations
- Ollama model must be pre-pulled on host (or use remote endpoint via `OLLAMA_URL`)
- Docker network name must match Kakveda's default (`kakveda-v10_default`); override with `KAKVEDA_NETWORK_NAME` env var

## License
Apache License 2.0 (see LICENSE file)

## Contributors
- Prateek Chaudhary

---

**Status**: ✅ Production Ready  
**Tested On**: Linux (Ubuntu), Docker Compose v1.29.2  
**Compatible With**: Kakveda v0.2.3+
