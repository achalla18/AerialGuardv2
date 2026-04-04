const pages = ['live', 'tactical', 'incidents', 'alerts'];
const $ = (s) => document.querySelector(s);
const $$ = (s) => document.querySelectorAll(s);
const cache = { objects: [], status: {}, tactical: { tracks: [] } };

function showPage(page) {
  pages.forEach((p) => $('#page-' + p).classList.toggle('active', p === page));
  $$('#tabs button').forEach((b) => b.classList.toggle('active', b.dataset.page === page));
}

$$('#tabs button').forEach((btn) => {
  btn.onclick = () => showPage(btn.dataset.page);
});

async function j(url, opts) {
  const response = await fetch(url, opts);
  if (!response.ok) throw new Error(`${url} -> ${response.status}`);
  return await response.json();
}

function kpi(label, value) {
  return `<div class="kpi"><small>${label}</small><div><b>${value}</b></div></div>`;
}

async function refreshCore() {
  try {
    const data = await j('/api/overview');
    cache.status = data.status;
    cache.objects = data.objects;
    cache.tactical = data.tactical;
    renderStatus();
    renderObjects();
    renderTactical();
  } catch (error) {
    console.warn('core refresh failed', error);
  }
}

function renderStatus() {
  const st = cache.status;
  const pct = Math.max(0, Math.min(100, st.risk_score || 0));
  $('#riskFill').style.width = pct + '%';
  $('#statsRow').innerHTML = [
    kpi('Tracked', st.object_count ?? 0),
    kpi('Incidents', st.incidents_today ?? 0),
    kpi('FPS', (st.fps || 0).toFixed(1)),
    kpi('Uptime', `${st.uptime || 0}s`)
  ].join('');
}

function renderObjects() {
  const objs = cache.objects;
  $('#trackCards').innerHTML = objs.map((o) => `
    <article class="card" style="border-left:4px solid ${o.threat_color}">
      <div style="display:flex;justify-content:space-between;gap:8px">
        <h3 style="margin:0">Track ${o.track_id}</h3>
        <small style="color:${o.threat_color}">${o.threat_level.toUpperCase()} · ${o.threat_score}</small>
      </div>
      <div style="margin:6px 0 8px; color:#9fd2ff">${o.behavior_display}</div>
      <div class="metric-row">
        <span>Speed</span><span>${o.speed.toFixed(0)} px/s</span>
        <span>Avg / Max</span><span>${o.avg_speed.toFixed(0)} / ${o.max_speed.toFixed(0)}</span>
        <span>Confidence</span><span>${o.confidence.toFixed(2)}</span>
        <span>Visible</span><span>${o.time_in_frame.toFixed(1)} s</span>
      </div>
    </article>`).join('');
}

function renderTactical() {
  const t = cache.tactical;
  const canvas = $('#tacticalCanvas');
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = '#080d17';
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.strokeStyle = '#1f2a3f';
  ctx.lineWidth = 1;

  for (let x = 0; x < canvas.width; x += 40) {
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, canvas.height);
    ctx.stroke();
  }
  for (let y = 0; y < canvas.height; y += 40) {
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(canvas.width, y);
    ctx.stroke();
  }

  const [fw, fh] = t.frame_size || [canvas.width, canvas.height];
  const sx = canvas.width / fw;
  const sy = canvas.height / fh;
  (t.tracks || []).forEach((tr) => {
    const x = tr.x * sx;
    const y = tr.y * sy;
    ctx.strokeStyle = tr.color;
    ctx.fillStyle = tr.color;
    const hist = (tr.history || []).slice(-90);
    for (let i = 1; i < hist.length; i++) {
      ctx.globalAlpha = i / hist.length;
      ctx.beginPath();
      ctx.moveTo(hist[i - 1][0] * sx, hist[i - 1][1] * sy);
      ctx.lineTo(hist[i][0] * sx, hist[i][1] * sy);
      ctx.stroke();
    }
    ctx.globalAlpha = 1;
    ctx.beginPath();
    ctx.arc(x, y, tr.threat_score > 74 ? 8 : 5, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#fff';
    ctx.fillText(`#${tr.track_id} ${tr.speed.toFixed(0)} px/s`, x + 8, y - 8);
  });

  $('#tacticalLegend').innerHTML = (t.tracks || [])
    .map((tr) => `<div class="card"><b>#${tr.track_id}</b> <span style="color:${tr.color}">${tr.threat_level}</span><br/>Threat ${tr.threat_score} · ${tr.speed.toFixed(0)} px/s</div>`)
    .join('');
}

async function refreshIncidents() {
  try {
    const incidents = await j('/api/incidents?limit=40&offset=0');
    $('#incidentGrid').innerHTML = incidents
      .map((incident) => `<article class="card" data-id="${incident.id}"><b>#${incident.id}</b><br/>Track ${incident.track_id}<br/>Dur ${(incident.duration || 0).toFixed(1)}s<br/>Threat ${incident.threat_score || 0}<br/><small>${incident.summary || ''}</small></article>`)
      .join('');
    $$('#incidentGrid .card').forEach((card) => {
      card.onclick = () => openIncident(card.dataset.id);
    });
  } catch (error) {
    console.warn('incidents refresh failed', error);
  }
}

async function openIncident(id) {
  try {
    const data = await j(`/api/incidents/${id}`);
    $('#incidentDetail').innerHTML = `<h3>Incident ${id}</h3><video controls width="420" src="/api/incidents/${id}/clip"></video><p>${data.incident.summary || ''}</p>`;
  } catch (error) {
    $('#incidentDetail').textContent = 'Unable to load incident.';
  }
}

function sevClass(severity) {
  if (severity === 'high') return 'high';
  if (severity === 'medium') return 'medium';
  return 'low';
}

async function refreshAlerts() {
  try {
    const status = $('#alertFilter').value;
    const rows = await j(`/api/alerts/queue?status=${status}&limit=120`);
    $('#alertTable tbody').innerHTML = rows.map((a) => `
      <tr>
        <td><span class="sev ${sevClass(a.severity)}"></span>${a.severity}</td><td>${a.id}</td><td>${new Date(a.timestamp * 1000).toLocaleString()}</td>
        <td>${a.rule}</td><td>${a.track_id}</td>
        <td><select data-id="${a.id}">${['active', 'monitoring', 'escalated', 'resolved', 'archived'].map((s) => `<option ${s === a.status ? 'selected' : ''}>${s}</option>`).join('')}</select></td>
        <td><button data-resolve="${a.id}">Resolve</button></td>
      </tr>`).join('');

    $$('#alertTable select').forEach((select) => {
      select.onchange = () => fetch(`/api/alerts/${select.dataset.id}/status`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: select.value })
      });
    });

    $$('#alertTable button').forEach((button) => {
      button.onclick = () => fetch(`/api/alerts/${button.dataset.resolve}/status`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: 'resolved' })
      }).then(refreshAlerts);
    });
  } catch (error) {
    console.warn('alerts refresh failed', error);
  }
}

function initEvents() {
  const ev = new EventSource('/api/events');
  ev.addEventListener('alert', (e) => {
    const d = JSON.parse(e.data);
    $('#alertBanner').style.display = 'block';
    $('#alertBanner').textContent = `ALERT: ${d.rule} · Track ${d.track_id}`;
    setTimeout(() => {
      $('#alertBanner').style.display = 'none';
    }, 3500);
  });
}

initEvents();
setInterval(refreshCore, 1200);
setInterval(refreshIncidents, 7000);
setInterval(refreshAlerts, 5000);
$('#alertFilter').onchange = refreshAlerts;
refreshCore();
refreshIncidents();
refreshAlerts();
