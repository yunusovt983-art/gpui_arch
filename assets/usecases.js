(() => {
  const cv = document.getElementById('surface3d');
  if (!cv) return;
  const ctx = cv.getContext('2d');
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const NX = 36, NY = 28;
  let W = 0, H = 0, dpr = 1, ang = -0.62, elev = 0.55, drag = null, last = performance.now();
  const height = (x, y) =>
    0.22 * Math.sin(x * 2.3) * Math.cos(y * 2.0) +
    0.55 * Math.exp(-((x - 0.28) ** 2 + (y + 0.22) ** 2) * 1.7) -
    0.32 * Math.exp(-((x + 0.42) ** 2 + (y - 0.30) ** 2) * 3.3) +
    0.12 * Math.sin((x + y) * 3.1);

  function resize() {
    const r = cv.getBoundingClientRect();
    if (!r.width || !r.height) return;
    dpr = Math.min(devicePixelRatio || 1, 2);
    W = r.width; H = r.height;
    cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
    draw();
  }

  function project(x, y, v) {
    const ca = Math.cos(ang), sa = Math.sin(ang);
    const x1 = x * ca - v * sa;
    const z1 = x * sa + v * ca;
    const ce = Math.cos(elev), se = Math.sin(elev);
    const y1 = y * ce - z1 * se;
    const z2 = y * se + z1 * ce;
    const s = Math.min(W, H) * 0.56 / (1 + z2 * 0.12);
    return {x: W * .5 + x1 * s, y: H * .52 - y1 * s, z: z2};
  }

  function draw() {
    if (!W || !H) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    const grid = [];
    for (let j = 0; j < NY; j++) {
      const row = [];
      for (let i = 0; i < NX; i++) {
        const u = i / (NX - 1), v = j / (NY - 1);
        const x = (u - .5) * 1.85, z = (v - .5) * 1.55, h = height(x, z);
        const p = project(x, h, z);
        p.h = h; row.push(p);
      }
      grid.push(row);
    }
    // surface grid: faint horizontal / stronger columns
    ctx.lineWidth = .65;
    for (let j = 0; j < NY; j++) {
      for (let i = 0; i < NX - 1; i++) {
        const a = grid[j][i], b = grid[j][i + 1];
        const t = Math.max(0, Math.min(1, (a.h + b.h) * .5 + .32));
        ctx.strokeStyle = `hsla(${188 - t * 145}, 72%, 60%, ${0.15 + Math.max(0, .28 - (a.z + 1) * .05)})`;
        ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
      }
    }
    for (let i = 0; i < NX; i += 2) {
      ctx.beginPath();
      for (let j = 0; j < NY; j++) { const p = grid[j][i]; j ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y); }
      ctx.strokeStyle = 'rgba(140,225,238,.18)'; ctx.stroke();
    }
    // isolated highlights along the tallest crest
    let top = -9, tip = null;
    for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++) {
      const p = grid[j][i];
      if (p.h > top) { top = p.h; tip = p; }
    }
    if (tip) {
      ctx.beginPath(); ctx.arc(tip.x, tip.y, 2.2, 0, Math.PI * 2);
      ctx.fillStyle = '#ff9a5c'; ctx.shadowColor = '#ff9a5c'; ctx.shadowBlur = 12; ctx.fill(); ctx.shadowBlur = 0;
    }
  }

  cv.addEventListener('pointerdown', e => { drag = {x: e.clientX, y: e.clientY}; cv.setPointerCapture(e.pointerId); });
  cv.addEventListener('pointermove', e => {
    if (!drag) return;
    ang += (e.clientX - drag.x) * .006;
    elev = Math.max(.2, Math.min(1.1, elev + (e.clientY - drag.y) * .003));
    drag.x = e.clientX; drag.y = e.clientY; draw();
  });
  cv.addEventListener('pointerup', () => { drag = null; });
  cv.addEventListener('pointercancel', () => { drag = null; });
  new ResizeObserver(resize).observe(cv);
  addEventListener('resize', resize);
  resize();
  if (!reduce) requestAnimationFrame(function tick(t) {
    const dt = Math.min(40, t - last); last = t;
    if (!drag) ang += dt * 0.00006;
    draw(); requestAnimationFrame(tick);
  });
})();
