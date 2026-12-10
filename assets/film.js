'use strict';
(() => {
  const panel = document.getElementById('film');
  const player = document.getElementById('osh-film-player');
  function revealFilm() {
    if (location.hash !== '#film') return;
    panel.open = true;
    panel.scrollIntoView({block:'start', behavior:'instant'});
  }
  document.querySelectorAll('a[href="#film"]').forEach(link => {
    link.addEventListener('click', () => { panel.open = true; });
  });
  window.addEventListener('hashchange', revealFilm);
  revealFilm();
  panel.addEventListener('toggle', () => { if (!panel.open) player.pause(); });
  document.addEventListener('play', event => {
    if (event.target.tagName !== 'VIDEO') return;
    document.querySelectorAll('video').forEach(v => { if (v !== event.target) v.pause(); });
  }, true);
})();
