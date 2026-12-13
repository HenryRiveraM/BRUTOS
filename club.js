const camisetas = [
  { color: 'granate', archivo: 'granate' },
  { color: 'negra', archivo: 'negra' }
];
const controles = document.querySelector('.controles');
const detalle = document.querySelector('#detalle');
let actual = 0;

function cambiarCamiseta(paso) {
  actual = (actual + paso + camisetas.length) % camisetas.length;
  const camiseta = camisetas[actual];
  detalle.src = 'assets/' + camiseta.archivo + '-detalle.webp';
  detalle.alt = 'Escudo BFC bordado sobre las rayas finas de la camiseta ' + camiseta.color;
  document.querySelector('#contador').textContent = '0' + (actual + 1) + ' / 02';
  document.querySelector('#color').textContent = 'Camiseta ' + camiseta.color;
}

const [anterior, siguiente] = controles.querySelectorAll('button');
anterior.addEventListener('click', () => cambiarCamiseta(-1));
siguiente.addEventListener('click', () => cambiarCamiseta(1));
controles.hidden = false;

const enlaces = [...document.querySelectorAll('nav a[href^="#"]')];
const secciones = enlaces.map(enlace => document.querySelector(enlace.hash));
const observador = new IntersectionObserver(() => {
  const actual = secciones.filter(seccion => seccion.getBoundingClientRect().top <= innerHeight * 0.45).pop() || secciones[0];
  for (const enlace of enlaces) {
    if (enlace.hash === '#' + actual.id) enlace.setAttribute('aria-current', 'location');
    else enlace.removeAttribute('aria-current');
  }
}, { rootMargin: '-44% 0px -55% 0px' });
secciones.forEach(seccion => observador.observe(seccion));
