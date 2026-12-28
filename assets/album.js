const seriesJ3 = {
  partido3: ['En la cancha', [[4912, "Bruto FC y Brugui de frente"],
    [4631, "Jugador de Bruto FC con las manos en la cintura"],
    [4652, "Compañeros junto al campo"],
    [4658, "Dos compañeros antes del encuentro"],
    [4669, "El arco bajo el cielo nublado"],
    [4684, "El número 2 en el mediocampo"],
    [4724, "Bruto FC junto a la banda"],
    [4726, "Sebas corre con la número 7"],
    [4741, "Jugador frente a la banda"],
    [4745, "Bruto FC en campo propio"],
    [4764, "Lucas sigue la jugada"],
    [4778, "Disputa del balón junto a la grada"],
    [4782, "Jugadores en el área"],
    [4793, "Jugador junto al árbitro"],
    [4798, "Esperando el pase"],
    [4801, "Balón disputado entre dos rivales"],
    [4805, "Regreso al mediocampo"],
    [4821, "Marcaje junto a las gradas"],
    [4826, "Nacho en carrera"],
    [4830, "Avance por la banda"],
    [4833, "Jugada frente al arco"],
    [4840, "El equipo reunido"],
    [4845, "Los Brutos vuelven a la cancha"],
    [4852, "Compañeros en la mitad del campo"],
    [4853, "El equipo sale en grupo"],
    [4860, "Jugadores con Brugui al fondo"],
    [4865, "Una sonrisa en la cancha"],
    [4872, "El plantel de espaldas"],
    [4877, "Nacho con la número 4"],
    [4914, "Los Brutos en formación"],
    [4926, "Saludo a la cámara"],
    [4934, "Pausa para hidratarse"],
    [4944, "Entre risas junto a la cancha"],
    [4955, "Brugui con sus compañeros"],
    [4957, "Chichero con la número 9"]]],
  barra: ['Desde la tribuna', [[4975, "La barra de Bruto FC en las gradas"],
    [4995, "La afición de Bruto FC en la jornada 3"],
    [4976, "La afición reunida en la tribuna"],
    [4988, "La barra en las gradas azules"],
    [4984, "Sonrisas en la grada"]]]
};
const sizesJ3 = {"4631": [480, 640], "4652": [480, 640], "4658": [480, 640], "4669": [480, 854], "4684": [480, 640], "4724": [480, 854], "4726": [480, 641], "4741": [480, 640], "4745": [480, 641], "4764": [480, 641], "4778": [480, 640], "4782": [480, 641], "4793": [480, 640], "4798": [480, 641], "4801": [480, 640], "4805": [480, 640], "4821": [480, 640], "4826": [480, 640], "4830": [480, 640], "4833": [480, 640], "4840": [480, 641], "4845": [480, 270], "4852": [480, 640], "4853": [480, 640], "4860": [480, 641], "4865": [480, 641], "4872": [480, 640], "4877": [480, 640], "4912": [480, 270], "4914": [480, 270], "4926": [480, 854], "4934": [480, 854], "4944": [480, 641], "4955": [480, 640], "4957": [480, 854], "4975": [480, 360], "4976": [480, 360], "4984": [480, 360], "4988": [480, 640], "4995": [480, 640]};

const seriesJ2 = {
  cancha: ['En la cancha', [
    [449, 'Estirada hacia el palo'], [390, 'Seto con el dorsal 6'], [440, 'Junior con el balón'],
    [405, 'Remate desde el medio campo'], [411, 'En posición bajo los palos'],
    [464, 'Xavi saluda con el dorsal 34'], [389, 'Junior frente a las gradas'],
    [426, 'El arquero cruza los guantes'], [399, 'Remate frente a las gradas'],
    [463, 'Celebración con los puños en alto'], [453, 'Saludo del arquero'], [454, 'Sonrisa frente al arco']
  ]],
  redes: ['En redes', [
    ['6-pts', 'Ya son seis puntos'], ['nuevo-fichaje', 'Nuevo fichaje, Junior'],
    ['match-day-v3', 'La previa de la jornada 2'], ['convocados', 'Convocados de la jornada 2']
  ]],
  historias: ['Historias', [
    ['nuevo-fichaje-v', 'Presentación de Junior'], ['match-day-v3-vertical', 'Sport Matozoide contra Bruto FC'],
    ['convocados-v', 'Lista de convocados']
  ]]
};

