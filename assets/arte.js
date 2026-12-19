(() => {
  const panel = document.querySelector('details.arte');
  const d = panel.dataset;
  const aviso = panel.querySelector('[role=status]');
  const imagen = panel.querySelector('img');
  const boton = panel.querySelector('button');
  const enlace = panel.querySelector('a');
  async function cargar(src) {
    const img = new Image();
    img.src = src;
    await img.decode();
    return img;
  }
  async function generar() {
    const historia = !!d.historia;
    const lienzo = document.createElement('canvas');
    const h = lienzo.height = historia ? 1920 : 1350;
    lienzo.width = 1080;
    const ctx = lienzo.getContext('2d');
    const [foto,logo] = await Promise.all([
      cargar(d.imagen || '/assets/granate-detalle.webp'), cargar('/assets/escudo-claro.webp'),
      document.fonts.load('700 100px Barlow'),document.fonts.load('700 32px Geist')
    ]);
    const crema = '#fff6e6', oro = '#efc99c';
    function texto(t,y,tam,color=crema,x=72,ancho=936,fuente='Barlow') {
      ctx.fillStyle=color;
      ctx.font='700 '+tam+'px '+fuente;
      ctx.fillText(t.toUpperCase(),x,y,ancho);
    }
    const alto = historia ? 1260 : 850;
    const escala = Math.max(1080/foto.width,alto/foto.height);
    ctx.fillStyle='#23151a';ctx.fillRect(0,0,1080,h);
    ctx.drawImage(foto,(1080-foto.width*escala)/2,(alto-foto.height*escala)*.34,foto.width*escala,foto.height*escala);
    const sombra=ctx.createLinearGradient(0,0,0,alto);
    sombra.addColorStop(0,'#0d080bc9'); sombra.addColorStop(.48,'#15111208'); sombra.addColorStop(1,'#481024');
    ctx.fillStyle=sombra;ctx.fillRect(0,0,1080,alto);
    ctx.fillStyle='#481024';ctx.fillRect(0,alto,1080,h-alto);
    ctx.drawImage(logo,68,historia?174:58,104,104);
    texto('Bruto FC',historia?249:133,66,crema,196);
    const y=historia?1080:674;
    texto(historia?'Mi temporada':d.resultado?'Resultado final':'Próxima jornada',y,34,oro,72,936,'Geist');
    if (historia) {
      texto(d.nombre,y+168,180);
      d.stats.split('|').forEach((n,i)=>{
        const x=72+i*240;
        texto(n,1450,113,crema,x,202);
        texto(['Partidos','Goles','Asist.','Puntos'][i],1506,28,oro,x,212,'Geist');
      });
    } else {
      texto(d.resultado || 'Bruto FC',y+162,175);
      texto((d.resultado?'Bruto FC  /  ':'vs. ')+d.nombre,977,94);
      texto(d.fecha+(d.wo==='1'?' · Walkover':''),1066,34,oro,72,936,'Geist');
      if (!d.resultado) texto(d.cancha,1125,30,crema,72,936,'Geist');
    }
    const pie=historia?1660:1240;
    ctx.fillStyle=oro;ctx.fillRect(72,pie-62,936,3);
    texto('Más que brutos, amigos',pie,30,crema,72,560,'Geist');
    texto('@bruto.fc.oficial',pie,26,oro,702,306,'Geist');
    const blob=await new Promise(resolve=>lienzo.toBlob(resolve,'image/png'));
    if (!blob) throw Error();
    enlace.href=imagen.src=URL.createObjectURL(blob);
    imagen.hidden=enlace.hidden=false;
    aviso.textContent='Puedes guardar la imagen y subirla desde Instagram.';
    const datos={files:[new File([blob],'bruto-fc.png',{type:'image/png'})]};
    if (navigator.canShare?.(datos)) {
      boton.hidden=false;
      boton.onclick=async()=>{
        try { await navigator.share(datos); }
        catch(e) { if(e.name!=='AbortError') aviso.textContent='Descarga el PNG para compartirlo.'; }
      };
    }
  }
  panel.ontoggle=()=>{
    if (panel.open && !imagen.src) generar().catch(()=>aviso.textContent='No se pudo generar. Cierra y abre para reintentar.');
  };
})();
