// Runs in <head> before first paint to avoid a light/dark flash.
(function () {
  var root = document.documentElement;
  var saved = null;
  try { saved = localStorage.getItem('theme'); } catch (e) {}
  var light = saved ? saved === 'light' : window.matchMedia('(prefers-color-scheme: light)').matches;
  root.setAttribute('data-theme', light ? 'light' : 'dark');
  root.classList.add('js');
  // /resume?onepage → condensed one-page layout (used to build the downloadable PDF)
  if (/[?&]onepage\b/.test(location.search)) root.classList.add('onepage');
})();
