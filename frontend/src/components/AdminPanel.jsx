import React, { useCallback, useEffect, useState } from 'react';
import { adminAPI } from '../services/api.js';

export default function AdminPanel() {
  const [trainsets, setTrainsets] = useState([]);
  const [bays, setBays] = useState([]);
  const [teams, setTeams] = useState([]);
  const [audit, setAudit] = useState([]);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setError('');
    try {
      const [t, b, tm, a] = await Promise.all([adminAPI.getTrainsets(), adminAPI.getBays(), adminAPI.getTeams(), adminAPI.audit(30)]);
      setTrainsets(t); setBays(b); setTeams(tm); setAudit(a);
    } catch (e) { setError(e.message); }
  }, []);
  useEffect(() => { load(); }, [load]);

  const updateTrain = async (code, changes) => {
    setBusy(true); setMessage(''); setError('');
    try { await adminAPI.updateTrainset(code, changes); setMessage(`${code} updated.`); await load(); }
    catch (e) { setError(e.message); }
    finally { setBusy(false); }
  };
  const updateBay = async (bayNumber, changes) => {
    setBusy(true); setMessage(''); setError('');
    try { await adminAPI.updateBay(bayNumber, changes); setMessage(`${bayNumber} updated.`); await load(); }
    catch (e) { setError(e.message); }
    finally { setBusy(false); }
  };
  const loadDemo = async () => {
    const accepted = window.confirm('Load a synthetic balanced demonstration fleet? This overwrites readiness, work-order, mileage, branding and cleaning values in this local database.');
    if (!accepted) return;
    setBusy(true); setError(''); setMessage('');
    try { const result = await adminAPI.loadBalancedDemo(); setMessage(`${result.message} ${result.warning}`); await load(); }
    catch (e) { setError(e.message); }
    finally { setBusy(false); }
  };
  const updateTeam = async (name, changes) => {
    setBusy(true); setMessage(''); setError('');
    try { await adminAPI.updateTeam(name, changes); setMessage(`${name} updated.`); await load(); }
    catch (e) { setError(e.message); }
    finally { setBusy(false); }
  };
  const reset = async (kind) => {
    if (!window.confirm(`Reset all ${kind} to available?`)) return;
    setBusy(true);
    try { await (kind === 'bays' ? adminAPI.resetBays() : adminAPI.resetTeams()); setMessage(`All ${kind} reset.`); await load(); }
    catch (e) { setError(e.message); }
    finally { setBusy(false); }
  };

  return <div className="content-wrap">
    <section className="welcome-row"><div><div className="eyebrow">CONFIGURATION & GOVERNANCE</div><h2>Fleet data administration</h2><p>Manage asset readiness, cleaning resources and review a traceable change history.</p></div><div className="button-row"><button className="button button-secondary" onClick={load}>↻ Refresh records</button><button className="button button-secondary" onClick={loadDemo} disabled={busy}>Load balanced demo data</button></div></section>
    {error && <div className="alert alert-error">{error}</div>}{message && <div className="alert alert-success">{message}</div>}
    <section className="panel admin-section"><div className="panel-heading"><div><div className="eyebrow">ASSET REGISTER</div><h3>Trainset master data <span className="count-badge">{trainsets.length}</span></h3></div></div>
      <div className="table-scroll"><table className="data-table admin-table"><thead><tr><th>Trainset</th><th>Fitness</th><th>Open job card</th><th>Mileage (km)</th><th>Deep clean</th><th>Brand / fleet note</th><th>Save</th></tr></thead><tbody>{trainsets.map(t => <TrainsetRow key={t.code} train={t} onSave={updateTrain} disabled={busy} />)}</tbody></table></div>
    </section>
    <section className="panel admin-section"><div className="panel-heading"><div><div className="eyebrow">DEPOT RESOURCES</div><h3>Cleaning bay configuration</h3></div><div className="button-row"><button className="button button-secondary" onClick={() => reset('bays')} disabled={busy}>Reset bays</button><button className="button button-secondary" onClick={() => reset('teams')} disabled={busy}>Reset teams</button></div></div>
      <div className="bay-grid">{bays.map(b => <BayCard key={b.bay_number} bay={b} onSave={updateBay} disabled={busy} />)}</div>
    </section>
    <section className="panel admin-section"><div className="panel-heading"><div><div className="eyebrow">DEPOT WORKFORCE</div><h3>Cleaning team configuration</h3></div></div>
      <div className="bay-grid">{teams.map(team => <TeamCard key={team.team_name} team={team} onSave={updateTeam} disabled={busy} />)}</div>
      {!teams.length && <p className="muted">No cleaning teams configured.</p>}
    </section>
    <section className="panel admin-section"><div className="panel-heading"><div><div className="eyebrow">AUDITABILITY</div><h3>Recent activity</h3><p className="muted">Records of administrative changes, plan generation and integration syncs.</p></div></div>
      <div className="audit-list">{audit.map(a => <div className="audit-row" key={a.id}><div className="audit-symbol">{a.action.includes('SYNC') ? '↻' : a.action.includes('PLAN') ? '▤' : '✎'}</div><div className="audit-main"><b>{a.action.replaceAll('_', ' ')}</b><small>{a.entity_type} · {a.entity_id || '—'} · {a.actor}</small>{Object.keys(a.details || {}).length > 0 && <small className="audit-detail">{JSON.stringify(a.details)}</small>}</div><time>{new Date(a.created_at).toLocaleString()}</time></div>)}{!audit.length && <p className="muted">No audit events recorded yet.</p>}</div>
    </section>
  </div>;
}

