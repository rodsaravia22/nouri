const ver = document.querySelector('#ver');
ver.onclick = () => {
  const mostrar = document.querySelector('[name=clave]').type === 'password';
  document.querySelectorAll('[name=clave],[name=repetir]').forEach(i => {
    i.type = mostrar ? 'text' : 'password';
  });
  ver.textContent = mostrar ? 'Ocultar contraseña' : 'Mostrar contraseña';
};
