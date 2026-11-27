/* Optional enhancements. Biography, research, and every paper are present in HTML. */
(() => {
  'use strict';

  const root = document.documentElement;
  const themeButton = document.querySelector('.theme-toggle');
  const syncThemeButton = () => {
    const dark = root.dataset.theme === 'dark';
    themeButton.setAttribute('aria-pressed', String(dark));
    themeButton.setAttribute('aria-label', dark ? 'Switch to light theme' : 'Switch to dark theme');
  };
  syncThemeButton();
  themeButton.addEventListener('click', () => {
    const theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
    root.dataset.theme = theme;
    try { localStorage.setItem('zw-theme', theme); } catch (error) { /* Theme still works without storage. */ }
    syncThemeButton();
  });

  const menuButton = document.querySelector('.menu-toggle');
  const nav = document.getElementById('main-nav');
  const closeMenu = (returnFocus = false) => {
    menuButton.setAttribute('aria-expanded', 'false');
    nav.classList.remove('is-open');
    if (returnFocus) menuButton.focus();
  };
  menuButton.addEventListener('click', () => {
    const open = menuButton.getAttribute('aria-expanded') !== 'true';
    menuButton.setAttribute('aria-expanded', String(open));
    nav.classList.toggle('is-open', open);
  });
  nav.addEventListener('click', event => {
    if (event.target.closest('a')) closeMenu();
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && nav.classList.contains('is-open')) closeMenu(true);
  });
  document.addEventListener('click', event => {
    if (!nav.contains(event.target) && !menuButton.contains(event.target)) closeMenu();
  });

  const publicationCards = [...document.querySelectorAll('.publication')];
  const yearGroups = [...document.querySelectorAll('.publication-year')];
  const search = document.getElementById('publication-search');
  const yearSelect = document.getElementById('publication-year');
  const status = document.getElementById('publication-status');
  const empty = document.getElementById('no-publications');
  const viewButtons = [...document.querySelectorAll('[data-view]')];
  const topicButtons = [...document.querySelectorAll('[data-topic]')];
  const state = { view: 'selected', topic: 'all' };
  const searchText = new Map(publicationCards.map(card => [card, card.querySelector('.publication-body').textContent.toLocaleLowerCase() + ' ' + card.querySelector('.publication-venue').textContent.toLocaleLowerCase()]));
  const filterPapers = () => {
    const terms = search.value.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);
    let visible = 0;
    for (const card of publicationCards) {
      const show = (state.view === 'all' || card.dataset.selected === 'true') &&
        (state.topic === 'all' || card.dataset.topics.split(' ').includes(state.topic)) &&
        (yearSelect.value === 'all' || card.dataset.year === yearSelect.value) &&
        terms.every(term => searchText.get(card).includes(term));
      card.hidden = !show;
      if (show) visible += 1;
    }
    for (const group of yearGroups) {
      group.hidden = ![...group.querySelectorAll('.publication')].some(card => !card.hidden);
    }
    for (const button of viewButtons) button.setAttribute('aria-pressed', String(button.dataset.view === state.view));
    for (const button of topicButtons) button.setAttribute('aria-pressed', String(button.dataset.topic === state.topic));
    empty.hidden = visible > 0;
    status.textContent = `${visible} ${visible === 1 ? 'publication' : 'publications'}${state.view === 'selected' ? ' in selected work' : ' in all work'}`;
  };
  for (const button of viewButtons) button.addEventListener('click', () => { state.view = button.dataset.view; filterPapers(); });
  for (const button of topicButtons) button.addEventListener('click', () => { state.topic = button.dataset.topic; filterPapers(); });
  search.addEventListener('input', filterPapers);
  yearSelect.addEventListener('change', filterPapers);
  document.getElementById('reset-filters').addEventListener('click', () => {
    state.view = 'all'; state.topic = 'all'; search.value = ''; yearSelect.value = 'all'; filterPapers(); search.focus();
  });

  // A direct publication permalink must reveal its paper, even outside Selected work.
  const revealLinkedPaper = () => {
    if (!location.hash.startsWith('#paper-')) return;
    const target = document.getElementById(location.hash.slice(1));
    if (!target || !target.classList.contains('publication')) return;
    state.view = 'all'; state.topic = 'all'; search.value = ''; yearSelect.value = 'all'; filterPapers();
    target.scrollIntoView({ block: 'start', behavior: 'instant' });
  };
  filterPapers();
  revealLinkedPaper();
  window.addEventListener('hashchange', revealLinkedPaper);

  for (const button of document.querySelectorAll('.copy-citation')) {
    button.addEventListener('click', async () => {
      const code = button.closest('.citation-panel').querySelector('code');
      const text = code.textContent;
      try {
        if (navigator.clipboard && window.isSecureContext) {
          await navigator.clipboard.writeText(text);
        } else {
          const selection = window.getSelection();
          const range = document.createRange();
          range.selectNodeContents(code); selection.removeAllRanges(); selection.addRange(range);
          const copied = document.execCommand('copy'); selection.removeAllRanges();
          if (!copied) throw new Error('Clipboard unavailable');
        }
        const original = button.innerHTML;
        button.textContent = 'Copied';
        document.getElementById('copy-status').textContent = 'BibTeX citation copied to clipboard.';
        window.setTimeout(() => { button.innerHTML = original; }, 1800);
      } catch (error) {
        const selection = window.getSelection();
        const range = document.createRange(); range.selectNodeContents(code); selection.removeAllRanges(); selection.addRange(range);
        document.getElementById('copy-status').textContent = 'Copy is unavailable. Citation text selected; use your browser’s copy command.';
      }
    });
  }

  if ('IntersectionObserver' in window) {
    const navLinks = [...nav.querySelectorAll('a')];
    const sections = navLinks.map(anchor => document.querySelector(anchor.getAttribute('href'))).filter(Boolean);
    const visibleSections = new Set();
    const updateNav = () => {
      const current = sections.filter(section => visibleSections.has(section.id)).at(-1);
      if (!current) return;
      for (const anchor of navLinks) {
        if (anchor.hash === '#' + current.id) anchor.setAttribute('aria-current', 'location');
        else anchor.removeAttribute('aria-current');
      }
    };
    const observer = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (entry.isIntersecting) visibleSections.add(entry.target.id);
        else visibleSections.delete(entry.target.id);
      }
      updateNav();
    }, { rootMargin: '-90px 0px -50% 0px', threshold: 0 });
    sections.forEach(section => observer.observe(section));
  }
})();
