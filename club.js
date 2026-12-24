const camisetas = [
  { color: 'Nuestro debut', archivo: 'debut/equipo' },
  { color: 'granate', archivo: 'granate' },
  { color: 'negra', archivo: 'negra' }
];
const controles = document.querySelector('.controles');
const detalle = document.querySelector('#detalle');
const portada = { src: detalle.getAttribute('src'), srcset: detalle.srcset };
let actual = 0;

function cambiarCamiseta(paso) {
  actual = (actual + paso + camisetas.length) % camisetas.length;
  const camiseta = camisetas[actual];
  if (actual) {
    detalle.removeAttribute('srcset');
    detalle.src = 'assets/' + camiseta.archivo + '-detalle.webp';
  } else {
    detalle.srcset = portada.srcset;
    detalle.src = portada.src;
  }
  detalle.alt = !actual ? 'Los nueve Brutos del debut en la Canchita Negra' : 'Escudo BFC bordado sobre las rayas finas de la camiseta ' + camiseta.color;
  document.querySelector('#contador').textContent = '0' + (actual + 1) + ' / 03';
  document.querySelector('#color').textContent = actual ? 'Camiseta ' + camiseta.color : camiseta.color;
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
