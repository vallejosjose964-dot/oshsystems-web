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

// Accessible tabs with ordinary readable sections when scripting is unavailable.
(() => {
  const list = document.querySelector('.om-tabs');
  if (!list) return;
  const tabs = [...list.querySelectorAll('button')];
  const panels = tabs.map(t => document.getElementById(t.getAttribute('aria-controls')));
  function select(i) {
    tabs.forEach((tab, j) => {
      tab.tabIndex = i === j ? 0 : -1;
      tab.setAttribute('aria-selected', String(i === j));
      panels[j].hidden = i !== j;
    });
  }
  list.setAttribute('role', 'tablist');
  tabs.forEach((tab, i) => {
    tab.setAttribute('role', 'tab');
    panels[i].setAttribute('role', 'tabpanel');
    panels[i].setAttribute('aria-labelledby', tab.id);
    panels[i].tabIndex = 0;
    tab.addEventListener('click', () => select(i));
    tab.addEventListener('keydown', event => {
      const next = {ArrowLeft:i-1, ArrowRight:i+1, ArrowUp:i-2, ArrowDown:i+2,
        Home:0, End:tabs.length-1}[event.key];
      if (next === undefined) return;
      event.preventDefault();
      const j = (next + tabs.length) % tabs.length;
      select(j);
      tabs[j].focus();
    });
  });
  list.hidden = false;
  select(0);
  function revealCase() {
    const target = document.getElementById(location.hash.slice(1));
    const i = tabs.findIndex((tab,j) => tab === target || panels[j].contains(target));
    if (i >= 0) {
      select(i);
      target.scrollIntoView({block:'nearest'});
    }
  }
  revealCase();
  window.addEventListener('hashchange', revealCase);
})();

// Keep WeChat available while giving the Chinese email link the chosen subject.
(() => {
  const email = document.querySelector('#reach a.email');
  if (!email) return;
  const address = email.href;
  document.querySelectorAll('#partners [data-commercial-interest]').forEach(link => {
    link.addEventListener('click', () => {
      email.href = address + '?subject=' + encodeURIComponent('FARO / ' + link.dataset.commercialInterest);
    });
  });
})();
