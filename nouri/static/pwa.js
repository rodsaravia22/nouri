if ('serviceWorker' in navigator && window.isSecureContext) {
  navigator.serviceWorker.register('/sw.js',{updateViaCache:'none'}).catch(() => {
    console.warn('Nouri necesita conexión para activar el modo sin red.');
  });
}
const instalar = document.querySelector('#instalar');
window.addEventListener('beforeinstallprompt', e => {
  if (!instalar) return;
  e.preventDefault();
  instalar.hidden = false;
  instalar.onclick = async () => {
    instalar.hidden = true;
    await e.prompt();
  };
});
window.addEventListener('pagehide', e => {
  if (e.persisted) document.documentElement.style.visibility='hidden';
});
window.addEventListener('pageshow', e => { if (e.persisted) location.reload(); });
const red = document.createElement('div');
red.setAttribute('role','status');
red.className = 'conexion';
document.body.append(red);
function conexionActual() {
  red.hidden = navigator.onLine;
  red.textContent = red.hidden ? '' : 'Sin conexión · Espera para guardar los cambios';
}
conexionActual();
window.addEventListener('offline', conexionActual);
window.addEventListener('online', conexionActual);
document.addEventListener('submit', e => {
  if (!navigator.onLine) {
    e.preventDefault();
    conexionActual();
  } else if (!e.defaultPrevented && e.target.method === 'post') {
    e.target.setAttribute('aria-busy','true');
    setTimeout(() => e.target.removeAttribute('aria-busy'),8000);
  }
});
