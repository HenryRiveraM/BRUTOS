(() => {
  const jornadas = JSON.parse(document.getElementById('duelos').textContent);
  const fecha = document.getElementById('fecha-duelo');
  const selectores = [...document.querySelectorAll('#comparar .versus select')];
  const balance = document.getElementById('balance');
  const equipos = () => jornadas[fecha.value].equipos;

  function texto(tipo, contenido) {
    const nodo = document.createElement(tipo);
    nodo.textContent = contenido;
    return nodo;
  }
  function comparar() {
    const par = selectores.map(s => equipos()[s.value]);
    balance.replaceChildren();
    for (const equipo of par) {
      const columna = document.createElement('div');
      columna.append(texto('h3', equipo.total + ' pts'),
        texto('small', equipo.formacion + ' · ' + equipo.coste + ' M'));
      for (const [titular, jugador, pts] of equipo.detalle) {
        const fila = texto('div', jugador || titular);
        fila.append(texto('b', pts + ' pts'));
        if (jugador !== titular) fila.append(texto('small', jugador ? 'Por ' + titular : 'Ausente'));
        columna.append(fila);
      }
      columna.append(texto('small', 'Reservas · ' + equipo.reservas.join(', ')));
      balance.append(columna);
    }
    const margen = par[0].total - par[1].total;
    document.getElementById('diferencia').textContent = margen
      ? par[margen > 0 ? 0 : 1].nombre + ' gana por ' + Math.abs(margen) + (Math.abs(margen) === 1 ? ' punto' : ' puntos')
      : 'Empate a ' + par[0].total + ' puntos';
  }
  function cargar() {
    selectores.forEach((s, i) => {
      s.replaceChildren(...equipos().map((e, j) => new Option(e.nombre, j)));
      s.value = String(i);
      s.onchange = () => {
        const otro = selectores[1 - i];
        if (otro.value === s.value) otro.value = String(s.dataset.anterior);
        comparar();
        recordar();
      };
    });
    recordar();
    comparar();
  }
  function recordar() {
    selectores.forEach(s => { s.dataset.anterior = s.value; });
  }
  fecha.onchange = cargar;
  cargar();
})();
