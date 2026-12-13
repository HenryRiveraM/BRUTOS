const papeleta = document.querySelector('.papeleta');
if (papeleta) {
  const notas = [...papeleta.querySelectorAll('input[type="number"]')];
  const avance = papeleta.querySelector('.avance-votos');
  const progreso = avance.querySelector('progress');
  function actualizarAvance() {
    const completas = notas.filter(nota => nota.value && nota.validity.valid).length;
    progreso.value = completas;
    avance.querySelector('span').textContent = completas + ' de ' + notas.length + ' calificados';
  }

  for (const nota of notas) {
    const tarjeta = nota.closest('fieldset');
    const control = document.createElement('input');
    control.type = 'range';
    control.min = nota.min;
    control.max = nota.max;
    control.value = nota.value || '5';
    control.className = 'escala-voto';
    control.setAttribute('aria-label', 'Calificar a ' + tarjeta.querySelector('legend').textContent);
    tarjeta.querySelector('.mvp-voto').before(control);

    function elegirNota() {
      nota.value = control.value;
      actualizarAvance();
    }
    control.addEventListener('input', elegirNota);
    control.addEventListener('click', elegirNota);
    nota.addEventListener('input', () => {
      if (nota.validity.valid) control.value = nota.value;
      actualizarAvance();
    });
  }
  actualizarAvance();
  avance.hidden = false;
}
