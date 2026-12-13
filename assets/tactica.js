const tablero = document.querySelector('.cancha');
if (tablero) {
  const esquema = document.querySelector('[name="formacion"]');
  const puestos = [...tablero.querySelectorAll('.puesto')];
  function dibujar() {
    const filas = [1, ...esquema.value.split('-').map(Number)];
    let indice = 0;
    filas.forEach((cantidad, fila) => {
      for (let i = 0; i < cantidad; i++) {
        const puesto = puestos[indice++];
        puesto.style.gridColumn = (1 + i * 12 / cantidad) + ' / span ' + 12 / cantidad;
        puesto.style.gridRow = filas.length - fila;
      }
    });
  }
  esquema.addEventListener('change', dibujar);
  dibujar();
}
