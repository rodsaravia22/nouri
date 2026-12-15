(() => {
  const panel = document.querySelector('#push');
  if (!panel) return;
  const {key,csrf,perfil} = panel.dataset;
  const status = document.querySelector('#permiso');
  const btn = document.querySelector('#activar-push');
  const error = () => { status.textContent='No se pudo guardar. Comprueba la conexión y vuelve a intentarlo.'; };
  async function api(accion, datos = {}) {
    const res = await fetch('/push',{method:'POST',redirect:'error',
      body:new URLSearchParams({...datos,accion,csrf})});
    if (!res.ok) throw Error();
    return res;
  }
  const form = document.querySelector('#canales');
  form?.addEventListener('submit',async e=>{
    e.preventDefault();
    form.removeAttribute('aria-busy');
    try {
      await api('preferencias',Object.fromEntries(new FormData(form)));
      status.textContent='Preferencias guardadas.';
    } catch { error(); }
  });
  document.querySelector('#posponer')?.addEventListener('click',()=>{
    panel.hidden=true;
    try {localStorage.setItem('nouri-posponer','1');} catch {}
  });
  if (!key) {status.textContent='Web Push aún no está configurado. Los avisos internos siguen disponibles.';return;}
  if (!window.isSecureContext || !('serviceWorker' in navigator) || !('PushManager' in window) || !('Notification' in window)) {
    status.textContent='Este navegador no admite Web Push en este modo.';return;
  }
  let reg, sub, activo=false;
  function pintar(){
    btn.textContent=activo?'Desactivar en este dispositivo':'Activar notificaciones';
    btn.hidden=Notification.permission==='denied' && !activo;
    status.textContent=activo?'Activo en este dispositivo.':({
      denied:'Permiso denegado. Puedes cambiarlo en los ajustes del sistema.',
      default:'Permiso pendiente.',granted:'Permiso concedido. Envío desactivado.'
    })[Notification.permission];
  }
  async function iniciar(){
    reg=await Promise.race([navigator.serviceWorker.ready,new Promise((_,reject)=>setTimeout(reject,10000))]);
    sub=await reg.pushManager.getSubscription();
    if(sub) {
      activo=(await (await api('estado',{endpoint:sub.endpoint})).json()).activo;
      if(!activo){
        // La suscripción del navegador puede pertenecer a una sesión anterior.
        await sub.unsubscribe();
        sub=null;
      }
      if(activo && Notification.permission!=='granted'){
        await api('baja',{endpoint:sub.endpoint}); activo=false;
      }
    }
    pintar();
    if(perfil==='0' && !activo && Notification.permission!=='denied'){
      try {panel.hidden=!!localStorage.getItem('nouri-posponer');} catch {}
    }
  }
  btn.onclick=async()=>{
    btn.disabled=true;
    try {
      if(activo){
        await api('baja',{endpoint:sub.endpoint});
        activo=false;
        await sub.unsubscribe();
        try {localStorage.setItem('nouri-posponer','1');} catch {}
      } else {
        if(await Notification.requestPermission()!=='granted'){pintar();return;}
        if(sub) await sub.unsubscribe();
        const raw=atob(key.replace(/-/g,'+').replace(/_/g,'/')+'=');
        sub=await reg.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:Uint8Array.from(raw,c=>c.charCodeAt(0))});
        const {endpoint,keys}=sub.toJSON();
        await api('alta',{endpoint,clave:keys.p256dh,auth:keys.auth});
        activo=true;
      }
      pintar();
      if(perfil==='0')panel.hidden=true;
    }catch{error();}finally{btn.disabled=false;}
  };
  iniciar().catch(error);
})();
