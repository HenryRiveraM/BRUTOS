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

    botones.className = 'esquemas';
    esquema.parentElement.after(botones);
    for (const opcion of [...esquema.options].slice(0, 6)) {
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

  const creador = form.querySelector('.crear-esquema');
  const lineas = [...creador.querySelectorAll('[data-linea]')];
  const deshacer = creador.querySelector('.deshacer');
  const aplicar = creador.querySelector('.aplicar');
  const opciones = [...esquema.options].map(o => o.value);
  const borrador = [];
  creador.hidden = esquema.matches(':disabled');

  function mostrarBorrador() {
    const dibujo = borrador.join('-');
    const faltan = puestos.length - 1 - borrador.reduce((suma, n) => suma + n, 0);
    creador.querySelector('.borrador').textContent =
      (dibujo || 'Primera línea') + ' · ' + (faltan ? 'Por colocar: ' + faltan : 'Lista para aplicar');
    deshacer.disabled = !borrador.length;
    aplicar.disabled = !opciones.includes(dibujo);
    for (const boton of lineas) {
      const prefijo = [...borrador, boton.dataset.linea].join('-');
      boton.disabled = !opciones.some(o => o === prefijo || o.startsWith(prefijo + '-'));
    }
  }
  for (const boton of lineas) {
    boton.onclick = () => {
      borrador.push(Number(boton.dataset.linea));
      mostrarBorrador();
      if (!aplicar.disabled) aplicar.focus({preventScroll: true});
    };
  }
  deshacer.onclick = () => { borrador.pop(); mostrarBorrador(); };
  aplicar.onclick = () => {
    esquema.value = borrador.join('-');
    actualizar();
    esquema.focus({preventScroll: true});
  };

  const banca = form.querySelector('.banca');

  function vestir(camiseta, opcion) {
    const id = Number(opcion.dataset.polera);
    camiseta.classList.toggle('espalda', id >= 0);
    camiseta.textContent = id >= 0 ? '' : opcion.value ? opcion.text.slice(0, 2).toUpperCase() : '+';
    camiseta.dataset.polera = opcion.dataset.polera || '';
  }

  function elegirSuplente(opcion) {
    const cancelar = banca.querySelector('.banca-titulo button');
    cancelar.hidden = !opcion;
    cancelar.onclick = () => elegirSuplente(null);
    banca.querySelector('p').textContent = opcion
      ? 'Entra ' + opcion.text + '. Toca su puesto en la cancha.'
      : 'Toca un suplente y luego su puesto en la cancha.';
    for (const boton of banca.querySelectorAll('.suplentes button')) {
      boton.setAttribute('aria-pressed', boton.value === opcion?.value);
    }
    puestos.forEach((puesto, i) => {
      puesto.querySelector('.destino')?.remove();
      controles[i].tabIndex = opcion ? -1 : 0;
      if (!opcion) return;
      const destino = document.createElement('button');
      destino.type = 'button';
      destino.className = 'destino';
      const nombre = puesto.querySelector('.leyenda-puesto').textContent;
      destino.setAttribute('aria-label', 'Colocar a ' + opcion.text + ' en lugar de ' + nombre);
      destino.onclick = () => {
        controles[i].value = opcion.value;
        actualizar();
        controles[i].focus({preventScroll: true});
      };
      puesto.append(destino);
    });
  }

  function dibujarBanca() {
    const lista = banca.querySelector('.suplentes');
    lista.replaceChildren();
    for (const opcion of controles[0].options) {
      if (!opcion.value || anteriores.includes(opcion.value)) continue;
      const boton = document.createElement('button');
      boton.type = 'button';
      boton.value = opcion.value;
      const polera = document.createElement('span');
      polera.className = 'camiseta';
      polera.setAttribute('aria-hidden', 'true');
      vestir(polera, opcion);
      boton.append(polera, opcion.text);
      boton.onclick = () => elegirSuplente(boton.getAttribute('aria-pressed') === 'true' ? null : opcion);
      lista.append(boton);
    }
    banca.hidden = !lista.childElementCount;
    banca.querySelector('h3 span').textContent = lista.childElementCount;
    elegirSuplente(null);
    if (controles[0].matches(':disabled')) banca.querySelector('p').textContent = '';
  }

  // Las coordenadas representan la fracción del recorrido disponible en cada eje.
  let libre = false;
  let posiciones = null;
  const modo = form.querySelector('#modo-libre');

  function colocar(i, x, y) {
    const puesto = puestos[i];
    const limitar = n => Math.max(0, Math.min(1, n));
    posiciones[i] = [limitar(x), limitar(y)];
    puesto.style.left = posiciones[i][0] * (tablero.clientWidth - puesto.offsetWidth) + 'px';
    puesto.style.top = posiciones[i][1] * (tablero.clientHeight - puesto.offsetHeight) + 'px';
  }

  function situar() {
    if (!libre) return;
    posiciones.forEach(([x, y], i) => colocar(i, x, y));
  }

  function mostrarModo() {
    modo.textContent = libre ? 'Volver a formaciones' : 'Crear la mía';
    form.querySelector('#ayuda-libre').hidden = !libre;
    form.querySelector('#por-lineas').hidden = libre;
    tablero.classList.toggle('libre', libre);
    puestos.forEach((puesto, i) => {
      const mover = puesto.querySelector('.mover');
      mover.hidden = !libre;
      mover.setAttribute('aria-label', 'Mover ' + puesto.querySelector('.leyenda-puesto').textContent);
      if (!libre) {
        puesto.style.left = '';
        puesto.style.top = '';
      }
    });
    if (!libre) return;
    const filas = [1, ...esquema.value.split('-').map(Number)];
    tablero.style.setProperty('--alto-libre', filas.length * 118 + 'px');
    if (!posiciones) {
      posiciones = filas.flatMap((n, fila) => Array.from({length:n}, (_, i) =>
        [n === 1 ? .5 : .04 + .92 * i / (n - 1), .97 - .94 * fila / (filas.length - 1)]));
    }
    situar();
  }

  function activarArrastre() {
    modo.hidden = false;
    modo.onclick = () => { libre = !libre; actualizar(); };
    form.querySelector('#reiniciar-libre').onclick = () => { posiciones = null; actualizar(); };
    new ResizeObserver(situar).observe(tablero);
    let gesto = null;
    puestos.forEach((puesto, i) => {
      const mover = document.createElement('button');
      mover.type = 'button';
      mover.className = 'mover';
      puesto.append(mover);
      mover.onpointerdown = e => {
        if (gesto || e.button !== 0) return;
        mover.setPointerCapture(e.pointerId);
        gesto = {id:e.pointerId, x:e.clientX, y:e.clientY, origen:posiciones[i]};
        puesto.classList.add('moviendo');
      };
      mover.onpointermove = e => {
        if (gesto?.id !== e.pointerId) return;
        colocar(i, gesto.origen[0] + (e.clientX - gesto.x) / (tablero.clientWidth - puesto.offsetWidth),
          gesto.origen[1] + (e.clientY - gesto.y) / (tablero.clientHeight - puesto.offsetHeight));
      };
      mover.onlostpointercapture = e => {
        if (gesto?.id !== e.pointerId) return;
        gesto = null;
        puesto.classList.remove('moviendo');
        actualizar();
      };
      mover.onkeydown = e => {
        const paso = {ArrowUp:[0,-1], ArrowDown:[0,1], ArrowLeft:[-1,0], ArrowRight:[1,0]}[e.key];
        if (!paso) return;
        e.preventDefault();
        colocar(i, posiciones[i][0] + paso[0] * .025, posiciones[i][1] + paso[1] * .025);
        actualizar();
      };
    });
  }

  function dibujar() {
    borrador.length = 0;
    mostrarBorrador();
    creador.open = false;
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
        puesto.querySelector('.leyenda-puesto').textContent = select.value ? opcion.text.split(' · ')[0] : rol;
        puesto.classList.toggle('lider', !!select.value && capitan.value === select.value);
        vestir(puesto.querySelector('.camiseta'), opcion);
      }
    });
    [...botones.children].forEach(b => b.setAttribute('aria-pressed', b.textContent === esquema.value));
    anteriores = controles.map(c => c.value);
    if (siete) {
      if (modo) mostrarModo();
      if (banca) dibujarBanca();
      for (const opcion of capitan.options || []) opcion.hidden = !!opcion.value && !anteriores.includes(opcion.value);
    }
  }

  const clave = () => 'bruto.siete.' + form.dataset.planes + '.' + planes.selectedIndex;
  function actualizar() {
    if (!controles.some(c => c.value === capitan.value)) capitan.value = '';
    dibujar();
    if (!planes) return;
    const estado = form.querySelector('[role="status"]');
    try {
      localStorage.setItem(clave(), JSON.stringify({puestos: anteriores, esquema: esquema.value, capitan: capitan.value, libre, posiciones}));
      estado.textContent = 'Guardado en este navegador.';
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
    activarArrastre();
    const ejemplos = [
      ['2-3-1', ['77','2','6','7','16','11','9']],
      ['3-2-1', ['77','4','6','2','8','23','17']],
      ['2-2-2', ['77','2','4','16','34','11','9']]
    ];
    planes.onchange = () => {
      let plan;
      try { plan = JSON.parse(localStorage.getItem(clave())); } catch { plan = null; }
      const [dibujo, iniciales] = ejemplos[planes.selectedIndex];
      libre = plan?.libre === true;
      posiciones = Array.isArray(plan?.posiciones) && plan.posiciones.length === puestos.length &&
        plan.posiciones.every(par => Array.isArray(par) && par.length === 2 && par.every(Number.isFinite))
        ? plan.posiciones : null;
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
