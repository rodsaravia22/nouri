const aviso = document.querySelector('.aviso');
if (aviso) setTimeout(() => aviso.remove(), 3500);
const dialogo = document.querySelector('dialog');
if (document.querySelector('#inventario')) iniciarDespensa();
document.querySelector('#cancelar')?.addEventListener('click',()=>document.querySelector('#confirmacion').showModal());
const nota = document.querySelector('[data-aviso]');
try {
if (nota && sessionStorage.getItem('aviso') !== nota.dataset.aviso) {
  sessionStorage.setItem('aviso',nota.dataset.aviso);
  nota.hidden = false;
  setTimeout(()=>nota.remove(),4000);
}
} catch { /* El centro sigue accesible sin almacenamiento. */ }

function iniciarDespensa() {
  const inventario = document.querySelector('#inventario');
  const explorar = document.querySelector('#explorar');
  const resultados = document.querySelector('#resultados');
  const mas = document.querySelector('#mas');
  const volver = document.querySelector('#volver');
  const form = document.querySelector('#cambio');
  const campos = form.elements;
  const { formato, cantidad, unidad, contenido, resto, unidad_resto } = campos;
  const guardar = form.querySelector('[type=submit]');
  const error = document.querySelector('#error');
  const titulo = document.querySelector('#titulo');
  const medidas = form.querySelectorAll('.medida');
  let pagina, solicitud, espera, producto, accion;

  for (const filtro of [inventario, explorar]) {
    const {categoria, subcategoria} = filtro.elements;
    function limitar() {
      for (const op of subcategoria.options) {
        op.hidden = Boolean(categoria.value && op.value && op.dataset.cat !== categoria.value);
      }
    }
    limitar();
    filtro.addEventListener('change', evento => {
      if (evento.target === categoria) {
        subcategoria.value = '';
        limitar();
      }
      if (evento.target.tagName === 'SELECT') {
        if (filtro === explorar) buscar();
        else filtro.requestSubmit();
      }
    });
  }
  inventario.elements.q.addEventListener('search', () => inventario.requestSubmit());

  function resumen(p, nodo) {
    const imagen = document.createElement(p.imagen ? 'img' : 'i');
    if (p.imagen) {
      imagen.loading = 'lazy';
      imagen.alt = '';
      imagen.src = '/static/' + p.imagen;
    } else {
      const indice = [...explorar.elements.categoria.options].findIndex(o => o.value === p.categoria);
      const svg = document.querySelector('.buscar svg').cloneNode(true);
      svg.querySelector('use').setAttribute('href', '#i-cat' + (indice - 1));
      imagen.append(svg);
    }
    const texto = document.createElement('div');
    const nombre = document.createElement('strong');
    nombre.textContent = p.nombre + (p.marca ? ' · ' + p.marca : '');
    const detalle = document.createElement('small');
    detalle.textContent = (p.alcohol ? '+18 · ' : '') + (p.lote ?
      (p.envase + ' · Total: ' + p.medida) : p.formato + ' · ' + natural(p.contenido, p.unidad_base));
    texto.append(nombre, detalle);
    nodo.replaceChildren(imagen, texto);
  }

  async function buscar(numero = 1) {
    clearTimeout(espera);
    solicitud?.abort();
    solicitud = new AbortController();
    mas.hidden = true;
    if (numero === 1) resultados.textContent = 'Buscando…';
    const query = new URLSearchParams(new FormData(explorar));
    query.set('pagina', numero);
    try {
      const respuesta = await fetch('/despensa/catalogo?' + query, {signal:solicitud.signal});
      if (respuesta.redirected || respuesta.status === 401) return location.assign('/login');
      const datos = await respuesta.json();
      if (numero === 1) resultados.replaceChildren();
      if (!datos.productos.length) resultados.textContent = 'Sin resultados. Prueba otro filtro.';
      for (const p of datos.productos) {
        const boton = document.createElement('button');
        boton.type = 'button';
        resumen(p, boton);
        boton.onclick = () => seleccionar(p);
        resultados.append(boton);
      }
      pagina = numero;
      mas.hidden = !datos.mas;
    } catch (e) {
      if (e.name !== 'AbortError') resultados.textContent = 'No se pudo consultar el catálogo.';
    }
  }
  explorar.onsubmit = e => { e.preventDefault(); buscar(); };
  explorar.elements.q.oninput = () => {
    clearTimeout(espera);
    solicitud?.abort();
    resultados.replaceChildren();
    mas.hidden = true;
    espera = setTimeout(buscar, 180);
  };
  mas.onclick = () => buscar(pagina + 1);

  function listado() {
    titulo.textContent = 'Agregar alimento';
    explorar.hidden = false;
    form.hidden = true;
    explorar.elements.q.focus();
    dialogo.scrollTop = 0;
    buscar();
  }
  volver.onclick = listado;

  function seleccionar(p) {
    producto = p;
    explorar.hidden = true;
    form.hidden = false;
    error.textContent = '';
    const borrar = accion === 'eliminar';
    volver.hidden = accion !== 'agregar';
    titulo.textContent = {agregar:'Agregar alimento',editar:'Editar cantidad',eliminar:'Eliminar alimento'}[accion];
    form.action = '/despensa/' + accion;
    campos.producto.value = p.id;
    campos.caducidad.value = p.caducidad || '';
    campos.lote.value = p.lote || '';
    resumen(p, document.querySelector('#seleccion'));
    const bloque = form.querySelector('fieldset');
    bloque.hidden = bloque.disabled = borrar;
    document.querySelector('#pregunta').hidden = !borrar;
    guardar.textContent = {agregar:'Agregar a mi despensa',editar:'Guardar cambios',eliminar:'Sí, eliminar'}[accion];
    guardar.classList.toggle('peligro', borrar);
    formato.replaceChildren(...p.opciones.map(f => new Option(f, f)));
    formato.value = p.envase || p.formato;
    const unidades = {g:['g','kg'], ml:['ml','L'], unidad:['unidad']}[p.unidad_base];
    for (const control of [unidad, unidad_resto]) {
      control.replaceChildren(...unidades.map(u => new Option(u,u)));
    }
    const neto = p.neto || p.contenido;
    if (neto >= 1000 && unidades.length === 2) unidad.value = unidades[1];
    contenido.value = decimal(neto / factor(unidad.value));
    cantidad.value = p.suelto ? decimal(p.total / factor(formato.value)) : p.cantidad ?? 1;
    resto.value = p.resto || '';
    actualizar();
    dialogo.scrollTop = 0;
    if (!borrar) formato.focus();
  }

  function factor(u) {
    return ['L','kg','Litro','Kilogramo'].includes(u) ? 1000 : 1;
  }
  function decimal(n) { return String(n).replace('.', ','); }
  function natural(n, base) {
    if (base === 'unidad') return n + (n === 1 ? ' unidad' : ' unidades');
    if (n < 1000) return n + ' ' + base;
    return decimal(n/1000) + (base === 'g' ? ' kg' : ' L');
  }
  // Leer los decimales como dígitos enteros antes de calcular el saldo.
  function leer(control, escala) {
    const texto = control.value.trim().replace(',', '.');
    if (!/^[0-9]{1,9}(\.[0-9]{1,3})?$/.test(texto)) return NaN;
    const [entero, fraccion=''] = texto.split('.');
    const miles = Number(entero)*1000 + Number(fraccion.padEnd(3,'0'));
    return escala === 1000 ? miles : miles / 1000;
  }
  function actualizar() {
    const f = formato.value;
    const docena = f === 'Docena';
    const suelto = ['Gramo','Kilogramo','Litro','Mililitro','Unidad'].includes(f);
    medidas[0].hidden = suelto || docena;
    medidas[1].hidden = suelto;
    contenido.disabled = medidas[0].hidden;
    resto.disabled = suelto;
    document.querySelector('#numero').textContent = suelto ?
      (f === 'Unidad' ? 'Unidades' : 'Cantidad en ' + f.toLowerCase() + 's') :
      (docena ? 'Docenas completas' : 'Envases completos');
    const n = leer(cantidad, factor(f));
    const neto = suelto ? 1 : docena ? 12 : leer(contenido, factor(unidad.value));
    const parcial = suelto || !resto.value ? 0 : leer(resto, factor(unidad_resto.value));
    const total = n * neto + parcial;
    let fallo = '';
    if (![n,neto,parcial].every(Number.isInteger) || !neto)
      fallo = 'Usa cantidades válidas, sin fracciones de gramo, ml ni unidad.';
    else if (parcial >= neto) fallo = 'El resto debe ser menor que un envase.';
    else if (total > 999999999 || neto > 999999999) fallo = 'Máximo de nueve cifras en la unidad base.';
    else if (!total && accion === 'agregar') fallo = 'Indica cuánto tienes en casa.';
    error.textContent = accion === 'eliminar' ? '' : fallo;
    guardar.disabled = accion !== 'eliminar' && !!fallo;
    form.querySelector('output').textContent = fallo ? 'Revisa las cantidades' :
      'Total: ' + natural(total, producto.unidad_base);
  }
  form.oninput = actualizar;
  form.querySelectorAll('.paso button').forEach((boton, i) => {
    boton.onclick = () => {
      const escala = factor(formato.value);
      const actual = leer(cantidad, escala) || 0;
      cantidad.value = decimal(Math.max(0, actual + (i ? escala : -escala))/escala);
      actualizar();
    };
  });
  form.onsubmit = async e => {
    e.preventDefault();
    if (!navigator.onLine) {
      error.textContent = 'Sin conexión. Vuelve a conectarte para guardar.';
      return;
    }
    if (form.hasAttribute('aria-busy')) return;
    form.setAttribute('aria-busy','true');
    guardar.disabled = true;
    const etiqueta = guardar.textContent;
    guardar.textContent = 'Guardando…';
    try {
      const r = await fetch(form.action, {method:'POST', body:new FormData(form),
                                         headers:{Accept:'application/json'}});
      if (r.redirected || r.status === 401) return location.assign('/login');
      if (!r.headers.get('content-type')?.includes('application/json')) {
        error.textContent = 'Recarga la despensa para renovar tu sesión.';
      } else if (r.ok) return location.assign('/despensa');
      else error.textContent = (await r.json()).error;
    } catch {
      error.textContent = 'No se pudo confirmar. Recarga la despensa y comprueba el saldo.';
    }
    form.removeAttribute('aria-busy');
    guardar.textContent = etiqueta;
    guardar.disabled = false;
  };
  document.querySelectorAll('[data-accion]').forEach(boton => {
    boton.onclick = () => {
      accion = boton.dataset.accion;
      dialogo.showModal();
      if (accion === 'agregar') {
        explorar.reset();
        for (const op of explorar.elements.subcategoria.options) op.hidden = false;
        listado();
      } else seleccionar(JSON.parse(boton.closest('article').dataset.item));
    };
  });
  dialogo.querySelectorAll('.cerrar').forEach(b => b.onclick = () => dialogo.close());
}
