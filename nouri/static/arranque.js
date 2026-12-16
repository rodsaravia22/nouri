(() => {
  const root = document.documentElement;
  const url = new URL(location.href);
  const launch = url.searchParams.has('abrir');
  if (launch) {
    url.searchParams.delete('abrir');
    history.replaceState(history.state, '', url);
  }
  const standalone = matchMedia('(display-mode: standalone)').matches || navigator.standalone;
  const cold = standalone && !document.referrer && performance.getEntriesByType('navigation')[0]?.type==='navigate';
  let first = launch || !document.referrer;
  try {
    first = launch || cold || !sessionStorage.getItem('inicio-nouri');
    sessionStorage.setItem('inicio-nouri', '1');
  } catch { /* La URL de inicio también funciona con almacenamiento restringido. */ }
  if (!first) return;
  root.classList.add('arranque');
  const clear = () => root.classList.remove('arranque');
  addEventListener('pagehide', clear, {once:true});
  addEventListener('DOMContentLoaded', () => setTimeout(clear, 1250), {once:true});
})();
