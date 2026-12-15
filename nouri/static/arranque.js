try {
  if (!sessionStorage.getItem('inicio-nouri')) {
    sessionStorage.setItem('inicio-nouri','1');
    const raiz = document.documentElement;
    raiz.classList.add('arranque');
    document.addEventListener('DOMContentLoaded',()=>raiz.classList.add('listo'),{once:true});
  }
} catch { /* Sin almacenamiento, mostrar la página directamente. */ }
