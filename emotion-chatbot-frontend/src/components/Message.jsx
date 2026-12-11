import { useState } from 'react';

export default function Message({ msg }) {
  const [open, setOpen] = useState(false);
  const isUser = msg.role === 'user';
  return (
    <div className={`row ${isUser ? 'right' : 'left'}`}>
      <div className={`bubble ${isUser ? 'user' : 'bot'} ${msg.safety ? 'safety' : ''}`}>
        {msg.text}
        {msg.resources?.length > 0 && (
          <ul className="resources">
            {msg.resources.map((r) => (<li key={r.name}><b>{r.name}:</b> {r.contact}</li>))}
          </ul>
        )}
      </div>
      {!isUser && msg.meta && (
        <div className="why-wrap">
          <button className="why" onClick={() => setOpen(!open)}>Why?</button>
          {open && (
            <div className="tooltip">
              Emotional signal: {msg.meta.detected_emotion} (confidence {msg.meta.confidence}).<br />
              Strategy: {msg.meta.strategy} + intent: {msg.meta.intent_tag}<br />
              Risk: {msg.meta.risk_level}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
