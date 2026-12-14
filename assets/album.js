for (const gallery of document.querySelectorAll('.galeria-debut')) {
  const photos = [
    ['equipo', 'El equipo en la Canchita Negra'], [30, 'Remate en el aire'],
    [20, 'Entre risas'], [21, 'Saludo desde la cancha'], [24, 'La espalda del siete'],
    [25, 'Con los guantes puestos'], [26, 'El arquero'], [29, 'Pulgar arriba'],
    [31, 'Chichero frente a las gradas'], [32, 'Conducción de balón'],
    [35, 'El siete remata'], [33, 'El siete de Bruto FC'], [15, 'Rivera y su compañero'],
    [16, 'Remate del diecisiete'], [18, 'Pofy en carrera'], [19, 'Saque del arquero']
  ];
  for (const [file, alt] of photos) {
    const link = document.createElement('a');
    link.href = '/assets/debut/' + file + '.webp';
    const thumbnail = new Image();
    thumbnail.loading = 'lazy';
    thumbnail.alt = alt;
    thumbnail.src = '/assets/debut/mini/' + file + '.webp';
    link.append(thumbnail);
    gallery.append(link);
  }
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
