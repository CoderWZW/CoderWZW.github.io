/* Optional enhancements. Biography, research, and every paper are present in HTML. */
(() => {
  'use strict';

  const root = document.documentElement;
  const labels = JSON.parse(document.getElementById('ui-copy').textContent);
  // Explicit page links keep the root English by default, even after a Chinese visit.
  for (const languageLink of document.querySelectorAll('[data-language]')) {
    languageLink.addEventListener('click', () => {
      const destination = new URL(languageLink.getAttribute('href'), window.location.href);
      destination.hash = window.location.hash;
      languageLink.href = destination.href;
    });
  }
  const themeButton = document.querySelector('.theme-toggle');
  const syncThemeButton = () => {
    const dark = root.dataset.theme === 'dark';
    themeButton.setAttribute('aria-pressed', String(dark));
    themeButton.setAttribute('aria-label', dark ? labels.switch_light : labels.switch_dark);
  };
  syncThemeButton();
  themeButton.addEventListener('click', () => {
    const theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
    root.dataset.theme = theme;
    try { localStorage.setItem('zw-theme', theme); } catch (error) { /* Theme still works without storage. */ }
    syncThemeButton();
  });

  const nav = document.getElementById('main-nav');

  const publicationCards = [...document.querySelectorAll('.publication')];
  const yearGroups = [...document.querySelectorAll('.publication-year')];
  const search = document.getElementById('publication-search');
  const yearSelect = document.getElementById('publication-year');
  const status = document.getElementById('publication-status');
  const empty = document.getElementById('no-publications');
  const viewButtons = [...document.querySelectorAll('[data-view]')];
  const topicButtons = [...document.querySelectorAll('[data-topic]')];
  const state = { view: 'selected', topic: 'all' };
  const searchText = new Map(publicationCards.map(card => [card, card.querySelector('.publication-body').textContent.toLocaleLowerCase() + ' ' + labels.author_alias]));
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
    status.textContent = (state.view === 'selected' ? labels.status_selected : labels.status_all)
      .replace('{count}', visible)
      .replace('{publication}', visible === 1 ? labels.publication_singular : labels.publication_plural);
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
        button.textContent = labels.copied;
        document.getElementById('copy-status').textContent = labels.copy_status;
        window.setTimeout(() => { button.innerHTML = original; }, 1800);
      } catch (error) {
        const selection = window.getSelection();
        const range = document.createRange(); range.selectNodeContents(code); selection.removeAllRanges(); selection.addRange(range);
        document.getElementById('copy-status').textContent = labels.copy_fallback;
      }
    });
  }

  if ('IntersectionObserver' in window) {
    const navLinks = [...nav.querySelectorAll('a')];
    const sections = navLinks.map(anchor => document.querySelector(anchor.getAttribute('href'))).filter(Boolean);
    const visibleSections = new Set();
    const updateNav = () => {
      const current = sections.find(section => visibleSections.has(section.id));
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
    }, { rootMargin: '-100px 0px -50% 0px', threshold: 0 });
    sections.forEach(section => observer.observe(section));
  }
})();
