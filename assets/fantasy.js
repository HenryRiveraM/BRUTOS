const plantilla = document.getElementById('fantasy-form');
const precios = JSON.parse(document.getElementById('costes').textContent);
const previos = JSON.parse(document.getElementById('anteriores').textContent).map(String);
const seleccion = [...plantilla.querySelectorAll('[name=puestos], [name=reservas]')];
function revisarEquipo() {
  const ids = seleccion.map(s => s.value).filter(Boolean);
  const unicos = [...new Set(ids)];
  const libres = 100 - unicos.reduce((s, d) => s + precios[d], 0);
  const altas = unicos.filter(d => !previos.includes(d)).length;
  document.getElementById('disponible').textContent = libres + ' M libres';
  document.getElementById('fichados').textContent = unicos.length + ' / 9';
  document.getElementById('cambios').textContent = previos.length ? altas + ' / 2 fichajes' : 'Primer equipo';
  const aviso = ids.length !== unicos.length ? 'Revisa las reservas. Hay jugadores repetidos.'
    : libres < 0 ? 'Excedes el presupuesto por ' + (-libres) + ' M.'
    : previos.length && altas > 2 ? 'Solo puedes incorporar dos jugadores nuevos.'
    : unicos.length < 9 ? 'Completa la cancha y las dos reservas.' : '';
  document.getElementById('revision').textContent = aviso || 'Equipo completo · ' + (100 - libres) + ' M';
  plantilla.querySelector('[type=submit]').disabled = Boolean(aviso);
}
plantilla.addEventListener('change', revisarEquipo);
plantilla.addEventListener('click', revisarEquipo);
window.addEventListener('pageshow', revisarEquipo);
revisarEquipo();
