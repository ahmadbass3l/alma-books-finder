/* ═══════════════════════════════════════════════════
   ALMA BOOKS FINDER – Frontend Logic
   Fetches books.json, renders cards, handles search/filter/sort
   ═══════════════════════════════════════════════════ */

(function () {
  'use strict';

  // ── Config ──
  // When served from GitHub Pages, data/ is at the repo root
  var DATA_URL = '../data/books.json';

  // ── DOM refs ──
  var grid = document.getElementById('booksGrid');
  var emptyState = document.getElementById('emptyState');
  var loadingState = document.getElementById('loadingState');
  var searchInput = document.getElementById('searchInput');
  var typeFilter = document.getElementById('typeFilter');
  var langFilter = document.getElementById('langFilter');
  var sortSelect = document.getElementById('sortSelect');
  var bookCountEl = document.getElementById('bookCount');
  var lastUpdatedEl = document.getElementById('lastUpdated');

  var allBooks = [];

  // ── Theme toggle ──
  var toggle = document.querySelector('[data-theme-toggle]');
  var root = document.documentElement;
  var theme = matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark';
  root.setAttribute('data-theme', theme);
  updateIcon();

  if (toggle) {
    toggle.addEventListener('click', function () {
      theme = theme === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', theme);
      updateIcon();
    });
  }

  function updateIcon() {
    if (!toggle) return;
    toggle.innerHTML = theme === 'dark'
      ? '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="5"/><path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42"/></svg>'
      : '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>';
  }

  // ── Type labels ──
  var TYPE_LABELS = {
    children: 'Kinderbuch',
    novel: 'Roman',
    short_story: 'Kurzgeschichte',
    poetry: 'Gedicht',
    article: 'Artikel',
    book: 'Buch'
  };

  var LANG_LABELS = {
    de: 'DE', en: 'EN', fr: 'FR', es: 'ES', it: 'IT', pt: 'PT',
    nl: 'NL', ru: 'RU', pl: 'PL', ja: 'JA', zh: 'ZH'
  };

  // ── Fetch data ──
  function loadBooks() {
    loadingState.hidden = false;
    grid.innerHTML = '';

    fetch(DATA_URL)
      .then(function (res) {
        if (!res.ok) throw new Error('HTTP ' + res.status);
        return res.json();
      })
      .then(function (data) {
        allBooks = data.books || [];
        loadingState.hidden = true;

        // Show last updated
        if (data.last_updated) {
          var d = new Date(data.last_updated);
          lastUpdatedEl.textContent = 'Letzte Aktualisierung: ' + d.toLocaleDateString('de-DE', {
            year: 'numeric', month: 'long', day: 'numeric'
          });
        }

        renderBooks();
      })
      .catch(function (err) {
        loadingState.hidden = true;
        grid.innerHTML = '<p style="color:var(--color-text-faint);text-align:center;padding:var(--space-8);">Fehler beim Laden der Bücher: ' + err.message + '</p>';
        console.error('Failed to load books:', err);
      });
  }

  // ── Render ──
  function renderBooks() {
    var filtered = filterAndSort(allBooks);
    bookCountEl.textContent = filtered.length + (filtered.length === 1 ? ' Buch' : ' Bücher');

    if (filtered.length === 0) {
      grid.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    grid.innerHTML = filtered.map(bookCard).join('');
  }

  function bookCard(book) {
    var coverHtml = book.cover_url
      ? '<img class="book-cover" src="' + escHtml(book.cover_url) + '" alt="Cover: ' + escHtml(book.title) + '" loading="lazy" onerror="this.parentElement.innerHTML=\'<div class=book-cover-placeholder>A</div>\'">'
      : '<div class="book-cover-placeholder">A</div>';

    var langs = (book.languages || []).map(function (l) {
      return '<span class="book-lang">' + (LANG_LABELS[l] || l.toUpperCase()) + '</span>';
    }).join('');

    var typeLabel = TYPE_LABELS[book.type] || 'Buch';

    // Prefer German description, then English
    var desc = book.description_de || book.description_en || '';
    if (desc.length > 250) desc = desc.substring(0, 247) + '...';

    var year = book.year ? ' (' + book.year + ')' : '';

    var linkHtml = '';
    if (book.read_link) {
      var linkLang = book.read_link_lang ? ' [' + (LANG_LABELS[book.read_link_lang] || book.read_link_lang.toUpperCase()) + ']' : '';
      linkHtml = '<a class="book-link" href="' + escHtml(book.read_link) + '" target="_blank" rel="noopener">Lesen' + linkLang + ' →</a>';
    }
    if (book.source_url) {
      linkHtml += '<a class="book-source" href="' + escHtml(book.source_url) + '" target="_blank" rel="noopener">' + escHtml(book.source) + '</a>';
    }

    return '<article class="book-card">' +
      '<div class="book-cover-wrap">' + coverHtml + '</div>' +
      '<div class="book-body">' +
        '<div class="book-meta-top"><span class="book-type">' + escHtml(typeLabel) + '</span>' + langs + '</div>' +
        '<h3 class="book-title">' + escHtml(book.title) + '</h3>' +
        '<div class="book-author">' + escHtml(book.author) + year + '</div>' +
        (desc ? '<p class="book-desc">' + escHtml(desc) + '</p>' : '') +
        '<div class="book-footer">' + linkHtml + '</div>' +
      '</div>' +
    '</article>';
  }

  // ── Filter & Sort ──
  function filterAndSort(books) {
    var query = (searchInput.value || '').toLowerCase().trim();
    var typeVal = typeFilter.value;
    var langVal = langFilter.value;
    var sortVal = sortSelect.value;

    var result = books.filter(function (b) {
      if (typeVal && b.type !== typeVal) return false;
      if (langVal && !(b.languages || []).includes(langVal)) return false;
      if (query) {
        var haystack = [
          b.title, b.author, b.description_en, b.description_de,
          (b.subjects || []).join(' ')
        ].join(' ').toLowerCase();
        if (haystack.indexOf(query) === -1) return false;
      }
      return true;
    });

    result.sort(function (a, b) {
      if (sortVal === 'newest') return (b.year || 0) - (a.year || 0);
      if (sortVal === 'oldest') return (a.year || 9999) - (b.year || 9999);
      if (sortVal === 'title') return (a.title || '').localeCompare(b.title || '', 'de');
      return 0;
    });

    return result;
  }

  function escHtml(str) {
    if (!str) return '';
    return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  // ── Events ──
  var debounceTimer;
  searchInput.addEventListener('input', function () {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(renderBooks, 200);
  });
  typeFilter.addEventListener('change', renderBooks);
  langFilter.addEventListener('change', renderBooks);
  sortSelect.addEventListener('change', renderBooks);

  // ── Init ──
  loadBooks();
})();
