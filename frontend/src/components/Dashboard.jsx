import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { trainsetAPI, planAPI, iotAPI, integrationAPI } from '../services/api.js';

const number = (n) => Number(n || 0).toLocaleString('en-IN');
const prettyDate = (value) => value ? new Date(value).toLocaleString() : 'Not generated';
const STATUS_LABEL = { service: 'Service', standby: 'Standby', maintenance: 'Maintenance' };

export default function Dashboard() {
  const [trainsets, setTrainsets] = useState([]);
  const [iot, setIot] = useState({ trainsets: {}, risk_counts: {} });
  const [plan, setPlan] = useState(null);
  const [stats, setStats] = useState(null);
  const [history, setHistory] = useState([]);
  const [maximo, setMaximo] = useState(null);
  const [mlStatus, setMlStatus] = useState(null);
  const [health, setHealth] = useState(null);
  const [activeTab, setActiveTab] = useState('maintenance');
  const [search, setSearch] = useState('');
  const [filter, setFilter] = useState('all');
  const [params, setParams] = useState({ target_service: 18, target_standby: 4, available_manpower: 12, available_bays: 3 });
  const [busy, setBusy] = useState('');
  const [notice, setNotice] = useState({ type: '', text: '' });
  const [error, setError] = useState('');

  const loadData = useCallback(async () => {
    setError('');
    try {
      const [trains, telemetry, planStats, planHistory, integration, apiHealth, mlInfo] = await Promise.all([
        trainsetAPI.list(),
        iotAPI.summary(),
        planAPI.stats(),
        planAPI.history(8),
        integrationAPI.maximoStatus(),
        integrationAPI.health(),
        integrationAPI.mlStatus()
      ]);
      setTrainsets(trains);
      setIot(telemetry);
      setStats(planStats);
      setHistory(planHistory);
      setMaximo(integration);
      setHealth(apiHealth);
      setMlStatus(mlInfo);
      try { setPlan(await planAPI.latest()); } catch { setPlan(null); }
    } catch (e) { setError(e.message); }
  }, []);
  useEffect(() => { loadData(); }, [loadData]);

  const counts = useMemo(() => {
    const all = trainsets.length;
    const valid = trainsets.filter(t => t.fitness_valid).length;
    const work = trainsets.filter(t => t.job_card_open).length;
    const clean = trainsets.filter(t => t.needs_deep_clean).length;
    return { all, valid, work, clean };
  }, [trainsets]);

  const filtered = useMemo(() => trainsets.filter(t => {
    const matchesText = t.code.toLowerCase().includes(search.toLowerCase());
    const sensor = iot.trainsets?.[t.code] || {};
    const matchesFilter = filter === 'all' || (filter === 'attention' && (!t.fitness_valid || t.job_card_open || sensor.risk_level === 'CRITICAL' || sensor.risk_level === 'HIGH')) || (filter === 'cleaning' && t.needs_deep_clean);
    return matchesText && matchesFilter;
  }), [trainsets, iot, search, filter]);

  const runPlan = async () => {
    setBusy('plan'); setNotice({ type: '', text: '' });
    try {
      const result = await planAPI.run(params); setPlan(result); setStats(await planAPI.stats()); setHistory(await planAPI.history(8));
      setActiveTab('maintenance'); setNotice({ type: 'success', text: `Plan #${result.id} generated successfully. Review all maintenance holds before dispatch.` });
    } catch (e) { setNotice({ type: 'error', text: e.message }); }
    finally { setBusy(''); }
  };

  const syncMaximo = async (mode = 'demo') => {
    setBusy('maximo'); setNotice({ type: '', text: '' });
    try {
      const result = await trainsetAPI.refreshMaximo(mode);
      setNotice({ type: 'success', text: `${result.source}: ${result.records_received} work orders read, ${result.trainsets_changed.length} trainsets updated.` });
      await loadData();
    } catch (e) { setNotice({ type: 'error', text: e.message }); }
    finally { setBusy(''); }
  };

  const setScenario = async (code, scenario) => {
    setBusy(`scenario-${code}`);
    try { await iotAPI.scenario(code, scenario); const summary = await iotAPI.summary(); setIot(summary); setNotice({ type: 'success', text: `${code} telemetry scenario set to ${scenario.replaceAll('_', ' ')}.` }); }
    catch (e) { setNotice({ type: 'error', text: e.message }); }
    finally { setBusy(''); }
  };

  const exportPlan = () => {
    if (!plan) return;
    const rows = [...(plan.revenue || []), ...(plan.standby || []), ...(plan.ibl || [])];
    const columns = ['trainset','status','reason','priority_level','risk_score','mileage','assigned_bay','assigned_team'];
    const csv = [columns.join(','), ...rows.map(row => columns.map(c => `"${String(row[c] ?? '').replaceAll('"','""')}"`).join(','))].join('\n');
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
    const link = document.createElement('a'); link.href = url; link.download = `metro-management-plan-${plan.id || 'latest'}.csv`; link.click(); URL.revokeObjectURL(url);
  };

  const displayRows = plan ? (activeTab === 'service' ? plan.revenue || [] : activeTab === 'standby' ? plan.standby || [] : plan.ibl || []) : [];
  return <div className="content-wrap">
    <section className="welcome-row"><div><div className="eyebrow">FLEET CONTROL CENTRE / LIVE WORKSPACE</div><h2>Nightly trainset induction</h2><p>Asset readiness, maintenance signals and resource-aware fleet allocation in one workspace.</p></div><button className="button button-secondary" onClick={loadData} disabled={!!busy}>↻ Refresh workspace</button></section>
    {error && <div className="alert alert-error"><b>Backend connection issue</b><span>{error}</span><small>Start the API using <code>./start_backend.sh</code>.</small></div>}
    {notice.text && <div className={`alert ${notice.type === 'error' ? 'alert-error' : 'alert-success'}`}><span>{notice.text}</span><button onClick={() => setNotice({ type: '', text: '' })}>×</button></div>}

    <section className="kpi-grid">
      <Kpi title="Total trainsets" value={counts.all} meta="Registered fleet assets" icon="▤" tone="navy" />
      <Kpi title="Fitness valid" value={`${counts.valid}/${counts.all}`} meta={`${counts.all - counts.valid} require certificate attention`} icon="✓" tone="green" />
      <Kpi title="Open work orders" value={counts.work} meta="Maximo / demo-synced records" icon="▣" tone="amber" />
      <Kpi title="Sensor alerts" value={number((iot.risk_counts?.CRITICAL || 0) + (iot.risk_counts?.HIGH || 0))} meta="Critical and high telemetry risk" icon="⌁" tone="red" />
    </section>

    <section className="overview-grid">
      <div className="panel integration-panel">
        <div className="panel-heading"><div><div className="eyebrow">ENTERPRISE CONNECTIVITY</div><h3>IBM Maximo integration</h3></div><span className={`pill ${maximo?.configured ? 'pill-green' : 'pill-amber'}`}>{maximo?.configured ? 'Configured' : 'Demo mode'}</span></div>
        <p className="muted">{maximo?.note || 'Checking integration configuration…'}</p>
        <div className="integration-detail"><span>Connection mode</span><b>{maximo?.configured ? 'REST API configured' : 'Local work-order dataset'}</b></div>
        <div className="integration-detail"><span>Credentials</span><b>{maximo?.configured ? (maximo.credentials_present ? 'Configured' : 'Not detected') : 'Not required for demo'}</b></div>
        <div className="integration-detail"><span>Maintenance AI</span><b>{mlStatus?.active_inference === 'packaged_model' ? 'Packaged model active' : 'Deterministic fallback active'}</b></div>
        <div className="integration-detail"><span>Model runtime</span><b>{mlStatus?.runtime_scikit_learn || 'Checking…'} / expected {mlStatus?.artifact_scikit_learn || '—'}</b></div>
        <div className="button-row"><button className="button button-primary" onClick={() => syncMaximo('demo')} disabled={!!busy}>{busy === 'maximo' ? 'Syncing…' : '↻ Sync demo work orders'}</button>{maximo?.configured && <button className="button button-secondary" onClick={() => syncMaximo('real')} disabled={!!busy}>Sync live Maximo</button>}</div>
      </div>
      <div className="panel plan-controls">
        <div className="panel-heading"><div><div className="eyebrow">OPTIMIZATION ENGINE</div><h3>Generate induction plan</h3></div><span className="pill pill-blue">Rules + telemetry + ML assistance</span></div>
        <div className="control-grid">
          <NumberControl label="Service trainsets" value={params.target_service} min={0} max={counts.all} onChange={v => setParams(p => ({ ...p, target_service: v }))} />
          <NumberControl label="Standby trainsets" value={params.target_standby} min={0} max={counts.all} onChange={v => setParams(p => ({ ...p, target_standby: v }))} />
          <NumberControl label="Available manpower" value={params.available_manpower} min={0} max={100} onChange={v => setParams(p => ({ ...p, available_manpower: v }))} />
          <NumberControl label="Available cleaning bays" value={params.available_bays} min={0} max={20} onChange={v => setParams(p => ({ ...p, available_bays: v }))} />
        </div>
        <button className="button button-primary full-button" onClick={runPlan} disabled={!!busy || params.target_service + params.target_standby > counts.all}>{busy === 'plan' ? 'Generating plan…' : '▶ Generate optimized plan'}</button>
        {params.target_service + params.target_standby > counts.all && <small className="field-error">Service + standby cannot exceed {counts.all} trainsets.</small>}
      </div>
    </section>

    <section className="panel fleet-panel">
      <div className="panel-heading wrap-heading"><div><div className="eyebrow">ASSET MONITORING</div><h3>Trainset telemetry & readiness</h3><p className="muted">Repeatable simulated telemetry scenarios for demonstration. No physical train sensors are connected.</p></div><div className="table-tools"><input className="search-input" placeholder="Search trainset…" value={search} onChange={e => setSearch(e.target.value)} /><select value={filter} onChange={e => setFilter(e.target.value)}><option value="all">All trainsets</option><option value="attention">Needs attention</option><option value="cleaning">Cleaning required</option></select></div></div>
      <div className="table-scroll"><table className="data-table"><thead><tr><th>Trainset</th><th>Fitness</th><th>Work order</th><th>Mileage</th><th>Brake temp</th><th>Vibration</th><th>Telemetry risk</th><th>Demo scenario</th></tr></thead><tbody>
        {filtered.map(t => { const s = iot.trainsets?.[t.code] || {}; return <tr key={t.code}><td><b>{t.code}</b><small>{t.branding || 'Unbranded unit'}</small></td><td><span className={`status-tag ${t.fitness_valid ? 'tag-green' : 'tag-red'}`}>{t.fitness_valid ? 'Valid' : 'Invalid'}</span></td><td><span className={`status-tag ${t.job_card_open ? 'tag-amber' : 'tag-green'}`}>{t.job_card_open ? 'Open' : 'Clear'}</span></td><td>{number(t.mileage)} km</td><td>{s.brake_temp ?? '—'}°C</td><td>{s.vibration_mm_s ?? '—'} mm/s</td><td><span className={`status-tag ${s.risk_level === 'CRITICAL' ? 'tag-red' : s.risk_level === 'HIGH' ? 'tag-amber' : s.risk_level === 'MEDIUM' ? 'tag-blue' : 'tag-green'}`}>{s.risk_level || 'Unknown'} · {s.risk_score ?? 0}</span></td><td><select className="scenario-select" value={s.scenario || 'normal'} disabled={busy === `scenario-${t.code}`} onChange={e => setScenario(t.code, e.target.value)}><option value="normal">Normal</option><option value="brake_overheat">Brake overheat</option><option value="vibration_spike">Vibration spike</option><option value="hvac_fault">HVAC fault</option><option value="sensor_offline">Sensor offline</option></select></td></tr>; })}
        {!filtered.length && <tr><td colSpan="8" className="empty-state">No trainsets match this filter.</td></tr>}
      </tbody></table></div>
    </section>

    <section className="panel plan-panel">
      <div className="panel-heading wrap-heading"><div><div className="eyebrow">LATEST DECISION SUPPORT OUTPUT</div><h3>Induction plan {plan?.id ? `#${plan.id}` : ''}</h3><p className="muted">Generated: {prettyDate(plan?.generated_at)}</p></div><div className="button-row"><button className="button button-secondary" onClick={exportPlan} disabled={!plan}>↓ Export CSV</button></div></div>
      {plan ? <>
        <div className="plan-summary"><SummaryCount label="Service" value={plan.revenue?.length || 0} tone="green" /><SummaryCount label="Standby" value={plan.standby?.length || 0} tone="blue" /><SummaryCount label="Maintenance" value={plan.ibl?.length || 0} tone="amber" /><SummaryCount label="Critical holds" value={plan.metrics?.critical_count ?? plan.ibl?.filter(x => x.priority_level === 'CRITICAL').length ?? 0} tone="red" /></div>
        {plan.alerts?.length > 0 && <div className="plan-alerts"><b>Operator attention required</b>{plan.alerts.map((alert, i) => <p key={i}>• {alert}</p>)}</div>}
        <div className="tabs"><button className={activeTab === 'service' ? 'selected' : ''} onClick={() => setActiveTab('service')}>Service ({plan.revenue?.length || 0})</button><button className={activeTab === 'standby' ? 'selected' : ''} onClick={() => setActiveTab('standby')}>Standby ({plan.standby?.length || 0})</button><button className={activeTab === 'maintenance' ? 'selected' : ''} onClick={() => setActiveTab('maintenance')}>Maintenance ({plan.ibl?.length || 0})</button></div>
        <div className="table-scroll"><table className="data-table"><thead><tr><th>Trainset</th><th>Reason / decision</th><th>Priority</th><th>Risk score</th><th>Cleaning allocation</th></tr></thead><tbody>{displayRows.map(row => <tr key={row.trainset}><td><b>{row.trainset}</b><small>{number(row.mileage)} km</small></td><td>{row.reason}{row.ml_explanation && <small className="ml-explain">AI support: {row.ml_explanation}</small>}</td><td>{row.priority_level ? <span className={`status-tag ${row.priority_level === 'CRITICAL' ? 'tag-red' : row.priority_level === 'HIGH' ? 'tag-amber' : 'tag-blue'}`}>{row.priority_level}</span> : <span className="muted">—</span>}</td><td>{row.risk_score ?? '—'}</td><td>{row.assigned_bay ? <>{row.assigned_bay} · {row.assigned_team}<small>{row.estimated_time}h / {row.manpower} people</small></> : row.needs_deep_clean ? <span className="muted">Awaiting resources</span> : '—'}</td></tr>)}{!displayRows.length && <tr><td colSpan="5" className="empty-state">No trainsets in this section.</td></tr>}</tbody></table></div>
        <p className="safety-note">{plan.safety_note || 'Planning output is advisory. Authorized operations and maintenance staff must verify every trainset before dispatch.'}</p>
      </> : <div className="empty-panel"><div>▤</div><b>No induction plan generated yet</b><span>Choose the fleet requirements above and generate a plan to see the service, standby and maintenance allocation.</span></div>}
    </section>

    <section className="bottom-grid"><div className="panel"><div className="panel-heading"><div><div className="eyebrow">PLANNING HISTORY</div><h3>Recent runs</h3></div></div>{history.length ? <div className="history-list">{history.slice(0,6).map(h => <div className="history-item" key={h.id}><div><b>Plan #{h.id}</b><small>{prettyDate(h.created_at)}</small></div><div className="history-counts"><span>{h.counts.service} S</span><span>{h.counts.standby} B</span><span>{h.counts.maintenance} M</span></div></div>)}</div> : <p className="muted">No planning runs recorded.</p>}</div><div className="panel"><div className="panel-heading"><div><div className="eyebrow">RESOURCE READINESS</div><h3>Cleaning facilities</h3></div></div><ResourceSummary /><p className="muted tiny">Assignments in generated plans are tentative and do not reserve physical bays or teams.</p></div></section>
  </div>;
}

function Kpi({ title, value, meta, icon, tone }) { return <div className="kpi-card"><div className={`kpi-icon ${tone}`}>{icon}</div><span>{title}</span><strong>{value}</strong><small>{meta}</small></div>; }
function NumberControl({ label, value, min, max, onChange }) { return <label className="number-control"><span>{label}</span><input type="number" min={min} max={max} value={value} onChange={e => onChange(Math.max(min, Math.min(max, Number(e.target.value) || 0)))} /></label>; }
function SummaryCount({ label, value, tone }) { return <div className={`summary-count ${tone}`}><span>{label}</span><b>{value}</b></div>; }
function ResourceSummary() {
  const [bays, setBays] = useState([]);
  useEffect(() => { fetch(`${import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'}/admin/bays`).then(r => r.ok ? r.json() : []).then(setBays).catch(() => setBays([])); }, []);
  return <div className="resource-list">{bays.map(b => <div key={b.bay_number} className="resource-row"><div><b>{b.bay_number}</b><small>{b.specialization} · {b.available_manpower} people</small></div><span className={`status-tag ${b.is_occupied ? 'tag-amber' : 'tag-green'}`}>{b.is_occupied ? 'Occupied' : 'Available'}</span></div>)}{!bays.length && <span className="muted">Bay information unavailable.</span>}</div>;
}
