// node tools/fotos.cjs <lámina 5x5> <plato|producto> <primer id>
// Requiere sharp solo para preparación local de recursos.
const sharp = require('sharp');
const fs = require('node:fs');
const [archivo,tipo,desde,mapa,columnas='5',filas='5'] = process.argv.slice(2);
async function procesar(){
  if(!['plato','producto'].includes(tipo)||!Number.isInteger(+desde)) throw Error('Argumentos inválidos');
  const {width,height}=await sharp(archivo).metadata();
  // Find white gutters near the nominal grid boundaries on package sheets.
  const pixels = await sharp(archivo).removeAlpha().greyscale().raw().toBuffer();
  const nx=Number(columnas),ny=Number(filas);
  if (![nx,ny].every(n=>Number.isInteger(n)&&n>=1&&n<=10)) throw Error('Cuadrícula inválida');
  function cortes(size, vertical) {
    const partes=vertical?nx:ny;
    const cortes = [0];
    for (let j=1;j<partes;j++) {
      const center = size*j/partes;
      let best = Math.round(center), score = Infinity;
      if (tipo==='producto') {
        for(let i=Math.round(center-size*.045);i<center+size*.045;i++){
          let cost = Math.abs(i-center)*5;
          for(let k=0;k<(vertical?height:width);k++){
            const v=pixels[vertical?k*width+i:i*width+k];
            cost+=Math.max(0,243-v);
          }
          if(cost<score){best=i;score=cost;}
        }
      }
      cortes.push(best);
    }
    return [...cortes,size];
  }
  const xs=cortes(width,true),ys=cortes(height,false);
  fs.mkdirSync('nouri/static/fotos',{recursive:true});
  for(let i=0;i<nx*ny;i++){
    const codigo=mapa ? Number(mapa.split(',')[i]) : +desde+i;
    if (!codigo) continue;
    if(!Number.isSafeInteger(codigo)||codigo<1) throw Error('Código inválido');
    const nombre='nouri/static/fotos/'+tipo+codigo+'.webp';
    if(fs.existsSync(nombre)) throw Error('Ya existe '+nombre);
    const x=i%nx,y=Math.floor(i/nx),left=xs[x],top=ys[y];
    const buffer=await sharp(archivo).extract({left,top,width:xs[x+1]-left,height:ys[y+1]-top})
      .resize({width:512,height:512,fit:"inside",withoutEnlargement:true}).webp({quality:88}).toBuffer();
    await sharp(buffer).metadata();
    fs.writeFileSync(nombre,buffer);
  }
}
procesar().catch(e=>{console.error(e);process.exitCode=1});
