import { useMemo, useState } from 'react';
import { Sparkles, MessageSquare, Heart, Database } from 'lucide-react';
import ChatWindow from './components/ChatWindow.jsx';
import CallMode from './components/CallMode.jsx';

function uid() { return crypto.randomUUID ? crypto.randomUUID() : String(Date.now()) + Math.random(); }

export default function App() {
  const [started, setStarted] = useState(false);
  const [calling, setCalling] = useState(false);
  const userId = useMemo(() => {
    let id = localStorage.getItem('emotion_user_id');
    if (!id) { id = 'user-' + uid().slice(0, 8); localStorage.setItem('emotion_user_id', id); }
    return id;
  }, []);
  const sessionId = useMemo(() => 'sess-' + uid(), []);

  if (!started) {
    return (
      <div className="page"><div className="modal">
        <h1>Conversation Workspace</h1>
        <p>A focused AI space for emotionally aware conversations, contextual memory, and safety-first support.</p>
        <div className="feature"><MessageSquare size={16} /><div><b>Real Conversation</b><small>Natural, thoughtful dialogue tailored to your needs</small></div></div>
        <div className="feature"><Heart size={16} /><div><b>Empathetic Support</b><small>Understanding your feelings and responding with care</small></div></div>
        <div className="feature"><Database size={16} /><div><b>Remember Context</b><small>I remember our conversations to give better help</small></div></div>
        <button className="start" onClick={() => setStarted(true)}><Sparkles size={14} /> Start Session</button>
      </div></div>
    );
  }
  return (
    <div className="page">
      {calling
        ? <CallMode userId={userId} sessionId={sessionId} onEnd={() => setCalling(false)} />
        : <ChatWindow userId={userId} sessionId={sessionId} onCall={() => setCalling(true)} />}
    </div>
  );
}
