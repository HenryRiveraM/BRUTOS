(() => {
  const foto = document.querySelector('.avatar-nav');
  if (foto) {
    const movil = matchMedia('(max-width:760px)');
    function cargar() {
      if (movil.matches && !foto.src) foto.src = foto.dataset.foto;
    }
    foto.onload = () => { foto.hidden = false; };
    movil.addEventListener('change', cargar);
    cargar();
  }

  const campana = document.querySelector('.campana');
  if (campana) {
    const prefijo = 'bruto.' + campana.dataset.cuenta + '.';
    function leer(tipo) {
      try { return new Set(JSON.parse(localStorage.getItem(prefijo + tipo) || '[]')); }
      catch { return new Set(); }
    }
    function guardar(tipo, valores) {
      try { localStorage.setItem(prefijo + tipo, JSON.stringify([...valores])); } catch {}
    }
    const centro = document.getElementById('avisos-leidos');
    if (centro) {
      guardar('avisos', JSON.parse(centro.textContent));
    } else {
      const contador = campana.querySelector('b');
      async function actualizar() {
        if (document.hidden) return;
        try {
          const respuesta = await fetch(campana.href + '?resumen=1', {cache:'no-store'});
          if (!respuesta.ok || respuesta.redirected) return;
          const {avisos} = await respuesta.json();
          const leidos = leer('avisos');
          const n = avisos.filter(id => !leidos.has(id)).length;
          contador.hidden = !n;
          contador.textContent = n > 9 ? '9+' : n;
          campana.setAttribute('aria-label', n ? 'Notificaciones pendientes, ' + n : 'Notificaciones');
        } catch {}
      }
      window.addEventListener('pageshow', actualizar);
      document.addEventListener('visibilitychange', actualizar);
      window.addEventListener('storage', e => { if (e.key === prefijo + 'avisos') actualizar(); });
    }

    const ganadas = document.querySelectorAll('[data-propios] .insignia.ganada');
    if (ganadas.length) {
      const vistas = leer('logros');
      const observador = new IntersectionObserver(entradas => {
        for (const entrada of entradas) {
          if (!entrada.isIntersecting) continue;
          const tarjeta = entrada.target;
          observador.unobserve(tarjeta);
          const nombre = tarjeta.querySelector('b').textContent;
          if (vistas.has(nombre)) continue;
          tarjeta.classList.add('celebrar');
          vistas.add(nombre);
          guardar('logros', vistas);
        }
      }, {rootMargin:'0px 0px -80px 0px'});
      ganadas.forEach(t => observador.observe(t));
    }
  }

  window.addEventListener('submit', e => {
    if (!e.defaultPrevented && e.isTrusted && e.target.method === 'post' &&
        !e.target.closest('header') && navigator.vibrate) navigator.vibrate(14);
  });

  const aviso = document.getElementById('deslizar');
  if (!aviso || !matchMedia('(pointer:coarse)').matches) return;
  let inicio, cambios = false, listo = false;
  function cancelar() {
    inicio = null;
    listo = false;
    aviso.hidden = true;
  }
  document.addEventListener('input', () => { cambios = true; cancelar(); });
  document.addEventListener('change', () => { cambios = true; cancelar(); });
  document.addEventListener('touchstart', e => {
    cancelar();
    if (cambios || scrollY > 0 || e.touches.length !== 1 || window.visualViewport?.scale > 1 ||
        document.querySelector('dialog[open]') || e.target.closest('form,input,button,textarea,select,[contenteditable],canvas,[draggable=true]')) return;
    inicio = e.touches[0];
  }, {passive:true});
  document.addEventListener('touchmove', e => {
    if (!inicio) return;
    const dy = e.touches[0].clientY - inicio.clientY;
    if (e.touches.length !== 1 || scrollY > 0 || dy < 0 ||
        Math.abs(e.touches[0].clientX - inicio.clientX) > dy) return cancelar();
    if (e.cancelable) e.preventDefault();
    listo = dy >= 84;
    aviso.hidden = dy < 14;
    aviso.textContent = listo ? 'Suelta para actualizar' : 'Desliza para actualizar';
  }, {passive:false});
  document.addEventListener('touchcancel', cancelar);
  document.addEventListener('touchend', () => {
    if (!listo || cambios) return cancelar();
    inicio = null;
    listo = false;
    aviso.textContent = 'Actualizando…';
    location.reload();
  });
})();
