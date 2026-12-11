import { useEffect, useRef, useState } from 'react';
import { sendMessage, getVoiceConfig } from '../api.js';
import { speak, stopSpeaking, useSpeechRecognition } from '../hooks/useSpeech.js';

export default function CallMode({ userId, sessionId, onEnd }) {
  const stt = useSpeechRecognition();
  const [seconds, setSeconds] = useState(0);
  const [status, setStatus] = useState('Connected');
  const [muted, setMuted] = useState(false);
  const [log, setLog] = useState([]);
  const cfg = useRef({ speech_rate: 1, pitch: 1 });
  const mutedRef = useRef(false);

  useEffect(() => {
    const t = setInterval(() => setSeconds((s) => s + 1), 1000);
    getVoiceConfig(sessionId).then((d) => { cfg.current = d.config; }).catch(() => {});
    return () => { clearInterval(t); stopSpeaking(); };
  }, [sessionId]);

  const fmt = (s) => `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;

  async function done() {
    stt.stop();
    const text = stt.transcript.trim();
    if (!text) return;
    setLog((l) => [...l, { who: 'You', text }]);
    setStatus('Thinking');
    try {
      const d = await sendMessage({ message: text, user_id: userId, session_id: sessionId, final_transcript: true, speaking_state: 'voice' });
      setLog((l) => [...l, { who: 'Support', text: d.reply }]);
      setStatus('Speaking');
      if (!mutedRef.current) speak(d.reply, { rate: cfg.current.speech_rate, pitch: cfg.current.pitch, onEnd: () => setStatus('Connected') });
      else setStatus('Connected');
    } catch { setStatus('Connected'); setLog((l) => [...l, { who: 'Support', text: 'Connection problem. Please try again.' }]); }
  }

  function toggleMute() {
    mutedRef.current = !mutedRef.current; setMuted(mutedRef.current);
    if (mutedRef.current) stopSpeaking();
  }

  return (
    <div className="card">
      <header className="head"><div><h2>Conversation Console</h2><small>Emotion-aware response engine</small></div></header>
      <div className="callbar">
        <div><b className="green">{status === 'Thinking' ? 'Connected' : 'Connected'}</b><br /><small>Duration: <code>{fmt(seconds)}</code></small></div>
        <span className="green">{status}</span>
      </div>
      <p className="hint">Click Start Listening, speak, then click Done Speaking.</p>
      <div className="callbtns">
        <button className="pill" onClick={stt.start} disabled={stt.listening || !stt.supported}>Start Listening</button>
        <button className="pill" onClick={done} disabled={!stt.listening}>Done Speaking</button>
        <button className="pill danger-soft" onClick={toggleMute}>{muted ? 'Unmute' : 'Mute'}</button>
        <button className="pill danger" onClick={() => { stopSpeaking(); stt.stop(); onEnd(); }}>End Call</button>
      </div>
      {stt.listening && <div className="listening">● Listening... {stt.transcript}</div>}
      <h4 className="tr-title">Call Transcript</h4>
      <div className="transcript">
        {log.map((l, i) => (<div key={i} className={`tline ${l.who === 'You' ? 'you' : ''}`}><b>{l.who}:</b><br />{l.text}</div>))}
      </div>
    </div>
  );
}