function TrainsetRow({ train, onSave, disabled }) {
  const [form, setForm] = useState({ fitness_valid: train.fitness_valid, job_card_open: train.job_card_open, mileage: train.mileage, needs_deep_clean: train.needs_deep_clean, branding: train.branding || '' });
  useEffect(() => setForm({ fitness_valid: train.fitness_valid, job_card_open: train.job_card_open, mileage: train.mileage, needs_deep_clean: train.needs_deep_clean, branding: train.branding || '' }), [train]);
  const set = (k, v) => setForm(f => ({ ...f, [k]: v }));
  return <tr><td><b>{train.code}</b></td><td><input type="checkbox" checked={form.fitness_valid} onChange={e => set('fitness_valid', e.target.checked)} /></td><td><input type="checkbox" checked={form.job_card_open} onChange={e => set('job_card_open', e.target.checked)} /></td><td><input className="small-input" type="number" min="0" value={form.mileage} onChange={e => set('mileage', Number(e.target.value))} /></td><td><input type="checkbox" checked={form.needs_deep_clean} onChange={e => set('needs_deep_clean', e.target.checked)} /></td><td><input className="small-input brand-input" value={form.branding} onChange={e => set('branding', e.target.value)} placeholder="Brand" /></td><td><button className="button button-small button-primary" disabled={disabled} onClick={() => onSave(train.code, form)}>Save</button></td></tr>;
}
function BayCard({ bay, onSave, disabled }) {
  const [currentTrainset, setCurrentTrainset] = useState(bay.current_trainset || '');
  const [manpower, setManpower] = useState(bay.available_manpower);
  const [specialization, setSpecialization] = useState(bay.specialization || 'general');
  useEffect(() => { setCurrentTrainset(bay.current_trainset || ''); setManpower(bay.available_manpower); setSpecialization(bay.specialization || 'general'); }, [bay]);
  return <div className="bay-card"><div><b>{bay.bay_number}</b><span className={`status-tag ${bay.is_occupied ? 'tag-amber' : 'tag-green'}`}>{bay.is_occupied ? 'Occupied' : 'Available'}</span></div><label className="check-line"><input type="checkbox" checked={bay.is_occupied} onChange={e => onSave(bay.bay_number, { is_occupied: e.target.checked, current_trainset: e.target.checked ? (currentTrainset || 'UNASSIGNED') : null, available_manpower: Number(manpower), specialization })} /> Occupied</label><label>Current trainset<input value={currentTrainset} onChange={e => setCurrentTrainset(e.target.value)} placeholder="KM01" /></label><label>Available manpower<input type="number" min="0" value={manpower} onChange={e => setManpower(Number(e.target.value))} /></label><label>Specialization<select value={specialization} onChange={e => setSpecialization(e.target.value)}><option value="general">General</option><option value="interior">Interior</option><option value="exterior">Exterior</option></select></label><button className="button button-small button-primary" disabled={disabled} onClick={() => onSave(bay.bay_number, { current_trainset: bay.is_occupied ? (currentTrainset || 'UNASSIGNED') : null, available_manpower: Number(manpower), specialization })}>Save resources</button></div>;
}

function TeamCard({ team, onSave, disabled }) {
  const [size, setSize] = useState(team.team_size);
  const [available, setAvailable] = useState(team.is_available);
  const [specialization, setSpecialization] = useState(team.specialization || 'general');
  useEffect(() => { setSize(team.team_size); setAvailable(team.is_available); setSpecialization(team.specialization || 'general'); }, [team]);
  return <div className="bay-card"><div><b>{team.team_name}</b><span className={`status-tag ${available ? 'tag-green' : 'tag-amber'}`}>{available ? 'Available' : 'Assigned'}</span></div><label>Team size<input type="number" min="1" value={size} onChange={e => setSize(Number(e.target.value))} /></label><label>Specialization<select value={specialization} onChange={e => setSpecialization(e.target.value)}><option value="general">General</option><option value="interior">Interior</option><option value="exterior">Exterior</option></select></label><label className="check-line"><input type="checkbox" checked={available} onChange={e => setAvailable(e.target.checked)} /> Available</label><button className="button button-small button-primary" disabled={disabled} onClick={() => onSave(team.team_name, { team_size: Number(size), is_available: available, specialization })}>Save team</button></div>;
}
