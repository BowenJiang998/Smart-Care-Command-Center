/* AI-assisted presentation only. Positions interpolate the team's completed report.
   No alerts are assigned, escalated, scored, or routed by this browser code. */
(function () {
  'use strict';
  const NS = 'http://www.w3.org/2000/svg';
  const colors = ['#127f91', '#7754bb', '#bd5278', '#3465ac', '#82722c', '#526b45'];
  let data = null, time = 0, playing = false, speed = 300, last = null;
  let lastPanel = -Infinity, dirty = true, selectedBuilding = null;
  let nodes = {}, robots = {}, tripPaths = {}, byRobot = {}, locations = {};
  const $ = id => document.getElementById(id);
  const escape = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  function clock(t) {
    t = Math.max(0, Math.floor(t));
    const days = Math.floor(t / 86400), hours = Math.floor(t % 86400 / 3600);
    return (days ? 'Day ' + (days + 1) + ' · ' : '') + [hours, Math.floor(t % 3600 / 60), t % 60].map(n => String(n).padStart(2,'0')).join(':');
  }
  function svg(tag, attrs, parent, text) {
    const node = document.createElementNS(NS, tag);
    Object.entries(attrs).forEach(([k,v]) => node.setAttribute(k,v));
    if (text !== undefined) node.textContent = text;
    if (parent) parent.appendChild(node);
    return node;
  }
  function point(id) { const p = locations[id]; return [460 + p.x * .75, 440 - p.y * .75]; }
  const label = id => locations[id]?.name || ('Building ' + id);
  const color = i => colors[(i-1) % colors.length];
  function line(path) { return path.map(id => point(id).join(',')).join(' '); }

  function buildMap() {
    const host = $('neighborhood-scene'); host.replaceChildren();
    const root = svg('svg', {viewBox:'0 0 920 880', role:'img', 'aria-label':'44-building circular neighborhood and moving care robots'}, host);
    svg('rect',{width:920,height:880,rx:24,fill:'#e9f2eb'},root);
    svg('circle',{cx:460,cy:440,r:290,fill:'#dfecdf'},root);
    svg('circle',{cx:460,cy:440,r:210,fill:'none',stroke:'#d5e5d6','stroke-width':1},root);
    svg('text',{x:460,y:420,'text-anchor':'middle',class:'park-title'},root,'SMART CARE');
    svg('text',{x:460,y:443,'text-anchor':'middle',class:'park-subtitle'},root,'NEIGHBORHOOD / 44 HOMES');
    svg('text',{x:460,y:467,'text-anchor':'middle',class:'park-subtitle'},root,'Playback of a completed scenario');
    data.roads.forEach(([a,b]) => {
      const [x,y]=point(a), [xx,yy]=point(b);
      svg('line',{x1:x,y1:y,x2:xx,y2:yy,stroke:'#c9d4cc','stroke-width':14,'stroke-linecap':'round'},root);
      svg('line',{x1:x,y1:y,x2:xx,y2:yy,stroke:'#f8fbf6','stroke-width':2,'stroke-dasharray':'5 8'},root);
    });
    tripPaths = {};
    for (let i=1;i<=data.robot_count;i++) tripPaths[i]=svg('polyline',{fill:'none',stroke:color(i),'stroke-width':5,opacity:0,'stroke-linecap':'round','stroke-linejoin':'round'},root);
    nodes = {};
    data.locations.forEach(p => {
      const [x,y] = point(p.id), base = p.id === data.base;
      const group=svg('g',{transform:`translate(${x},${y})`,role:'button',tabindex:0,'aria-label':p.name},root);
      const halo=svg('circle',{r:23,fill:'#fff',stroke:'#b8cbbd','stroke-width':2},group);
      svg('path',{d:base?'M-13,-10 H13 V13 H-13 Z':'M-13,-2 L0,-14 L13,-2 V13 H-13 Z',fill:base?'#203f58':'#fff9ec',stroke:'#5c7465','stroke-width':1.5},group);
      svg('rect',{x:-3,y:4,width:6,height:9,fill:base?'#85d6dc':'#b98759',rx:1},group);
      svg('rect',{x:5,y:0,width:4,height:4,fill:'#a5d9e6'},group);
      const badge=svg('text',{x:0,y:base?-31:-28,'text-anchor':'middle',class:'map-priority'},group);
      const vx=x-460, vy=y-440, length=Math.hypot(vx,vy)||1;
      svg('text',{x:vx/length*39,y:vy/length*39+4,'text-anchor':'middle',class:'building-label'},group,base?'BASE':String(p.id));
      svg('title',{},group,p.name);
      const inspect=()=>{selectedBuilding=p.id;dirty=true;lastPanel=-Infinity;};
      group.addEventListener('click',inspect);
      group.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();inspect();}});
      nodes[p.id]={group,halo,badge};
    });
    robots={};
    for(let i=1;i<=data.robot_count;i++) {
      const g=svg('g',{},root), body=svg('g',{},g);
      // Original blocky character, drawn as individually moving vector pieces.
      svg('ellipse',{cx:0,cy:8,rx:12,ry:4,fill:'#12394e',opacity:.16},g);
      const leg1=svg('rect',{x:-7,y:-7,width:6,height:15,rx:1,fill:'#294b68'},body);
      const leg2=svg('rect',{x:1,y:-7,width:6,height:15,rx:1,fill:'#294b68'},body);
      svg('rect',{x:-10,y:-25,width:20,height:21,rx:3,fill:color(i),stroke:'#fff','stroke-width':1},body);
      svg('rect',{x:-15,y:-23,width:5,height:18,rx:2,fill:color(i)},body);
      svg('rect',{x:10,y:-23,width:5,height:18,rx:2,fill:color(i)},body);
      svg('rect',{x:-8,y:-42,width:16,height:16,rx:4,fill:'#f0c68d',stroke:'#bc8c57','stroke-width':1},body);
      svg('path',{d:'M-8,-36 V-42 H8 V-36 L2,-39 Z',fill:'#493c35'},body);
      svg('circle',{cx:-3,cy:-33,r:1,fill:'#263746'},body);svg('circle',{cx:3,cy:-33,r:1,fill:'#263746'},body);
      svg('text',{x:0,y:-12,'text-anchor':'middle',fill:'white','font-size':9,'font-weight':800},body,String(i));
      svg('rect',{x:-22,y:-59,width:44,height:14,rx:5,fill:'#16364b'},g);
      svg('text',{x:0,y:-49,'text-anchor':'middle',fill:'white','font-size':9},g,'Robot '+i);
      robots[i]={g,body,leg1,leg2};
    }
  }

  function robotAt(number) {
    let location=data.base;
    for(const trip of byRobot[number]) {
      if(time < trip.decision) break;
      if(time < trip.depart) return {mode:'Preparing',location:trip.origin,trip};
      if(time < trip.arrive) return {mode:'Traveling',trip};
      if(time < trip.available) return {mode:'Assisting',location:trip.destination,trip};
      location=trip.destination;
    }
    return {mode:'Available',location};
  }
  function positionOnPath(trip) {
    const total=trip.edge_meters.reduce((a,b)=>a+b,0);
    let distance=Math.max(0,Math.min(1,(time-trip.depart)/Math.max(.001,trip.arrive-trip.depart)))*total;
    for(let i=0;i<trip.edge_meters.length;i++) {
      const meters=trip.edge_meters[i];
      if(distance<=meters || i===trip.edge_meters.length-1) {
        const a=point(trip.path[i]),b=point(trip.path[i+1]),k=meters?distance/meters:1;
        return [a[0]+(b[0]-a[0])*k,a[1]+(b[1]-a[1])*k];
      }
      distance-=meters;
    }
    return point(trip.destination);
  }
  function frame(now) {
    for(let i=1;i<=data.robot_count;i++) {
      const p=robotAt(i),r=robots[i],xy=p.mode==='Traveling'?positionOnPath(p.trip):point(p.location);
      const offset=((i-1)%5-2)*7;
      const bob=playing&&p.mode==='Traveling'?Math.sin(now/95)*1.5:0;
      r.g.setAttribute('transform',`translate(${xy[0]+offset},${xy[1]-5+bob})`);
      const swing=playing&&p.mode==='Traveling'?Math.sin(now/95)*20:0;
      r.leg1.setAttribute('transform',`rotate(${swing} -4 -6)`);
      r.leg2.setAttribute('transform',`rotate(${-swing} 4 -6)`);
      tripPaths[i].setAttribute('opacity',p.mode==='Traveling'?.8:0);
      if(p.mode==='Traveling') tripPaths[i].setAttribute('points',line(p.trip.path));
    }
  }

  // Statuses below are display phases of supplied timestamps, not new simulation decisions.
  function phase(activity, trip) {
    if(activity.alert_seconds===undefined || time<activity.alert_seconds) return null;
    if(!trip || time<trip.decision) return 'Waiting';
    if(time<trip.depart) return 'Preparing';
    if(time<trip.arrive) return 'En route';
    if(time<trip.available) return 'Assisting';
    return 'Completed';
  }
  function panels() {
    const clockNode=$('playback-clock');if(clockNode)clockNode.textContent=clock(time);
    $('time-readout').textContent=clock(time)+' / '+clock(data.end);
    if(document.activeElement!==$('seek')) $('seek').value=time;
    let waiting=[],active=[],completed=0;
    const badges={};
    Object.entries(data.activities).forEach(([id,a])=>{
      const trip=data.tripById[id],status=phase(a,trip);
      if(!status)return;
      if(status==='Completed'){completed++;return;}
      const item={id,a,trip,status};
      if(status==='Waiting')waiting.push(item);else active.push(item);
      if(!badges[a.building])badges[a.building]=item;
    });
    for(const [id,node] of Object.entries(nodes)) {
      const item=badges[id];
      node.halo.setAttribute('stroke',Number(id)===selectedBuilding?'#007e90':item?'#c66d32':'#b8cbbd');
      node.halo.setAttribute('stroke-width',item||Number(id)===selectedBuilding?4:2);
      node.badge.textContent=item?(item.a.priority||'Alert'):'';
    }
    const chronological=(a,b)=>a.a.alert_seconds-b.a.alert_seconds||a.id.localeCompare(b.id);
    waiting.sort(chronological);active.sort(chronological);
    $('queue-summary').textContent=`${waiting.length} waiting · ${active.length} active · ${completed} completed`;
    function card(item) {
      const a=item.a;
      const description=item.status==='Waiting'?'Waiting '+clock(time-a.alert_seconds):
        item.status==='Preparing'?'Departing in '+clock(item.trip.depart-time):
        item.status==='En route'?'Arrival in '+clock(item.trip.arrive-time):'Assistance ends in '+clock(item.trip.available-time);
      return `<article class="alert-card"><div><b class="priority ${escape(a.priority)}">${escape(a.priority||'—')}</b><span>${escape(item.status)}</span></div><strong>${escape(label(a.building))}</strong><p>${escape(a.activity)} · ${escape(a.result)}</p><p>${escape(description)}${item.trip?' · Robot '+escape(item.trip.robot):''}</p></article>`;
    }
    $('playback-queue').innerHTML='<p class="hint">Listed by alert time, not a new dispatch ranking.</p><h3>Waiting</h3>'+
      (waiting.slice(0,30).map(card).join('')||'<p class="empty">No waiting alerts.</p>')+
      (waiting.length>30?`<p class="hint">Showing 30 of ${waiting.length} waiting alerts.</p>`:'')+
      '<h3>In progress</h3>'+(active.map(card).join('')||'<p class="empty">No active responses.</p>');
    let fleet='';
    for(let i=1;i<=data.robot_count;i++) {
      const p=robotAt(i),trip=p.trip;
      const where=p.mode==='Traveling'?`${label(trip.origin)} → ${label(trip.destination)}`:label(p.location);
      const finish=trip?(p.mode==='Preparing'?trip.depart:p.mode==='Traveling'?trip.arrive:trip.available):null;
      fleet+=`<article class="robot-card" style="border-top-color:${color(i)}"><strong>Robot ${i}</strong><span class="robot-mode">${p.mode}</span><p>${escape(where)}</p><small>${finish===null?'Ready for next supplied assignment':clock(finish-time)+' remaining'}</small></article>`;
    }
    $('fleet-status').innerHTML=fleet;
    inspector();
    $('play').textContent=playing?'Pause':'Play';
  }
  function inspector() {
    if(selectedBuilding===null)return;
    const rows=Object.entries(data.activities).filter(([,a])=>a.building===selectedBuilding)
      .sort((a,b)=>a[1].start_seconds-b[1].start_seconds).map(([id,a])=>{
        const trip=data.tripById[id];
        const st=time<a.start_seconds?'Not started':phase(a,trip)||'No alert triggered yet';
        return '<tr>'+[clock(a.start_seconds),a.activity,a.result,st,trip?'Robot '+trip.robot:'—',trip?clock(trip.arrive):'—'].map(v=>'<td>'+escape(v)+'</td>').join('')+'</tr>';
      }).join('');
    $('building-inspector').innerHTML=`<h3>${escape(label(selectedBuilding))}</h3><p class="hint">Activity/result columns describe the completed scenario; playback phase reflects the current clock.</p><div class="table-scroll"><table><thead><tr><th>Start</th><th>Activity</th><th>Final detector result</th><th>Playback phase</th><th>Assigned robot</th><th>Scheduled arrival</th></tr></thead><tbody>${rows||'<tr><td colspan="6">No scheduled resident activities at this location.</td></tr>'}</tbody></table></div>`;
  }
  function controls() {
    $('playback-controls').innerHTML='<div class="playback-buttons"><button id="play">Play</button><button id="reset">Reset</button><button id="next-event">Next event</button><label for="speed">Speed</label><select id="speed">'+[1,30,60,300,900,3600].map(n=>`<option value="${n}" ${n===speed?'selected':''}>${n}×</option>`).join('')+'</select><span id="time-readout"></span></div><input id="seek" type="range" min="0" max="'+data.end+'" step="1" value="0" aria-label="Playback time">';
    $('play').onclick=()=>{if(time>=data.end)time=0;playing=!playing;last=null;dirty=true;};
    $('reset').onclick=()=>{time=0;playing=false;dirty=true;};
    $('speed').onchange=e=>{speed=Number(e.target.value);last=null;};
    $('seek').oninput=e=>{time=Number(e.target.value);last=null;dirty=true;};
    $('next-event').onclick=()=>{
      const moments=Object.values(data.activities).map(a=>a.alert_seconds).filter(t=>t!==undefined)
        .concat(data.trips.flatMap(t=>[t.decision,t.depart,t.arrive,t.available]));
      time=Math.min(...moments.filter(t=>t>time+.01),data.end);playing=false;dirty=true;
    };
  }
  function tick(now) {
    if(data) {
      if(last!==null&&playing)time=Math.min(data.end,time+Math.min((now-last)/1000,.25)*speed);
      last=now;if(time>=data.end)playing=false;
      if(playing||dirty){frame(now);if(dirty||now-lastPanel>250){panels();lastPanel=now;}dirty=false;}
    }
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
  function load(supplied) {
    playing=false;last=null;time=0;selectedBuilding=null;lastPanel=-Infinity;
    if($('building-inspector'))$('building-inspector').textContent='Click any numbered building on the map.';
    if(!supplied) {
      data=null;
      if($('neighborhood-scene'))$('neighborhood-scene').innerHTML='<div class="scene-empty"><strong>Your neighborhood is ready.</strong><p>Run a scenario to animate the team’s actual dispatch report.</p></div>';
      for(const id of ['playback-controls','playback-queue','queue-summary','fleet-status','playback-clock'])if($(id))$(id).replaceChildren();
      if($('building-inspector'))$('building-inspector').textContent='Click any numbered building on the map.';
      return;
    }
    data=JSON.parse(JSON.stringify(supplied));
    locations={};data.locations.forEach(p=>locations[p.id]=p);
    byRobot={};data.tripById={};
    for(let i=1;i<=data.robot_count;i++)byRobot[i]=[];
    data.trips.forEach(t=>{byRobot[t.robot].push(t);data.tripById[t.id]=t;});
    Object.values(byRobot).forEach(t=>t.sort((a,b)=>a.depart-b.depart));
    buildMap();controls();dirty=true;
  }
  window.SCCNeighborhood={load};
})();
