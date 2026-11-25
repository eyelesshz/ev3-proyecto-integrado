'use strict';
// Seguridad: el servidor vuelve a validar todos los campos y permisos.
document.querySelectorAll('form').forEach(form => {
  form.addEventListener('submit', () => {
    const button = form.querySelector('button[type="submit"]');
    if (button && form.checkValidity()) {button.disabled = true;button.setAttribute('aria-busy','true');button.textContent='Procesando…';}
  });
});

// El lector QR es opcional: BarcodeDetector requiere soporte del navegador y contexto seguro.
const botonIniciar=document.getElementById('iniciar-qr');
if(botonIniciar){
 const video=document.getElementById('camara-qr');
 const estado=document.getElementById('scanner-estado');
 let stream=null,activo=false,detector=null;
 const detener=()=>{activo=false;if(stream) stream.getTracks().forEach(t=>t.stop());stream=null;video.hidden=true;};
 document.getElementById('detener-qr').addEventListener('click',()=>{detener();estado.textContent='Escáner detenido.';});
 botonIniciar.addEventListener('click',async()=>{
   if(!('BarcodeDetector' in window)||!navigator.mediaDevices?.getUserMedia){estado.textContent='Este navegador no admite el escáner integrado. Usa la cámara del teléfono o el buscador manual.';return;}
   try{
     detector=new BarcodeDetector({formats:['qr_code']});
     stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:'environment'},audio:false});
     video.srcObject=stream;video.hidden=false;await video.play();activo=true;estado.textContent='Apunta al código QR del lote.';
     const paso=async()=>{
       if(!activo)return;
       try{
         const encontrados=await detector.detect(video);
         if(encontrados.length){
           const valor=encontrados[0].rawValue.trim();
           const ruta=/\/lotes\/([0-9]+)\/?(?:$|[?#])/.exec(valor);
           detener();
           if(ruta){location.assign('/lotes/'+ruta[1]+'/');return;}
           location.assign('/lotes/?q='+encodeURIComponent(valor));return;
         }
       }catch(e){estado.textContent='La lectura falló. Puedes escribir el lote manualmente.';}
       if(activo)requestAnimationFrame(paso);
     };requestAnimationFrame(paso);
   }catch(e){detener();estado.textContent='No se pudo abrir la cámara. Verifica permisos, HTTPS y compatibilidad.';}
 });
 window.addEventListener('pagehide',detener);
}
