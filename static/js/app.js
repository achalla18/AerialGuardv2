const pages = ['live','tactical','incidents','analytics','alerts'];
const $ = (s) => document.querySelector(s);
const $$ = (s) => document.querySelectorAll(s);
<<<<<<< ours

let charts = {};
=======
let charts = {};
let cache = { objects: [], status: {}, tactical: { tracks: [] } };
>>>>>>> theirs

function showPage(page){
  pages.forEach(p=>$('#page-'+p).classList.toggle('active', p===page));
  $$('#tabs button').forEach(b=>b.classList.toggle('active', b.dataset.page===page));
}
$$('#tabs button').forEach(btn=>btn.onclick=()=>showPage(btn.dataset.page));

<<<<<<< ours
async function j(url, opts){ const r = await fetch(url, opts); return await r.json(); }

async function refreshStatus(){
  const st = await j('/api/status');
  const pct = Math.max(0, Math.min(100, st.risk_score||0));
  $('#riskFill').style.width = pct+'%';
  $('#statsRow').innerHTML = `Tracked: ${st.object_count} | Incidents: ${st.incidents_today} | FPS: ${(st.fps||0).toFixed(1)} | Uptime: ${st.uptime}s`;
}

async function refreshObjects(){
  const objs = await j('/api/objects');
  $('#trackCards').innerHTML = objs.map(o=>`
    <article class="card" style="border-left-color:${o.threat_color}">
      <h3>Track ${o.track_id} · ${o.threat_level.toUpperCase()}</h3>
      <div>${o.behavior_display}</div>
      <small>Speed ${o.speed.toFixed(2)} m/s · Avg ${o.avg_speed.toFixed(2)} · Max ${o.max_speed.toFixed(2)}</small><br/>
      <small>Time ${o.time_in_frame.toFixed(1)}s · Conf ${o.confidence.toFixed(2)} · Alt ${o.altitude_proxy.toFixed(1)}m</small><br/>
      <small>Approach ${o.closest_approach.toFixed(1)}px · Hover ${o.hover_duration.toFixed(1)}s</small>
      <div>Threat: ${o.threat_score}</div>
=======
async function j(url, opts){
  const r = await fetch(url, opts);
  if(!r.ok) throw new Error(`${url} -> ${r.status}`);
  return await r.json();
}

function kpi(label, value){ return `<div class="kpi"><small>${label}</small><div><b>${value}</b></div></div>`; }

async function refreshCore(){
  try{
    const [st, objs, tac] = await Promise.all([j('/api/status'), j('/api/objects'), j('/api/tactical')]);
    cache.status = st; cache.objects = objs; cache.tactical = tac;
    renderStatus(); renderObjects(); renderTactical();
  }catch(e){ console.warn('core refresh failed', e); }
}

function renderStatus(){
  const st = cache.status;
  const pct = Math.max(0, Math.min(100, st.risk_score||0));
  $('#riskFill').style.width = pct+'%';
  $('#statsRow').innerHTML = [
    kpi('Tracked', st.object_count ?? 0),
    kpi('Incidents', st.incidents_today ?? 0),
    kpi('FPS', ((st.fps||0).toFixed(1))),
    kpi('Uptime', `${st.uptime||0}s`)
  ].join('');
}

function renderObjects(){
  const objs = cache.objects;
  $('#trackCards').innerHTML = objs.map(o=>`
    <article class="card" style="border-left:4px solid ${o.threat_color}">
      <div style="display:flex;justify-content:space-between;gap:8px">
        <h3 style="margin:0">Track ${o.track_id}</h3>
        <small style="color:${o.threat_color}">${o.threat_level.toUpperCase()} · ${o.threat_score}</small>
      </div>
      <div style="margin:6px 0 8px; color:#9fd2ff">${o.behavior_display}</div>
      <div class="metric-row">
        <span>Speed</span><span>${o.speed.toFixed(2)} m/s</span>
        <span>Avg / Max</span><span>${o.avg_speed.toFixed(2)} / ${o.max_speed.toFixed(2)}</span>
        <span>Confidence</span><span>${o.confidence.toFixed(2)}</span>
        <span>Altitude</span><span>${o.altitude_proxy.toFixed(1)} m</span>
        <span>Closest App.</span><span>${o.closest_approach.toFixed(1)} px</span>
        <span>Hover</span><span>${o.hover_duration.toFixed(1)} s</span>
      </div>
>>>>>>> theirs
    </article>`).join('');

  const sel = $('#trackSelect');
  const existing = sel.value;
  sel.innerHTML = objs.map(o=>`<option value="${o.track_id}">${o.track_id}</option>`).join('');
  if(existing) sel.value = existing;
}

<<<<<<< ours
async function refreshTactical(){
  const t = await j('/api/tactical');
=======
function renderTactical(){
  const t = cache.tactical;
>>>>>>> theirs
  const canvas = $('#tacticalCanvas');
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0,0,canvas.width,canvas.height);
  ctx.fillStyle = '#080d17'; ctx.fillRect(0,0,canvas.width,canvas.height);
<<<<<<< ours
  ctx.strokeStyle = '#1f2a3f';
  for(let x=0;x<canvas.width;x+=40){ ctx.beginPath(); ctx.moveTo(x,0); ctx.lineTo(x,canvas.height); ctx.stroke(); }
  for(let y=0;y<canvas.height;y+=40){ ctx.beginPath(); ctx.moveTo(0,y); ctx.lineTo(canvas.width,y); ctx.stroke(); }

  const [fw,fh] = t.frame_size || [canvas.width, canvas.height];
  const sx = canvas.width/fw, sy = canvas.height/fh;
  t.tracks.forEach(tr=>{
    const x = tr.x*sx, y = tr.y*sy;
    ctx.strokeStyle = tr.color;
    ctx.fillStyle = tr.color;
    (tr.history||[]).slice(-120).forEach((p,i,a)=>{ if(i){ ctx.globalAlpha = i/a.length; ctx.beginPath(); ctx.moveTo(a[i-1][0]*sx,a[i-1][1]*sy); ctx.lineTo(p[0]*sx,p[1]*sy); ctx.stroke(); } });
=======
  ctx.strokeStyle = '#1f2a3f'; ctx.lineWidth = 1;
  for(let x=0;x<canvas.width;x+=40){ ctx.beginPath(); ctx.moveTo(x,0); ctx.lineTo(x,canvas.height); ctx.stroke(); }
  for(let y=0;y<canvas.height;y+=40){ ctx.beginPath(); ctx.moveTo(0,y); ctx.lineTo(canvas.width,y); ctx.stroke(); }
  ctx.strokeStyle = '#344967';
  [0.25,0.5,0.75].forEach(r=>{ ctx.beginPath(); ctx.arc(canvas.width/2,canvas.height/2,Math.min(canvas.width,canvas.height)*r/2,0,Math.PI*2); ctx.stroke(); });

  const [fw,fh] = t.frame_size || [canvas.width, canvas.height];
  const sx = canvas.width/fw, sy = canvas.height/fh;
  (t.tracks||[]).forEach(tr=>{
    const x = tr.x*sx, y = tr.y*sy;
    ctx.strokeStyle = tr.color; ctx.fillStyle = tr.color;
    const hist = (tr.history||[]).slice(-120);
    for(let i=1;i<hist.length;i++){
      ctx.globalAlpha = i/hist.length;
      ctx.beginPath(); ctx.moveTo(hist[i-1][0]*sx,hist[i-1][1]*sy); ctx.lineTo(hist[i][0]*sx,hist[i][1]*sy); ctx.stroke();
    }
>>>>>>> theirs
    ctx.globalAlpha = 1;
    ctx.beginPath(); ctx.arc(x,y, tr.threat_score>74?8:5, 0, Math.PI*2); ctx.fill();
    if(tr.hovering){ ctx.setLineDash([4,4]); ctx.strokeStyle='#ff8c00'; ctx.beginPath(); ctx.arc(x,y,18,0,Math.PI*2); ctx.stroke(); ctx.setLineDash([]); }
    ctx.fillStyle='#fff'; ctx.fillText(`#${tr.track_id} ${tr.speed.toFixed(1)}m/s`, x+8, y-8);
  });

