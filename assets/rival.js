const rival = document.getElementById('id_rival');
const otroRival = document.getElementById('id_otro_rival');

function actualizarRival() {
  const manual = rival.value === '__otro__';
  otroRival.closest('p').hidden = !manual;
  otroRival.disabled = !manual;
  otroRival.required = manual;
}

rival.addEventListener('change', actualizarRival);
window.addEventListener('pageshow', actualizarRival);
actualizarRival();
