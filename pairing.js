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
