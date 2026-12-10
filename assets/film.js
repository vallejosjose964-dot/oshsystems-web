'use strict';
(() => {
  const player = document.getElementById('osh-film-player');
  const button = document.querySelector('#film .film-play');
  if (!player || !button) return;
  function play() {
    button.hidden = true; player.controls = true;
    player.play().catch(() => { button.hidden = false; });
  }
  player.controls = false;
  button.hidden = false;
  player.addEventListener("click", () => { if (!player.controls) play(); });
  button.addEventListener('click', play);
  document.querySelectorAll('a[href="#film"]').forEach(link => {
    link.addEventListener('click', event => {
      if (!event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey) play();
    });
  });
  player.addEventListener('play', () => { player.controls = true; button.hidden = true; });
  player.addEventListener('ended', () => { button.hidden = false; });
  document.addEventListener('play', event => {
    if (event.target.tagName !== 'VIDEO') return;
    document.querySelectorAll('video').forEach(v => { if (v !== event.target) v.pause(); });
  }, true);
})();
