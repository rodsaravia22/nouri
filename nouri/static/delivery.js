const contador = document.querySelector('[data-restante]');
if (contador) {
  const fin = Date.now() + Number(contador.dataset.restante)*1000;
  const escala = Number(contador.dataset.duracion);
  const etapa = Number(contador.dataset.etapa);
  let enviado = false;

  function tick() {
    const segundos = Math.max(0,Math.ceil((fin-Date.now())/1000));
    contador.textContent = [Math.floor(segundos/60),segundos%60]
      .map(n => String(n).padStart(2,'0')).join(':');
    const proximo = (escala === 60 ? [10,35,60] : [300,1200,2100])[etapa];
    if (escala-segundos >= proximo && navigator.onLine && !enviado) {
      enviado = true;
      location.reload();
    }
  }
  tick();
  setInterval(tick, 1000);
  window.addEventListener('online',tick);
  document.addEventListener('visibilitychange', () => {
    if (!document.hidden) tick();
  });
}
