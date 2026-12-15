// node tools/fotos.cjs <lámina 5x5> <plato|producto> <primer id>
// Requiere sharp solo para preparación local de recursos.
const sharp = require('sharp');
const fs = require('node:fs');
const [archivo,tipo,desde,mapa] = process.argv.slice(2);
async function procesar(){
  if(!['plato','producto'].includes(tipo)||!Number.isInteger(+desde)) throw Error('Argumentos inválidos');
  const {width,height}=await sharp(archivo).metadata();
  fs.mkdirSync('nouri/static/fotos',{recursive:true});
  for(let i=0;i<25;i++){
    const codigo=mapa ? Number(mapa.split(',')[i]) : +desde+i;
    if (!codigo) continue;
    if(!Number.isSafeInteger(codigo)||codigo<1) throw Error('Código inválido');
    const nombre='nouri/static/fotos/'+tipo+codigo+'.webp';
    if(fs.existsSync(nombre)) throw Error('Ya existe '+nombre);
    const left=Math.round(i%5*width/5),top=Math.round(Math.floor(i/5)*height/5);
    const buffer=await sharp(archivo).extract({left,top,width:Math.floor(width/5),height:Math.floor(height/5)})
      .webp({quality:88}).toBuffer();
    await sharp(buffer).metadata();
    fs.writeFileSync(nombre,buffer);
  }
}
procesar().catch(e=>{console.error(e);process.exitCode=1});
