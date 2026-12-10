'use strict';
(() => {
  // Posters are optional. Native video controls and source links work without JS.
  const show = video => {
    if (!video || !video.dataset.cover) return;
    video.poster = video.dataset.cover;
    delete video.dataset.cover;
  };
  const film = document.getElementById('film');
  const loadFilmCover = () => {
    if (film.open) show(film.querySelector('video'));
  };
  film.addEventListener('toggle', loadFilmCover);
  loadFilmCover();
  const demo = document.querySelector('#benchmark-video, .pc-film');
  if (demo && 'IntersectionObserver' in window) {
    const observer = new IntersectionObserver(entries => {
      if (!entries.some(entry => entry.isIntersecting)) return;
      show(demo);
      observer.disconnect();
    }, {rootMargin:'400px'});
    observer.observe(demo);
  } else show(demo);

  // English already expands nested reports through enhancements.js.
  if (document.documentElement.lang === 'zh-Hans') {
    const reveal = () => {
      const target = document.getElementById(location.hash.slice(1));
      if (target && target.matches('.osh-plans details')) target.open = true;
    };
    window.addEventListener('hashchange', reveal);
    reveal();
  }
})();
