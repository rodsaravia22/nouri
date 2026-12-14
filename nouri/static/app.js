const aviso = document.querySelector('.aviso');
if (aviso) setTimeout(() => aviso.remove(), 3500);

const dialogo = document.querySelector('dialog');
if (dialogo) {
  const form = document.querySelector('#cambio');
  const { producto, cantidad, confirmar } = form.elements;
  const campo = document.querySelector('#campo');
  const pregunta = document.querySelector('#pregunta');
  let accion;

  function actualizar() {
    const opcion = producto.selectedOptions[0];
    const { saldo, unidad } = opcion.dataset;
    const agregar = accion === 'agregar';
    const eliminar = accion === 'eliminar';
    document.querySelector('#saldo').textContent = 'En despensa: ' + saldo + ' ' +
      (unidad === 'unidad' && saldo !== '1' ? 'unidades' : unidad);
    campo.hidden = eliminar;
    pregunta.hidden = !eliminar;
    cantidad.disabled = eliminar;
    cantidad.min = agregar ? 1 : 0;
    cantidad.max = agregar ? 999999999 - Number(saldo) : 999999999;
    cantidad.value = agregar ? '' : saldo;
    campo.querySelector('span').textContent =
      (agregar ? 'Cantidad a sumar' : 'Nueva cantidad total') + ' (' + unidad + ')';
  }

  producto.addEventListener('change', actualizar);
  document.querySelectorAll('[data-accion]').forEach(boton => {
    boton.addEventListener('click', () => {
      accion = boton.dataset.accion;
      const tarjeta = boton.closest('article');
      form.action = '/despensa/' + accion;
      producto.value = tarjeta ? tarjeta.dataset.id : producto.options[0].value;
      // Mantener la opción seleccionada en el envío sin permitir cambiar el alimento.
      for (const opcion of producto.options) opcion.disabled = !!tarjeta && !opcion.selected;
      document.querySelector('#titulo').textContent = {
        agregar: 'Agregar alimento', editar: 'Editar cantidad', eliminar: 'Eliminar alimento'
      }[accion];
      confirmar.textContent = {agregar:'Agregar a mi despensa', editar:'Guardar cambios',
                                eliminar:'Sí, eliminar'}[accion];
      confirmar.classList.toggle('peligro', accion === 'eliminar');
      actualizar();
      dialogo.showModal();
      if (accion === 'editar') cantidad.focus();
      if (accion === 'agregar') producto.focus();
    });
  });
  dialogo.querySelectorAll('.cerrar').forEach(boton => {
    boton.addEventListener('click', () => dialogo.close());
  });
}