const anchosJ2 = {"match-day-v3": 1080, "match-day-v3-vertical": 1127, "399": 1350, "454": 1350, "convocados": 1080, "final-del-partido": 1080, "6-pts": 1080, "463": 1350, "405": 1350, "389": 1800, "464": 1350, "449": 1350, "453": 1350, "convocados-v": 1127, "411": 1350, "426": 1350, "390": 1037, "nuevo-fichaje-v": 1127, "440": 1350, "mvp": 1080, "nuevo-fichaje": 1080};
const sizesJ2 = {"389": [640, 854], "390": [640, 936], "399": [600, 800], "405": [600, 800], "411": [600, 800], "426": [600, 800], "440": [600, 800], "449": [600, 800], "453": [600, 800], "454": [600, 800], "463": [600, 800], "464": [600, 800], "6-pts": [640, 800], "convocados-v": [640, 1141], "convocados": [640, 800], "final-del-partido": [640, 800], "match-day-v3-vertical": [640, 1141], "match-day-v3": [640, 800], "mvp": [640, 800], "nuevo-fichaje-v": [640, 1141], "nuevo-fichaje": [640, 800]};

// El carrusel fija la altura. Cada foto necesita un ancho distinto en pantallas Retina.
const ajustarAncho = img => {
  img.sizes = Math.ceil(img.getBoundingClientRect().width) + 'px';
};
const medidas = new ResizeObserver(entries => {
  for (const entry of entries) ajustarAncho(entry.target);
});

function cargarFoto(img) {
  if (img.dataset.candidatas) {
    ajustarAncho(img);
    medidas.observe(img);
    img.srcset = img.dataset.candidatas;
  }
  img.src = img.dataset.src;
}

// Limita la precarga a las fotos cercanas, también dentro del carrusel horizontal.
const cercanas = 'IntersectionObserver' in window ? new IntersectionObserver(entries => {
  for (const { target, isIntersecting } of entries) {
    if (!isIntersecting) continue;
    cercanas.unobserve(target);
    cargarFoto(target);
  }
}, { rootMargin: '400px 300px', scrollMargin: '0px 300px' }) : null;

for (const gallery of document.querySelectorAll('.galeria-debut')) {
  const tercera = seriesJ3[gallery.dataset.serie];
  const serie = tercera || seriesJ2[gallery.dataset.serie];
  const photos = serie ? serie[1] : [
    ['equipo', 'El equipo en la Canchita Negra'], [30, 'Remate en el aire'],
    [20, 'Entre risas'], [21, 'Saludo desde la cancha'], [24, 'La espalda del siete'],
    [25, 'Con los guantes puestos'], [26, 'El arquero'], [29, 'Pulgar arriba'],
    [31, 'Chichero frente a las gradas'], [32, 'Conducción de balón'],
    [35, 'El siete remata'], [33, 'El siete de Bruto FC'], [15, 'Rivera y su compañero'],
    [16, 'Remate del diecisiete'], [18, 'Pofy en carrera'], [19, 'Saque del arquero']
  ];
  const sizes = {"15": [1280, 961], "equipo": [1800, 1350], "19": [1280, 1921], "35": [1280, 960], "18": [1280, 1920], "33": [1280, 1920], "25": [1280, 1921], "29": [1280, 1565], "24": [1280, 1921], "32": [1280, 1921], "31": [1280, 1707], "30": [1280, 960], "26": [1280, 1888], "21": [1280, 1921], "20": [1280, 1920], "16": [1280, 1921]};
  for (const [file, alt] of photos) {
    const link = document.createElement('a');
    link.href = (tercera ? '/assets/jornada-3/' : serie ? '/assets/jornada-2/' : '/assets/debut/') + file + '.webp';
    const thumbnail = new Image();
    thumbnail.loading = 'lazy';
    thumbnail.alt = alt;
    [thumbnail.width, thumbnail.height] = (tercera ? sizesJ3 : serie ? sizesJ2 : sizes)[file];
    thumbnail.style.aspectRatio = thumbnail.width + " / " + thumbnail.height;
    thumbnail.decoding = 'async';
    const opciones = [];
    if (tercera) {
      opciones.push('/assets/jornada-3/mini/' + file + '.webp 480w', link.href + ' 1440w');
      if (thumbnail.width > thumbnail.height) {
        link.href = '/assets/jornada-3/hd/' + file + '.webp';
        opciones.push(link.href + ' 2560w');
      }
    } else if (serie) {
      opciones.push('/assets/rapido/j2/' + file + '.webp 360w',
        '/assets/jornada-2/mini/' + file + '.webp ' + thumbnail.width + 'w',
        link.href + ' ' + anchosJ2[file] + 'w');
    } else {
      opciones.push('/assets/debut/mini/' + file + '.webp 400w');
      if (file === 'equipo') opciones.push('/assets/rapido/equipo-720.webp 720w');
      if ([15, 30, 35].includes(file)) opciones.push('/assets/rapido/' + file + '.webp 800w');
      opciones.push(link.href + ' ' + thumbnail.width + 'w');
    }
    thumbnail.dataset.src = link.href;
    thumbnail.dataset.candidatas = opciones.join(', ');
    link.append(thumbnail);
    gallery.append(link);
    if (cercanas) cercanas.observe(thumbnail);
    else cargarFoto(thumbnail);
  }
  const bar = document.createElement('div');
  bar.className = 'cab-album';
  bar.innerHTML = `<strong>${serie ? serie[0] : "En la cancha"}</strong><span class="etiqueta">${photos.length} fotos</span>
    <button type="button" aria-label="Foto anterior">Anterior</button>
    <button type="button" aria-label="Foto siguiente">Siguiente</button>`;
  gallery.before(bar);
  const [back, forward] = bar.querySelectorAll('button');
  function update() {
    back.disabled = gallery.scrollLeft <= 1;
    forward.disabled = gallery.scrollLeft + gallery.clientWidth >= gallery.scrollWidth - 1;
  }
  function move(direction) {
    const origin = gallery.getBoundingClientRect().left;
    const links = [...gallery.children];
    if (direction < 0) links.reverse();
    const target = links.find(link => (link.getBoundingClientRect().left - origin) * direction > 2);
    if (target) gallery.scrollBy({
      left: target.getBoundingClientRect().left - origin,
      behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth'
    });
  }
  back.onclick = () => move(-1);
  forward.onclick = () => move(1);
  gallery.addEventListener('scroll', update);
  new ResizeObserver(update).observe(gallery);
  update();
}

