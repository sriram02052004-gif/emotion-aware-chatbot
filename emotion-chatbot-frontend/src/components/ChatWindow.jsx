import { useEffect, useRef, useState } from 'react';
import { Phone, Mic, Send, Trash2, Lightbulb } from 'lucide-react';
import Message from './Message.jsx';
import { sendMessage, resetSession } from '../api.js';
import { speak, useSpeechRecognition } from '../hooks/useSpeech.js';

const SUGGESTIONS = ['I am feeling overwhelmed today', 'I had a great day and feel excited', 'I am anxious about my exams'];

export default function ChatWindow({ userId, sessionId, onCall }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const endRef = useRef(null);
  const stt = useSpeechRecognition();

  useEffect(() => { endRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [messages]);
  useEffect(() => { if (stt.listening) setInput(stt.transcript); }, [stt.transcript, stt.listening]);

  async function send(text, voice = false) {
    const message = (text ?? input).trim();
    if (!message || busy) return;
    setInput(''); stt.setTranscript('');
    setMessages((m) => [...m, { role: 'user', text: message }]);
    setBusy(true);
    try {
      const data = await sendMessage({
        message, user_id: userId, session_id: sessionId,
        final_transcript: true, speaking_state: voice ? 'voice' : 'text',
      });
      setMessages((m) => [...m, {
        role: 'assistant', text: data.reply, meta: data,
        resources: data.resources, safety: data.safety_trigger,
      }]);
      if (voice) speak(data.reply);
    } catch {
      setMessages((m) => [...m, { role: 'assistant', text: 'Sorry, I could not reach the server. Please try again.' }]);
    } finally { setBusy(false); }
  }

  function toggleMic() {
    if (stt.listening) { stt.stop(); if (input.trim()) send(input, true); }
    else stt.start();
  }

  async function clear() {
    await resetSession(sessionId, userId).catch(() => {});
    setMessages([]);
  }

  return (
    <div className="card">
      <header className="head">
        <div><h2>Conversation Console</h2><small>Emotion-aware response engine</small></div>
        <div className="actions">
          <button className="pill" onClick={onCall}><Phone size={14} /> Call</button>
          <button className="icon" title="Tips"><Lightbulb size={14} /></button>
          {messages.length > 0 && <button className="pill" onClick={clear}><Trash2 size={14} /> Clear chat</button>}
        </div>
      </header>

      <div className="messages">
        {messages.length === 0 && (
          <div className="empty">
            <h3>Start your first message</h3>
            <p>Try: "I am feeling overwhelmed today" or "I had a great day" to see adaptive strategy responses.</p>
            <div className="chips">
              {SUGGESTIONS.map((s) => (<button key={s} className="chip" onClick={() => send(s)}>{s}</button>))}
            </div>
          </div>
        )}
        {messages.map((m, i) => <Message key={i} msg={m} />)}
        {busy && <div className="typing">Thinking...</div>}
        <div ref={endRef} />
      </div>

      {stt.listening && <div className="listening">● Listening... {stt.transcript}</div>}
      <footer className="composer">
        <input value={input} placeholder="Type your message and press Enter"
               onChange={(e) => setInput(e.target.value)}
               onKeyDown={(e) => e.key === 'Enter' && send()} />
        {stt.supported && <button className="icon dark" onClick={toggleMic} title="Voice input"><Mic size={16} /></button>}
        <button className="send" onClick={() => send()} disabled={busy || !input.trim()}><Send size={14} /> Send</button>
      </footer>
    </div>
  );
}
