(() => {
  const reloj = document.querySelector('[data-inicio]');
  const tablero = document.querySelector('[data-directo]');
  function contar() {
    const t = Math.ceil((Date.parse(reloj.dataset.inicio) - Date.now()) / 1000);
    const hora = [Math.floor(t / 3600) % 24, Math.floor(t / 60) % 60, t % 60]
      .map(n => String(n).padStart(2, '0')).join(':');
    reloj.textContent = t > 0 ? 'Faltan ' + (t >= 86400 ? Math.floor(t / 86400) + ' d ' : '') + hora : '';
  }
  if (reloj && reloj.dataset.inicio) {
    contar();
    setInterval(contar, 1000);
  }
  if (!tablero) return;
  const aviso = document.getElementById('conexion');
  let ocupado = false;
  async function actualizar() {
    if (document.hidden || ocupado) return;
    ocupado = true;
    try {
      const resp = await fetch('?estado=1', {cache:'no-store', signal:AbortSignal.timeout(9000)});
      if (!resp.ok || resp.redirected) throw Error();
      const datos = await resp.json();
      reloj.dataset.inicio = datos.inicio || '';
      contar();
      const tantos = (datos.goles ?? '–') + ' : ' + (datos.rival ?? '–');
      for (const [id, valor] of [['tantos', tantos], ['fase', datos.estado]]) {
        const nodo = document.getElementById(id);
        if (nodo.textContent !== valor) nodo.textContent = valor;
      }
      aviso.textContent = datos.oficial ? '' : 'Actualización automática cada 12 s';
      if (datos.oficial) {
        clearInterval(intervalo);
        document.removeEventListener('visibilitychange', actualizar);
        document.querySelector('.control-vivo')?.closest('section')?.setAttribute('hidden', '');
      }
    } catch {
      aviso.textContent = 'Sin actualizar. Reintentando… Si persiste, vuelve a iniciar sesión.';
    } finally { ocupado = false; }
  }
  const intervalo = setInterval(actualizar, 12000);
  document.addEventListener('visibilitychange', actualizar);
  actualizar();
})();
