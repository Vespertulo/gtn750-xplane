// Migrate the key from previously paired tabs so Safari can reuse it on this origin.
const panelPairing = (() => {
  const supplied = new URLSearchParams(location.hash.slice(1)).get('key');
  const key = supplied || sessionStorage.getItem('panelKey') || localStorage.getItem('panelKey');
  if (key) {
    localStorage.setItem('panelKey',key);
    sessionStorage.removeItem('panelKey');
  }
  // On an open bridge (the default) every device on the local network may control the sim.
  return {key:()=>localStorage.getItem('panelKey')||(panelOpen?'lan':null)};
})();
// Full-screen toggle for tablets. Hidden where the browser has no full-screen API (iPhone Safari)
// or the panel already runs full screen from the Home Screen icon.
function fullscreenKey(button) {
  const doc = document, root = doc.documentElement;
  const enter = root.requestFullscreen || root.webkitRequestFullscreen;
  const leave = doc.exitFullscreen || doc.webkitExitFullscreen;
  const active = () => doc.fullscreenElement || doc.webkitFullscreenElement;
  const installed = navigator.standalone || matchMedia('(display-mode: fullscreen), (display-mode: standalone)').matches;
  if (!button || !enter || installed) { if (button) button.hidden = true; return; }
  const icon = on => '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round">' +
    (on ? '<path d="M9 3v6H3M15 3v6h6M9 21v-6H3M15 21v-6h6"/>' : '<path d="M3 9V3h6M21 9V3h-6M3 15v6h6M21 15v6h-6"/>') + '</svg>';
  const sync = () => {
    const on = !!active();
    button.innerHTML = icon(on);
    button.setAttribute('aria-label', on ? 'Exit full screen' : 'Full screen');
    button.title = button.getAttribute('aria-label');
  };
  button.onclick = () => {
    const result = active() ? leave.call(doc) : enter.call(root);
    if (result && result.catch) result.catch(() => {});
  };
  doc.addEventListener('fullscreenchange', sync);
  doc.addEventListener('webkitfullscreenchange', sync);
  sync();
}
addEventListener('DOMContentLoaded', () => fullscreenKey(document.getElementById('fullscreen')));
