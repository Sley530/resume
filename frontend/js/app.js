// Site behaviour + resume API client (counters, reactions, live status).
// The API lives on the same origin under /api (proxied by Nginx).
(() => {
  'use strict';

  const API = '/api';
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
  const fmt = (n) => Number(n).toLocaleString('en-US');
  const num = (el) => parseInt(String(el.textContent).replace(/\D/g, ''), 10) || 0;
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  const session = {
    get: (k) => { try { return sessionStorage.getItem(k); } catch { return null; } },
    set: (k, v) => { try { sessionStorage.setItem(k, v); } catch { /* private mode */ } },
  };

  async function api(path, { method = 'GET', timeout = 5000 } = {}) {
    const ctrl = new AbortController();
    const t = setTimeout(() => ctrl.abort(), timeout);
    try {
      const res = await fetch(API + path, { method, signal: ctrl.signal, headers: { Accept: 'application/json' } });
      if (!res.ok) throw new Error(`${method} ${path} -> ${res.status}`);
      return await res.json();
    } finally {
      clearTimeout(t);
    }
  }

  // ---------------------------------------------------------------------------
  // UI
  // ---------------------------------------------------------------------------
  function initTheme() {
    const root = document.documentElement;
    $$('[data-theme-toggle]').forEach((btn) => {
      const sync = () => btn.setAttribute('aria-pressed', String(root.dataset.theme === 'light'));
      sync();
      btn.addEventListener('click', () => {
        root.dataset.theme = root.dataset.theme === 'light' ? 'dark' : 'light';
        try { localStorage.setItem('theme', root.dataset.theme); } catch { /* ignore */ }
        sync();
      });
    });
  }

  function initNav() {
    const header = $('.site-header');
    if (header) {
      const onScroll = () => header.classList.toggle('scrolled', window.scrollY > 8);
      onScroll();
      window.addEventListener('scroll', onScroll, { passive: true });
    }
    const toggle = $('[data-menu-toggle]');
    const links = $('#nav-links');
    if (toggle && links) {
      const close = () => { links.classList.remove('open'); toggle.setAttribute('aria-expanded', 'false'); };
      toggle.addEventListener('click', () => {
        const open = links.classList.toggle('open');
        toggle.setAttribute('aria-expanded', String(open));
      });
      links.addEventListener('click', (e) => { if (e.target.closest('a')) close(); });
      document.addEventListener('keydown', (e) => { if (e.key === 'Escape') close(); });
    }
  }

  function initReveal() {
    const els = $$('.reveal');
    if (!('IntersectionObserver' in window) || reduceMotion) {
      els.forEach((el) => el.classList.add('in'));
      return;
    }
    const io = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('in');
          io.unobserve(entry.target);
        }
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });
    els.forEach((el) => io.observe(el));
  }

  // Floating "back to top" button, shown once the visitor has scrolled down.
  function initBackToTop() {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'to-top no-print';
    btn.setAttribute('aria-label', 'Back to top');
    btn.innerHTML = '<svg aria-hidden="true"><use href="/img/icons.svg?v=2#arrow-up"/></svg>';
    document.body.appendChild(btn);
    const toggle = () => btn.classList.toggle('show', window.scrollY > window.innerHeight * 0.9);
    toggle();
    window.addEventListener('scroll', toggle, { passive: true });
    btn.addEventListener('click', () => {
      window.scrollTo({ top: 0, behavior: reduceMotion ? 'auto' : 'smooth' });
      const target = $('.brand') || $('a, button');
      if (target) target.focus({ preventScroll: true }); // keep keyboard users in sync
    });
  }

  function initYear() {
    $$('[data-year]').forEach((el) => { el.textContent = new Date().getFullYear(); });
  }

  // Count up smoothly from the current value.
  function setCount(el, target) {
    const start = num(el);
    if (reduceMotion || start === target) { el.textContent = fmt(target); return; }
    const duration = 900;
    const t0 = performance.now();
    const step = (now) => {
      const p = Math.min(1, (now - t0) / duration);
      const eased = 1 - Math.pow(1 - p, 3);
      el.textContent = fmt(Math.round(start + (target - start) * eased));
      if (p < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }
  const show = (name, value) => $$(`[data-count="${name}"]`).forEach((el) => setCount(el, value));

  // ---------------------------------------------------------------------------
  // Counters
  // ---------------------------------------------------------------------------
  // Each counter is "hit" (POST) once per browser session; the API also
  // de-duplicates unique visitors per day, so refreshes don't inflate it.
  async function hit(name) {
    const key = `counted:${name}`;
    const data = session.get(key)
      ? await api(`/counters/${name}`)
      : await api(`/counters/${name}`, { method: 'POST' });
    session.set(key, '1');
    return data.count;
  }

  async function initCounters() {
    const page = document.body.dataset.page;
    try {
      show('visitors', await hit('visitors'));
      if (page === 'blog') show('blog', await hit('blog'));
      if ($('[data-count="downloads"]') || $('[data-count="blog"]')) {
        const stats = await api('/stats');
        Object.entries(stats).forEach(([k, v]) => show(k, v));
      }
    } catch (err) {
      $$('[data-count]').forEach((el) => { if (!/\d/.test(el.textContent)) el.textContent = '—'; });
      console.warn('Counter unavailable:', err.message);
    }
  }

  // Live API health + latency (home page "How this site runs" panel).
  async function initStatus() {
    const statusEl = $('[data-api-status]');
    if (!statusEl) return;
    const dot = $('[data-api-dot]');
    const latencyEl = $('[data-api-latency]');
    const t0 = performance.now();
    try {
      await api('/health', { timeout: 4000 });
      statusEl.textContent = 'Operational';
      if (latencyEl) latencyEl.textContent = `${Math.round(performance.now() - t0)} ms`;
    } catch {
      statusEl.textContent = 'Unreachable';
      if (latencyEl) latencyEl.textContent = '—';
      if (dot) dot.classList.add('down');
    }
  }

  // Resume: download / print buttons.
  function initResume() {
    $$('[data-download]').forEach((a) => {
      a.addEventListener('click', () => {
        // sendBeacon survives the navigation to the PDF.
        const sent = navigator.sendBeacon && navigator.sendBeacon(`${API}/counters/downloads`);
        if (!sent) api('/counters/downloads', { method: 'POST' }).catch(() => {});
        $$('[data-count="downloads"]').forEach((el) => { el.textContent = fmt(num(el) + 1); });
      });
    });
    $$('[data-print]').forEach((btn) => btn.addEventListener('click', () => window.print()));
  }

  // ---------------------------------------------------------------------------
  // Blog reactions
  // ---------------------------------------------------------------------------
  async function initReactions() {
    const buttons = $$('.reaction[data-post][data-type]');
    if (!buttons.length) return;

    let state = { counts: {}, mine: [] };
    try { state = await api('/reactions'); } catch (err) { console.warn('Reactions unavailable:', err.message); }
    const mine = new Set(state.mine);

    buttons.forEach((btn) => {
      const key = `${btn.dataset.post}_${btn.dataset.type}`;
      const countEl = $('.count', btn);
      countEl.textContent = fmt(state.counts[key] || 0);
      btn.setAttribute('aria-pressed', String(mine.has(key)));

      btn.addEventListener('click', async () => {
        if (btn.dataset.busy) return;
        btn.dataset.busy = '1';
        const active = btn.getAttribute('aria-pressed') === 'true';
        const prev = num(countEl);

        // optimistic update
        btn.setAttribute('aria-pressed', String(!active));
        countEl.textContent = fmt(Math.max(0, prev + (active ? -1 : 1)));
        if (!active && !reduceMotion) {
          btn.classList.add('pop');
          setTimeout(() => btn.classList.remove('pop'), 300);
        }
        try {
          const res = await api(`/reactions/${btn.dataset.post}/${btn.dataset.type}`, { method: active ? 'DELETE' : 'POST' });
          countEl.textContent = fmt(res.count);
          btn.setAttribute('aria-pressed', String(res.active));
        } catch {
          btn.setAttribute('aria-pressed', String(active)); // roll back
          countEl.textContent = fmt(prev);
        } finally {
          delete btn.dataset.busy;
        }
      });
    });
  }

  document.addEventListener('DOMContentLoaded', () => {
    initTheme();
    initNav();
    initReveal();
    initYear();
    initBackToTop();
    initResume();
    initCounters();
    initStatus();
    initReactions();
  });
})();
