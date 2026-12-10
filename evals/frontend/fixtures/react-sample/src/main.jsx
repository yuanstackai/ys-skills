import React, { useState } from 'react';
import { createRoot } from 'react-dom/client';
import { prints, filterPrints } from './prints.js';
import './style.css';

function Exhibition() {
  const [ink, setInk] = useState('全部');
  return <main><h1>套色室</h1><p>纸上展览 · 三幅版画习作</p>
    <section aria-label="按墨色筛选">{['全部', '朱红', '靛蓝'].map(color =>
      <button key={color} aria-pressed={color === ink} onClick={() => setInk(color)}>{color}</button>)}</section>
    <ul aria-label="展品">{filterPrints(prints, ink).map(print =>
      <li key={print.id}><h2>{print.title}</h2><p>{print.process} · {print.ink}</p></li>)}</ul>
  </main>;
}

createRoot(document.getElementById('root')).render(<Exhibition />);
