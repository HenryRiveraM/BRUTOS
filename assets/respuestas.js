(() => {
  const panel = document.getElementById('panel-equipo');
  const estado = document.getElementById('estado-panel');
  const boton = document.getElementById('actualizar-panel');
  let anterior;
  async function actualizar() {
    if (boton.disabled || document.hidden) return;
    boton.disabled = true;
    const controlador = new AbortController();
    const limite = setTimeout(() => controlador.abort(), 12000);
    try {
      const respuesta = await fetch('?respuestas=1', {cache:'no-store', signal:controlador.signal});
      if (!respuesta.ok || respuesta.redirected) throw Error();
      const html = await respuesta.text();
      if (html !== anterior) {
        const nuevo = new DOMParser().parseFromString(html, 'text/html').querySelector('[data-respuestas]');
        if (!nuevo) throw Error();
        const foco = panel.contains(document.activeElement) && document.activeElement.closest('details')?.id;
        for (const detalle of nuevo.querySelectorAll('details')) {
          detalle.open = Boolean(document.getElementById(detalle.id)?.open);
        }
        panel.replaceChildren(nuevo);
        if (foco) document.getElementById(foco)?.querySelector('summary').focus({preventScroll:true});
        anterior = html;
      }
      estado.textContent = 'Actualizado a las ' + new Date().toLocaleTimeString('es-BO') + ' · Cada 30 segundos';
    } catch {
      estado.textContent = 'No se pudo actualizar. Se mantienen las últimas respuestas.';
    } finally {
      clearTimeout(limite);
      boton.disabled = false;
    }
  }
  estado.textContent = 'Actualización automática cada 30 segundos';
  boton.onclick = actualizar;
  document.addEventListener('visibilitychange', actualizar);
  setInterval(actualizar, 30000);
})();
