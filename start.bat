@echo off
cd /d "%~dp0"
start "Backend" cmd /k "venv\Scripts\activate && cd backend && python -m uvicorn app:app --reload --port 8000"
start "Frontend" cmd /k "cd emotion-chatbot-frontend && npm run dev"
timeout /t 6 >nul
start http://localhost:5173