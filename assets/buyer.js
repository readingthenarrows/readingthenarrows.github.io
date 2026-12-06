/* "What would a buyer do?": a button that opens three short lines underneath it (accordion). */
document.querySelectorAll('.buybox').forEach((box) => {
  const b = box.querySelector('.buybtn'), p = box.querySelector('.buypanel');
  if (!b || !p) return;
  b.addEventListener('click', () => { const o = p.hidden; p.hidden = !o; b.setAttribute('aria-expanded', String(o)); });
});
