import React, { useEffect, useState } from 'react';
import Dashboard from './components/Dashboard.jsx';
import AdminPanel from './components/AdminPanel.jsx';
import { integrationAPI } from './services/api.js';

export default function App() {
  const [view, setView] = useState(window.location.hash.replace('#', '') || 'dashboard');
  const [health, setHealth] = useState('checking');
  useEffect(() => {
    const onHash = () => setView(window.location.hash.replace('#', '') || 'dashboard');
    window.addEventListener('hashchange', onHash);
    integrationAPI.health().then(x => setHealth(x.status)).catch(() => setHealth('offline'));
    return () => window.removeEventListener('hashchange', onHash);
  }, []);
  const navigate = (next) => { window.location.hash = next; setView(next); };

  return <div className="app-shell">
    <aside className="sidebar">
      <div className="brand-lockup"><div className="brand-mark">M</div><div><strong>METRO MANAGEMENT</strong><span>SYSTEM</span></div></div>
      <div className="side-label">WORKSPACE</div>
      <button className={`nav-item ${view === 'dashboard' ? 'active' : ''}`} onClick={() => navigate('dashboard')}><span>▦</span> Operations dashboard</button>
      <button className={`nav-item ${view === 'admin' ? 'active' : ''}`} onClick={() => navigate('admin')}><span>⚙</span> Fleet administration</button>
      <div className="sidebar-bottom"><div className="side-label">SYSTEM STATUS</div><div className="status-line"><i className={`status-dot ${health === 'ok' ? 'good' : health === 'checking' ? 'wait' : 'bad'}`} />API {health === 'ok' ? 'Operational' : health === 'checking' ? 'Checking…' : 'Unavailable'}</div><small>Decision-support prototype · v2.0</small></div>
    </aside>
    <main className="main-area">
      <header className="topbar"><div><span className="eyebrow">METRO MANAGEMENT SYSTEM</span><h1>{view === 'admin' ? 'Fleet administration' : 'Operations overview'}</h1></div><div className="topbar-right"><span className="environment-pill"><i /> DEMO ENVIRONMENT</span><div className="avatar">OP</div></div></header>
      {view === 'admin' ? <AdminPanel /> : <Dashboard />}
      <footer className="footer">Metro Management System · Prototype for operational decision support · All dispatch decisions remain with authorized personnel.</footer>
    </main>
  </div>;
}
