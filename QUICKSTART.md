# LocalMind Quick Start Guide

## Prerequisites Check

```bash
# Check Python
python3 --version  # Should be 3.8+

# Check Node.js
node --version     # Should be 16+

# Check Ollama
ollama --version   # Should be installed
```

## Installation Steps

### 1. Install Ollama (if not installed)

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

### 2. Pull the Model

```bash
ollama pull phi3:mini
```

### 3. Setup LocalMind

```bash
cd localmind
chmod +x setup.sh start.sh
./setup.sh
```

### 4. Start LocalMind

```bash
./start.sh
```

### 5. Open Browser

Navigate to: **http://localhost:3000**

## Manual Start (if scripts don't work)

### Backend

```bash
cd backend
source venv/bin/activate
python -m app.main
```

### Frontend (new terminal)

```bash
cd frontend
npm start
```

## Test API

```bash
# Health check
curl http://localhost:8000/health

# Chat test
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"messages": [{"role": "user", "content": "Hello!"}], "model": "phi3:mini"}'
```

## Troubleshooting

- **Ollama not found**: Install Ollama first
- **Port 8000 in use**: Change `API_PORT` in `backend/.env`
- **Port 3000 in use**: React will prompt to use another port
- **Memory issues**: Reduce batch sizes in `backend/.env`

## Next Steps

1. Upload a PDF/TXT file via the UI
2. Ask questions using the RAG tab
3. Chat with the AI using the Chat tab
4. Check `/health` endpoint for system status


