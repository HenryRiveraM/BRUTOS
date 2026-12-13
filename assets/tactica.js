const tablero = document.querySelector('.cancha');
if (tablero) {
  const form = tablero.closest('form');
  const esquema = form.elements.formacion;
  const capitan = form.elements.capitan;
  const puestos = [...tablero.querySelectorAll('.puesto')];
  const controles = puestos.map(puesto => puesto.querySelector('select'));
  const planes = form.querySelector('#planes');
  const siete = puestos.length === 7;
  const botones = document.createElement('div');
  let anteriores = controles.map(control => control.value);

  if (siete) {
    form.classList.add('siete');
    esquema.parentElement.hidden = true;
    botones.className = 'esquemas';
    esquema.parentElement.after(botones);
    for (const opcion of esquema.options) {
      const boton = document.createElement('button');
      boton.type = 'button';
      boton.textContent = opcion.value;
      boton.onclick = () => {
        esquema.value = opcion.value;
        actualizar();
      };
      botones.append(boton);
    }
    puestos.forEach(puesto => {
      const camiseta = document.createElement('span');
      camiseta.className = 'camiseta';
      camiseta.setAttribute('aria-hidden', 'true');
      puesto.prepend(camiseta);
    });
  }

  function dibujar() {
    const filas = [1, ...esquema.value.split('-').map(Number)];
    let indice = 0;
    filas.forEach((cantidad, fila) => {
      for (let i = 0; i < cantidad; i++) {
        const puesto = puestos[indice++];
        puesto.style.gridColumn = (1 + i * 12 / cantidad) + ' / span ' + 12 / cantidad;
        puesto.style.gridRow = filas.length - fila;
        if (!siete) continue;
        const select = puesto.querySelector('select');
        const opcion = select.selectedOptions[0];
        const rol = fila === 0 ? 'Arquero' : fila === 1 ? 'Defensa' : fila === filas.length - 1 ? 'Ataque' : 'Medio';
        select.setAttribute('aria-label', rol + ' ' + (i + 1));
        puesto.querySelector('.leyenda-puesto').textContent = select.value ? opcion.text : rol;
        puesto.classList.toggle('lider', !!select.value && capitan.value === select.value);
        const camiseta = puesto.querySelector('.camiseta');
        const id = Number(opcion.dataset.polera);
        camiseta.classList.toggle('espalda', id >= 0);
        camiseta.textContent = id >= 0 ? '' : select.value ? opcion.text.slice(0,2).toUpperCase() : '+';
        camiseta.style.setProperty('--x', [146,408,669,924][id % 4]);
        camiseta.style.setProperty('--y', [358,672,982][Math.floor(id / 4)]);
      }
    });
    [...botones.children].forEach(b => b.setAttribute('aria-pressed', b.textContent === esquema.value));
    anteriores = controles.map(c => c.value);
    if (siete) {
      for (const opcion of capitan.options) opcion.hidden = !!opcion.value && !anteriores.includes(opcion.value);
    }
  }

  const clave = () => 'bruto.siete.' + form.dataset.planes + '.' + planes.selectedIndex;
  function actualizar() {
    if (!controles.some(c => c.value === capitan.value)) capitan.value = '';
    dibujar();
    if (!planes) return;
    const estado = form.querySelector('[role="status"]');
    try {
      localStorage.setItem(clave(), JSON.stringify({puestos: anteriores, esquema: esquema.value, capitan: capitan.value}));
      estado.textContent = 'Guardado en este navegador. Para puntuar, envía tu alineación en Jornadas.';
    } catch {
      estado.textContent = 'El navegador bloqueó el guardado local.';
    }
  }

  controles.forEach((control, indice) => {
    control.onchange = () => {
      const otro = anteriores.indexOf(control.value);
      if (control.value && otro >= 0 && otro !== indice) controles[otro].value = anteriores[indice];
      actualizar();
    };
  });
  esquema.onchange = capitan.onchange = actualizar;
  if (planes) {
    const ejemplos = [
      ['2-3-1', ['77','2','6','7','16','11','9']],
      ['3-2-1', ['77','4','6','2','8','23','17']],
      ['2-2-2', ['77','2','4','16','34','11','9']]
    ];
    planes.onchange = () => {
      let plan;
      try { plan = JSON.parse(localStorage.getItem(clave())); } catch { plan = null; }
      const [dibujo, iniciales] = ejemplos[planes.selectedIndex];
      esquema.value = plan?.esquema || dibujo;
      controles.forEach((c, i) => { c.value = plan ? plan.puestos[i] : iniciales[i]; });
      capitan.value = plan ? plan.capitan : '';
      actualizar();
    };
    planes.onchange();
  } else {
    dibujar();
  }
}
