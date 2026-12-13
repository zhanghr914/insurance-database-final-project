import fs from 'node:fs/promises';
import path from 'node:path';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const sharp=require('sharp');
const root=path.resolve(path.dirname(new URL(import.meta.url).pathname),'..');
for(const name of ['reference_architecture','workflows','data_model']){
  const svg=await fs.readFile(path.join(root,'docs',name+'.svg'),'utf8');
  await sharp(Buffer.from(svg),{density:150}).png().toFile(path.join(root,'docs',name+'.png'));
}
console.log('Rendered three compact editable SVG diagrams; Graphviz alternatives are retained.');
