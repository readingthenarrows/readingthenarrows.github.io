/* Market ticker: slow auto-scroll (one loop ≈ 110 s), draggable with the mouse or a finger,
   and the mouse wheel / trackpad moves it forward or back. Auto-scroll resumes 1 s after release. */
{
  const tk = document.querySelector('.ticker');
  const run = tk && tk.querySelector('.run');
  if (run) {
    tk.classList.add('js');
    const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let x = 0, half = 0, speed = 0, dragging = false, lastX = 0, moved = 0, pauseUntil = 0, last = performance.now();
    const measure = () => { half = run.scrollWidth / 2; speed = half / 170000; };
    const wrap = () => { if (half > 0) { while (x <= -half) x += half; while (x > 0) x -= half; } };
    const paint = () => { wrap(); run.style.transform = `translateX(${x}px)`; };
    const frame = (now) => {
      const dt = Math.min(now - last, 100); last = now;
      if (!still && !dragging && now > pauseUntil) x -= speed * dt;
      paint(); requestAnimationFrame(frame);
    };
    tk.addEventListener('pointerdown', (e) => {
      dragging = true; lastX = e.clientX; moved = 0;
      tk.setPointerCapture(e.pointerId); tk.classList.add('grab');
    });
    tk.addEventListener('pointermove', (e) => {
      if (!dragging) return;
      const dx = e.clientX - lastX; lastX = e.clientX; moved += Math.abs(dx); x += dx; paint();
    });
    const end = () => { if (!dragging) return; dragging = false; pauseUntil = performance.now() + 1000; tk.classList.remove('grab'); };
    tk.addEventListener('pointerup', end);
    tk.addEventListener('pointercancel', end);
    tk.addEventListener('wheel', (e) => {
      const d = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY;
      x -= d; pauseUntil = performance.now() + 1000; paint(); e.preventDefault();
    }, { passive: false });
    addEventListener('resize', measure);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(measure);
    measure(); requestAnimationFrame(frame);
  }
}
