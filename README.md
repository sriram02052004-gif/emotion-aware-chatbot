# Emotion-Aware Agentic AI Chatbot

FastAPI + Transformers (emotion) + Groq (Llama-3.3-70B) + SQLite memory + React/Vite UI.

## Setup
```bash
# 1. Backend
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                  # put your GROQ_API_KEY inside
cd backend
uvicorn app:app --reload --port 8000

# 2. Frontend (new terminal)
cd emotion-chatbot-frontend
npm install
npm run dev                                           # http://localhost:5173

# 3. Tests
cd backend && pytest -q
```
Free Groq key: https://console.groq.com
