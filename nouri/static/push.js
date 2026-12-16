(() => {
  const panel = document.querySelector('#push');
  if (!panel) return;
  const {key,csrf,perfil} = panel.dataset;
  const status = document.querySelector('#permiso');
  const btn = document.querySelector('#activar-push');
  const prueba = document.querySelector('#probar-push');
  const error = () => { status.textContent='No se pudo guardar. Comprueba la conexión y vuelve a intentarlo.'; };
  async function api(accion, datos = {}) {
    const res = await fetch('/push',{method:'POST',redirect:'error',
      body:new URLSearchParams({...datos,accion,csrf})});
    if (!res.ok && accion!=='prueba') throw Error();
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
  function credenciales(s){
    const {endpoint,keys}=s.toJSON();
    return {endpoint,clave:keys.p256dh,auth:keys.auth};
  }
  function coincide(s){
    const raw=s.options?.applicationServerKey;
    if (!raw) return true; // Algunos navegadores no exponen esta propiedad.
    return btoa(String.fromCharCode(...new Uint8Array(raw)))
      .replaceAll('+','-').replaceAll('/','_').replace(/=+$/,'')===key;
  }
  function pintar(){
    if(prueba) prueba.hidden=!activo;
    btn.textContent=activo?'Desactivar en este dispositivo':'Activar notificaciones';
    btn.hidden=Notification.permission==='denied' && !activo;
    status.textContent=activo?'Dispositivo registrado. Puedes comprobar el envío.':({
      denied:'Permiso denegado. Puedes cambiarlo en los ajustes del sistema.',
      default:'Permiso pendiente.',granted:'Permiso concedido. Envío desactivado.'
    })[Notification.permission];
  }
  async function iniciar(){
    status.textContent='Comprobando el registro del dispositivo…';
    reg=await Promise.race([navigator.serviceWorker.ready,new Promise((_,reject)=>setTimeout(reject,10000))]);
    sub=await reg.pushManager.getSubscription();
    if(sub) {
      activo=coincide(sub) && (await (await api('estado',credenciales(sub))).json()).activo;
      if(activo && Notification.permission!=='granted'){
        await api('baja',{endpoint:sub.endpoint}); activo=false;
      }
    }
    pintar();
    if(sub && !activo && Notification.permission==='granted'){
      status.textContent='El registro cambió. Activa de nuevo las notificaciones en este dispositivo.';
    }
    if(perfil==='0' && !activo && Notification.permission!=='denied'){
      try {panel.hidden=!!localStorage.getItem('nouri-posponer');} catch {}
    }
  }
  if(prueba) prueba.onclick=async()=>{
    prueba.disabled=btn.disabled=true;
    status.textContent='Enviando la prueba desde Nouri…';
    try {
      const actual=await reg.pushManager.getSubscription();
      if(!actual || !coincide(actual) || Notification.permission!=='granted'){
        activo=false; pintar(); return;
      }
      const {estado}=await (await api('prueba',credenciales(actual))).json();
      if(estado==='desactivado'){activo=false;pintar();}
      status.textContent=({
        aceptado:'El proveedor aceptó el envío. Comprueba si llegó a tu dispositivo.',
        desactivado:'Registro inactivo. Activa de nuevo las notificaciones.',
        espera:'Espera un minuto entre pruebas.',
        configuracion:'El servidor debe revisar la configuración de notificaciones.',
        proxy:'No se pudo conectar mediante el proxy del servidor.',
        conexion:'No se pudo confirmar el envío. Comprueba la conexión e inténtalo más tarde.',
        proveedor:'El proveedor no aceptó el envío. Revisa el registro con el administrador.'
      })[estado] || 'El servidor no pudo confirmar el envío.';
    } catch {status.textContent='No se pudo confirmar el envío. Comprueba tu conexión.';}
    finally {prueba.disabled=btn.disabled=false;}
  };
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
