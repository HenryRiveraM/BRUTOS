(() => {
  const raiz = document.documentElement;
  try { raiz.classList.toggle('noche', localStorage.getItem('bruto.tema') === 'oscuro'); } catch {}
  let demora, limite;
  function ocultarCarga() {
    clearTimeout(demora);
    clearTimeout(limite);
    const aviso = document.getElementById('carga-club');
    if (aviso) aviso.hidden = true;
  }
  function indicarCarga() {
    ocultarCarga();
    demora = setTimeout(() => {
      const aviso = document.getElementById('carga-club');
      if (aviso) aviso.hidden = false;
    }, 250);
    // Una descarga o una navegación cancelada puede dejar abierta esta página.
    limite = setTimeout(ocultarCarga, 15000);
  }
  if (document.readyState !== 'complete') indicarCarga();
  window.addEventListener('pageshow', ocultarCarga);
  window.addEventListener('pagehide', ocultarCarga);
  window.addEventListener('click', e => {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    const enlace = e.target.closest?.('a[href]');
    if (!enlace || enlace.hasAttribute('download') || (enlace.target && enlace.target !== '_self')) return;
    if (enlace.origin !== location.origin || !enlace.pathname.endsWith('/')) return;
    if (enlace.pathname === location.pathname && enlace.search === location.search) return;
    indicarCarga();
  });
  window.addEventListener('submit', e => {
    if (!e.defaultPrevented && !e.target.target && e.target.method !== 'dialog') indicarCarga();
  });

  let instalador;
  window.addEventListener('beforeinstallprompt', e => {
    const boton = document.getElementById('instalar');
    if (!boton) return;
    e.preventDefault();
    instalador = e;
    boton.hidden = false;
    boton.onclick = async () => {
      await instalador.prompt();
      boton.hidden = true;
    };
  });
  if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => {});
  document.addEventListener('DOMContentLoaded', async () => {
    document.querySelectorAll('[data-seleccionar]').forEach(input => input.onclick = () => input.select());
    document.querySelectorAll('[data-nota]').forEach(barra => barra.style.height = Number(barra.dataset.nota) + 'rem');
    const temas = document.querySelectorAll('.tema');
    function apariencia() {
      const oscuro = raiz.classList.contains('noche');
      const barra = document.querySelector('meta[name="theme-color"]');
      if (barra) barra.content = oscuro ? "#0c0c0f" : "#191919";
      temas.forEach(b => b.textContent = oscuro ? 'Modo claro' : 'Modo oscuro');
    }
    temas.forEach(b => b.onclick = () => {
      const oscuro = raiz.classList.toggle('noche');
      try { localStorage.setItem('bruto.tema', oscuro ? 'oscuro' : 'claro'); } catch {}
      apariencia();
    });
    apariencia();
    const aviso = document.querySelector('#instalacion');
    if (aviso && (navigator.standalone || matchMedia('(display-mode: standalone)').matches))
      aviso.textContent = 'Ya abriste Bruto FC como aplicación.';
    const form = document.querySelector('#push');
    if (!form) return;
    const boton = form.querySelector('button');
    const estado = form.querySelector('[role=status]');
    if (!('PushManager' in window && 'serviceWorker' in navigator && 'Notification' in window)) {
      estado.textContent = 'Los avisos no están disponibles aquí. Prueba desde la app instalada.';
      return;
    }
    async function sincronizar(sub, baja = false) {
      const r = await fetch(form.action, {method:'POST', headers:{
        'Content-Type':'application/json','X-CSRFToken':form.elements.csrfmiddlewaretoken.value
      }, body:JSON.stringify({...sub.toJSON(), baja})});
      if (!r.ok || r.redirected) throw Error();
    }
    try {
      const sw = await navigator.serviceWorker.ready;
      let sub = await sw.pushManager.getSubscription();
      function mostrar() {
        boton.textContent = sub ? 'Desactivar avisos' : 'Activar avisos';
        estado.textContent = sub ? 'Avisos activos en este dispositivo.' : 'Avisos desactivados.';
        boton.disabled = false;
      }
      if (sub && form.dataset.activo === '1') await sincronizar(sub);
      else sub = null;
      mostrar();
      boton.onclick = async () => {
        boton.disabled = true;
        try {
          if (sub) {
            await sincronizar(sub, true);
            await sub.unsubscribe();
            sub = null;
          } else {
            if (await Notification.requestPermission() !== 'granted') throw Error();
            const key = atob(form.dataset.clave.replace(/-/g,'+').replace(/_/g,'/') + '=');
            const nueva = await sw.pushManager.subscribe({userVisibleOnly:true,
              applicationServerKey:Uint8Array.from(key, c => c.charCodeAt(0))});
            try { await sincronizar(nueva); } catch (e) { await nueva.unsubscribe(); throw e; }
            sub = nueva;
          }
          mostrar();
        } catch {
          estado.textContent = 'No se pudo cambiar el aviso. Revisa el permiso de notificaciones y tu conexión.';
          boton.disabled = false;
        }
      };
    } catch { estado.textContent = 'No se pudo conectar. Vuelve a cargar la página.'; }
  });
})();