for (const album of document.querySelectorAll('[data-album]')) {
  const links = [...album.querySelectorAll('a:has(img)')];
  if (!links.length || !window.HTMLDialogElement) continue;
  const dialog = document.createElement('dialog');
  dialog.className = 'visor';
  dialog.setAttribute('aria-label', 'Fotos de la jornada');
  dialog.innerHTML = `<img alt=""><div>
    <button aria-label="Anterior">Anterior</button><span aria-live="polite"></span>
    <button aria-label="Siguiente">Siguiente</button><button aria-label="Cerrar">×</button>
  </div>`;
  document.body.append(dialog);
  const [prev, next, close] = dialog.querySelectorAll('button');
  const image = dialog.querySelector('img');
  let current = 0;
  function show(index) {
    current = (index + links.length) % links.length;
    const enlace = links[current];
    const mini = enlace.querySelector('img');
    image.alt = mini.alt;
    if (mini.complete && mini.naturalWidth && mini.currentSrc !== enlace.href) {
      image.src = mini.currentSrc;
      const completa = new Image();
      completa.onload = () => {
        if (links[current] === enlace && dialog.open) image.src = completa.src;
      };
      completa.src = enlace.href;
    } else {
      image.src = enlace.href;
    }
    dialog.querySelector('span').textContent = (current + 1) + ' / ' + links.length;
  }
  links.forEach((link, index) => link.addEventListener('click', event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey) return;
    event.preventDefault();
    show(index);
    dialog.showModal();
  }));
  prev.hidden = next.hidden = links.length === 1;
  prev.onclick = () => show(current - 1);
  next.onclick = () => show(current + 1);
  close.onclick = () => dialog.close();
  dialog.onclick = event => { if (event.target === dialog) dialog.close(); };
  dialog.onkeydown = event => {
    if (event.key === 'ArrowRight') next.click();
    if (event.key === 'ArrowLeft') prev.click();
  };
  let start;
  image.ontouchstart = event => { start = event.touches[0].clientX; };
  image.ontouchend = event => {
    const dx = event.changedTouches[0].clientX - start;
    if (Math.abs(dx) > 55) show(current - Math.sign(dx));
  };
}
