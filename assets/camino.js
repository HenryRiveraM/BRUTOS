const corte = document.getElementById('corte');
const restan = document.getElementById('restan');
const salida = document.getElementById('proyeccion');

function calcularCamino() {
  const filas = document.querySelectorAll('[data-marcador]:checked');
  let pg = 0, pe = 0, dg = 0;
  for (const fila of filas) {
    const diferencia = Number(fila.dataset.gf) - Number(fila.dataset.gc);
    dg += diferencia;
    if (diferencia > 0) pg++;
    if (diferencia === 0) pe++;
  }
  const pj = filas.length;
  const pts = pg * 3 + pe;
  const totales = {pj, pg, pe, pp: pj - pg - pe, pts, dg: dg > 0 ? '+' + dg : dg};
  for (const [id, valor] of Object.entries(totales)) document.getElementById(id).textContent = valor;

  const limite = corte.valueAsNumber;
  const juegos = restan.valueAsNumber;
  const conFechas = Number.isFinite(juegos);
  const maximo = pts + 3 * juegos;
  const mensajes = [];
  if (![corte, restan].every(input => input.validity.valid &&
      (!input.value || Number.isSafeInteger(input.valueAsNumber)))) {
    mensajes.push('Usa números enteros de cero en adelante.');
  } else {
    if (conFechas) mensajes.push('Máximo posible con esos partidos: ' + maximo + ' pts.');
    if (!Number.isFinite(limite)) {
      mensajes.push('Ingresa un corte estimado para calcular la meta.');
    } else if (pts > limite) {
      mensajes.push('Ya superamos ese corte hipotético por ' + (pts - limite) + ' pts.');
    } else {
      const falta = limite + 1 - pts;
      mensajes.push('Para igualar el corte: ' + (falta - 1) + ' pts más. En empate se aplican los desempates.');
      mensajes.push('Para superarlo: sumar al menos ' + falta + ' pts y llegar a ' + (limite + 1) + ' o más.');
      if (conFechas && maximo <= limite) {
        mensajes.push(maximo === limite ? 'Solo podemos igualarlo.' : 'No alcanzamos ese corte ni ganando todo.');
      } else {
        const victorias = Math.floor(falta / 3);
        const empates = falta % 3;
        if (!conFechas || victorias + empates <= juegos) {
          mensajes.push('Una combinación exacta: ' + victorias + ' ganados y ' + empates + ' empatados.');
        }
        if (empates) mensajes.push('Con ' + (victorias + 1) + (victorias ? ' victorias' : ' victoria') + ' superamos el corte.');
      }
    }
  }
  salida.replaceChildren(...mensajes.map(texto => {
    const p = document.createElement('p');
    p.textContent = texto;
    return p;
  }));
}
document.addEventListener('input', calcularCamino);
window.addEventListener('pageshow', calcularCamino);
calcularCamino();
