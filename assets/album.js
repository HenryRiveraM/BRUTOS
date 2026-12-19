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

for (const gallery of document.querySelectorAll('.galeria-debut')) {
  const serie = seriesJ2[gallery.dataset.serie];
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
    link.href = (serie ? '/assets/jornada-2/' : '/assets/debut/') + file + '.webp';
    const thumbnail = new Image();
    thumbnail.loading = 'lazy';
    thumbnail.alt = alt;
    if (!serie) [thumbnail.width, thumbnail.height] = sizes[file];
    thumbnail.src = serie ? '/assets/jornada-2/mini/' + file + '.webp' : link.href;
    link.append(thumbnail);
    gallery.append(link);
  }
  const bar = document.createElement('div');
  bar.className = 'cab-album';
  bar.innerHTML = `<strong>${serie ? serie[0] : "En la cancha"}</strong><span class="etiqueta">${photos.length} fotos</span>
    <button type="button" aria-label="Foto anterior">←</button>
    <button type="button" aria-label="Foto siguiente">→</button>`;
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
    <button aria-label="Anterior">←</button><span aria-live="polite"></span>
    <button aria-label="Siguiente">→</button><button aria-label="Cerrar">×</button>
  </div>`;
  document.body.append(dialog);
  const [prev, next, close] = dialog.querySelectorAll('button');
  const image = dialog.querySelector('img');
  let current = 0;
  function show(index) {
    current = (index + links.length) % links.length;
    image.src = links[current].href;
    image.alt = links[current].querySelector('img').alt;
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
