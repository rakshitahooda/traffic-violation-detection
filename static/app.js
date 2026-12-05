// Original synthetic prototype UI. No real model inference in browser.
// Live camera mode uses getUserMedia preview plus a labelled synthetic overlay.
const canvas = document.getElementById('scene');
const ctx = canvas.getContext('2d');
const logBody = document.getElementById('logBody');
const cam = document.getElementById('cam');
const camOverlay = document.getElementById('camOverlay');
const camMsg = document.getElementById('camMsg');
let running = false, paused = false, frame = 0, timer = null;
let vehicles = [];

function plateFor(id) {
  const letters = 'ABCDEFGHJKLMNPRSTUVWXYZ';
  let s = 'track-' + id, h = 0;
  for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0;
  let p = '';
  for (let i = 0; i < 3; i++) p += letters[(h >> (i * 3)) % letters.length];
  return p + '-' + (100 + (h % 900));
}

function draw() {
  const entryX = +document.getElementById('entryX').value;
  const exitX = +document.getElementById('exitX').value;
  ctx.fillStyle = '#1a1236'; ctx.fillRect(0, 0, 1280, 720);
  ctx.fillStyle = '#2a1f52'; ctx.fillRect(0, 480, 1280, 240);
  ctx.fillStyle = '#8b6cff'; ctx.fillRect(entryX, 90, exitX - entryX, 560);
  ctx.fillStyle = '#221647'; ctx.fillRect(entryX + 6, 96, exitX - entryX - 12, 548);
  ctx.fillStyle = '#f4f1ff'; ctx.font = 'bold 20px system-ui';
  ctx.fillText('MONITORING ZONE', entryX + 18, 130);
  ctx.fillStyle = '#ffb347'; ctx.fillText('LIVE SYNTHETIC FEED', 24, 40);
  ctx.fillStyle = '#c9c2e8'; ctx.font = '16px system-ui';
  ctx.fillText('Frame ' + frame + '  |  Synthetic prototype, not enforcement', 24, 68);

  vehicles.forEach(v => {
    ctx.fillStyle = v.color; ctx.fillRect(v.x, v.y, 150, 80);
    ctx.fillStyle = '#0d0820'; ctx.fillRect(v.x + 22, v.y + 16, 44, 34);
    ctx.strokeStyle = '#fff'; ctx.lineWidth = 3; ctx.strokeRect(v.x, v.y, 150, 80);
    ctx.fillStyle = '#fff'; ctx.font = 'bold 16px system-ui';
    ctx.fillText('ID ' + v.id, v.x + 10, v.y + 70);
    // Plate zoom inset
    ctx.fillStyle = '#fff'; ctx.fillRect(v.x, v.y - 62, 150, 48);
    ctx.fillStyle = '#160f2e'; ctx.font = 'bold 20px monospace';
    ctx.fillText(v.plate, v.x + 18, v.y - 30);
    // Seatbelt zoom inset
    ctx.fillStyle = '#160f2e'; ctx.fillRect(v.x + 82, v.y + 108, 150, 48);
    ctx.fillStyle = v.belt === 'worn' ? '#7dffa8' : '#ff7070'; ctx.font = 'bold 16px system-ui';
    ctx.fillText('Belt: ' + v.belt, v.x + 92, v.y + 138);
  });

  // Evidence panel in scene
  ctx.fillStyle = 'rgba(20,12,45,.92)'; ctx.fillRect(880, 540, 380, 160);
  ctx.fillStyle = '#f4f1ff'; ctx.font = 'bold 18px system-ui';
  ctx.fillText('Evidence at exit', 900, 572);
  ctx.font = '15px system-ui'; ctx.fillStyle = '#c9c2e8';
  ctx.fillText('Plate + seatbelt linked when vehicle exits.', 900, 600);
  ctx.fillText('Full frame, plate close-up, status saved.', 900, 626);
  ctx.fillText('See log on right for records.', 900, 652);
}

function step() {
  if (!running || paused) return;
  frame++;
  if (frame % 50 === 1) {
    const lanes = [240, 350, 460];
    const id = vehicles.length + 1 + Math.floor(frame / 50);
    vehicles.push({ id, x: 30, y: lanes[(id - 1) % 3], color: ['#7c5cff','#3aa0ff','#ff6b9d','#ffb347'][id % 4], plate: plateFor(id), belt: id % 3 === 0 ? 'not_worn' : 'worn' });
  }
  const exitX = +document.getElementById('exitX').value;
  vehicles.forEach(v => v.x += 16);
  const exited = vehicles.filter(v => v.x > exitX);
  exited.forEach(v => addLog(v));
  vehicles = vehicles.filter(v => v.x <= exitX + 40);
  draw();
}

function addLog(v) {
  const result = v.belt === 'worn' ? 'Clear' : 'Seatbelt violation';
  const tr = document.createElement('tr');
  tr.innerHTML = '<td>ID ' + v.id + '</td><td>' + v.plate + '</td><td>' + v.belt + '</td><td>' + result + '</td>';
  if (logBody.firstChild && logBody.textContent.includes('No exits')) logBody.innerHTML = '';
  logBody.prepend(tr);
}

document.getElementById('simBtn').onclick = () => {
  running = true; paused = false;
  if (!timer) timer = setInterval(step, 50);
};
document.getElementById('pauseBtn').onclick = () => { paused = !paused; };
document.getElementById('resetBtn').onclick = () => {
  vehicles = []; frame = 0;
  logBody.innerHTML = '<tr><td colspan="4">No exits yet. Start the simulation.</td></tr>';
  draw();
};
document.getElementById('exportBtn').onclick = async () => {
  const res = await fetch('/api/evidence');
  const data = await res.json();
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'evidence.json'; a.click();
};
document.getElementById('liveBtn').onclick = async () => {
  canvas.hidden = true; cam.hidden = false; camOverlay.hidden = false;
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ video: true });
    cam.srcObject = stream; camMsg.hidden = false;
    camMsg.textContent = 'Live camera preview is on. Detection boxes here are a labelled synthetic overlay for demo, not real model output.';
    const octx = camOverlay.getContext('2d');
    setInterval(() => {
      if (cam.hidden) return;
      octx.clearRect(0, 0, 1280, 720);
      octx.strokeStyle = '#ffb347'; octx.lineWidth = 4;
      octx.strokeRect(420, 240, 380, 220);
      octx.fillStyle = '#fff'; octx.font = 'bold 22px system-ui';
      octx.fillText('SYNTHETIC OVERLAY - ID 1 - ' + plateFor(1), 430, 230);
    }, 800);
  } catch (e) {
    camMsg.hidden = false;
    camMsg.textContent = 'No camera permission or no camera found. Synthetic simulation still works. This is expected on many servers.';
  }
};
draw();