<<<<<<< ours
  $('#tacticalLegend').innerHTML = t.tracks.map(tr=>`<div>${tr.track_id}: ${tr.threat_level} (${tr.threat_score})</div>`).join('');
}

async function refreshIncidents(){
  const inc = await j('/api/incidents?limit=40&offset=0');
  $('#incidentGrid').innerHTML = inc.map(i=>`<article class="card" data-id="${i.id}"><b>#${i.id}</b><br/>Track ${i.track_id}<br/>Dur ${(i.duration||0).toFixed(1)}s<br/>Threat ${i.threat_score||0}<br/><small>${i.summary||''}</small></article>`).join('');
  $$('#incidentGrid .card').forEach(c=>c.onclick=()=>openIncident(c.dataset.id));
}

async function openIncident(id){
  const d = await j(`/api/incidents/${id}`);
  $('#incidentDetail').innerHTML = `<h3>Incident ${id}</h3><video controls width="380" src="/api/incidents/${id}/clip"></video><p>${d.incident.summary||''}</p>`;
}

function initCharts(){
  const common = (id,label,color)=>new Chart($(id),{type:'line',data:{labels:[],datasets:[{label,data:[],borderColor:color}]},options:{animation:false,responsive:true}});
=======
  $('#tacticalLegend').innerHTML = (t.tracks||[])
    .map(tr=>`<div class="card"><b>#${tr.track_id}</b> <span style="color:${tr.color}">${tr.threat_level}</span><br/>Threat ${tr.threat_score} · ${tr.speed.toFixed(1)} m/s</div>`)
    .join('');
}

async function refreshIncidents(){
  try{
    const inc = await j('/api/incidents?limit=40&offset=0');
    $('#incidentGrid').innerHTML = inc.map(i=>`<article class="card" data-id="${i.id}"><b>#${i.id}</b><br/>Track ${i.track_id}<br/>Dur ${(i.duration||0).toFixed(1)}s<br/>Threat ${i.threat_score||0}<br/><small>${i.summary||''}</small></article>`).join('');
    $$('#incidentGrid .card').forEach(c=>c.onclick=()=>openIncident(c.dataset.id));
  }catch(e){ console.warn('incidents refresh failed', e); }
}

async function openIncident(id){
  try{
    const d = await j(`/api/incidents/${id}`);
    $('#incidentDetail').innerHTML = `<h3>Incident ${id}</h3><video controls width="420" src="/api/incidents/${id}/clip"></video><p>${d.incident.summary||''}</p>`;
  }catch(e){ $('#incidentDetail').textContent = 'Unable to load incident.'; }
}

function initCharts(){
  const common = (id,label,color)=>new Chart($(id),{type:'line',data:{labels:[],datasets:[{label,data:[],borderColor:color,tension:.25}]},options:{animation:false,responsive:true}});
>>>>>>> theirs
  charts.speed = common('#chartSpeed','Speed','#00e87a');
  charts.range = common('#chartRange','Range','#00b5ff');
  charts.accel = common('#chartAccel','Acceleration','#ff8c00');
  charts.vol = common('#chartVolatility','Volatility','#ff2244');
  charts.conf = common('#chartConfidence','Confidence','#cc44ff');
  charts.count = common('#chartCount','Object Count','#9ce1ff');
}

async function refreshAnalytics(){
  const tid = $('#trackSelect').value;
  if(!tid) return;
<<<<<<< ours
  const rows = (await j(`/api/analytics/object/${tid}`)).reverse();
  const rangeS = parseInt($('#rangeSelect').value,10);
  const now = Date.now()/1000;
  const r = rows.filter(x=>x.timestamp >= now-rangeS);
  const labels = r.map(x=>new Date(x.timestamp*1000).toLocaleTimeString());
  const set = (ch,key)=>{ ch.data.labels=labels; ch.data.datasets[0].data=r.map(x=>x[key]||0); ch.update(); };
  set(charts.speed,'speed'); set(charts.range,'altitude_proxy'); set(charts.accel,'acceleration'); set(charts.vol,'heading'); set(charts.conf,'confidence');

  const objRows = await j('/api/analytics/tracks?limit=1000');
  const buckets = {};
  objRows.forEach(x=>{ const b=Math.floor(x.timestamp/5)*5; buckets[b]=(buckets[b]||new Set()); buckets[b].add(x.track_id); });
  const ks = Object.keys(buckets).sort();
  charts.count.data.labels = ks.map(k=>new Date(k*1000).toLocaleTimeString());
  charts.count.data.datasets[0].data = ks.map(k=>buckets[k].size);
  charts.count.update();
}

async function refreshAlerts(){
  const status = $('#alertFilter').value;
  const rows = await j(`/api/alerts/queue?status=${status}&limit=120`);
  $('#alertTable tbody').innerHTML = rows.map(a=>`
    <tr>
      <td>${a.severity}</td><td>${a.id}</td><td>${new Date(a.timestamp*1000).toLocaleString()}</td>
      <td>${a.rule}</td><td>${a.track_id}</td>
      <td><select data-id="${a.id}">${['active','monitoring','escalated','resolved','archived'].map(s=>`<option ${s===a.status?'selected':''}>${s}</option>`).join('')}</select></td>
      <td><button data-resolve="${a.id}">Resolve</button></td>
    </tr>`).join('');

  $$('#alertTable select').forEach(s=>s.onchange=()=>fetch(`/api/alerts/${s.dataset.id}/status`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({status:s.value})}));
  $$('#alertTable button').forEach(b=>b.onclick=()=>fetch(`/api/alerts/${b.dataset.resolve}/status`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({status:'resolved'})}).then(refreshAlerts));
=======
  try{
    const rows = (await j(`/api/analytics/object/${tid}`)).reverse();
    const rangeS = parseInt($('#rangeSelect').value,10);
    const now = Date.now()/1000;
    const r = rows.filter(x=>x.timestamp >= now-rangeS);
    const labels = r.map(x=>new Date(x.timestamp*1000).toLocaleTimeString());
    const set = (ch,key)=>{ ch.data.labels=labels; ch.data.datasets[0].data=r.map(x=>x[key]||0); ch.update(); };
    set(charts.speed,'speed'); set(charts.range,'altitude_proxy'); set(charts.accel,'acceleration'); set(charts.vol,'heading'); set(charts.conf,'confidence');

    const objRows = await j('/api/analytics/tracks?limit=1000');
    const buckets = {};
    objRows.forEach(x=>{ const b=Math.floor(x.timestamp/5)*5; buckets[b]=(buckets[b]||new Set()); buckets[b].add(x.track_id); });
    const ks = Object.keys(buckets).sort();
    charts.count.data.labels = ks.map(k=>new Date(k*1000).toLocaleTimeString());
    charts.count.data.datasets[0].data = ks.map(k=>buckets[k].size);
    charts.count.update();
  }catch(e){ console.warn('analytics refresh failed', e); }
}

function sevClass(rule){
  if(['circling','rapid_approach'].includes(rule)) return 'high';
  if(rule==='hover') return 'medium';
  return 'low';
}

async function refreshAlerts(){
  try{
    const status = $('#alertFilter').value;
    const rows = await j(`/api/alerts/queue?status=${status}&limit=120`);
    $('#alertTable tbody').innerHTML = rows.map(a=>`
      <tr>
        <td><span class="sev ${sevClass(a.rule)}"></span>${a.severity}</td><td>${a.id}</td><td>${new Date(a.timestamp*1000).toLocaleString()}</td>
        <td>${a.rule}</td><td>${a.track_id}</td>
        <td><select data-id="${a.id}">${['active','monitoring','escalated','resolved','archived'].map(s=>`<option ${s===a.status?'selected':''}>${s}</option>`).join('')}</select></td>
        <td><button data-resolve="${a.id}">Resolve</button></td>
      </tr>`).join('');

    $$('#alertTable select').forEach(s=>s.onchange=()=>fetch(`/api/alerts/${s.dataset.id}/status`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({status:s.value})}));
    $$('#alertTable button').forEach(b=>b.onclick=()=>fetch(`/api/alerts/${b.dataset.resolve}/status`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({status:'resolved'})}).then(refreshAlerts));
  }catch(e){ console.warn('alerts refresh failed', e); }
>>>>>>> theirs
}

function initEvents(){
  const ev = new EventSource('/api/events');
  ev.addEventListener('alert', (e)=>{
    const d = JSON.parse(e.data);
    $('#alertBanner').style.display='block';
    $('#alertBanner').textContent = `ALERT: ${d.rule} · Track ${d.track_id}`;
    setTimeout(()=>$('#alertBanner').style.display='none', 3500);
  });
}

initCharts();
initEvents();
<<<<<<< ours
setInterval(refreshStatus, 1000);
setInterval(refreshObjects, 1300);
setInterval(refreshTactical, 1000);
setInterval(refreshIncidents, 5000);
setInterval(refreshAnalytics, 3000);
setInterval(refreshAlerts, 4000);
$('#rangeSelect').onchange = refreshAnalytics;
$('#alertFilter').onchange = refreshAlerts;
refreshStatus(); refreshObjects(); refreshTactical(); refreshIncidents(); refreshAlerts();
=======
setInterval(refreshCore, 1200);
setInterval(refreshIncidents, 7000);
setInterval(refreshAnalytics, 4500);
setInterval(refreshAlerts, 5000);
$('#rangeSelect').onchange = refreshAnalytics;
$('#alertFilter').onchange = refreshAlerts;
refreshCore(); refreshIncidents(); refreshAlerts();
>>>>>>> theirs
