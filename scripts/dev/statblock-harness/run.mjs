import {PACKS,T20,clone} from './env.mjs';
import fs from 'node:fs';
const TEMPLATE=JSON.parse(fs.readFileSync(new URL('./npc_template.json',import.meta.url),'utf8'));
globalThis.ActorT20=class{constructor(d){this.d=d;this.system={toObject:()=>clone(TEMPLATE)};}};
const {default:Parser}=await import('./parser.mjs');
Parser.packequipamentos=[...PACKS['equipamentos'],...PACKS['equipamentos-magicos']];
Parser.packsmagias=PACKS['magias']; Parser.packspoderes=PACKS['poderes']; Parser.npcFeatures=PACKS['habilidades-de-criaturas'];
export async function parse(raw){
  const statblock=raw.replace(/-\n/g,'')
   .replace(/([a-zA-Z0-9áâãàäéêèëíìïóôõòöúùüçñ,])(\n)([a-z0-9áâãàäéêèëíìïóôõòöúùüçñ\-+()])/g,'$1 $3')
   .replace(/\n(Magias\s*.*\.)\s*(\d[ºo][\s\S]*?\.)/,(_,m,s)=>`\n${m} ${s.replace(/\n/g,' ')}`)
   .replaceAll(/–/g,'-');
  const p=new Parser({}); const schema=clone(TEMPLATE); const log=[]; const items=[];
  p.object.items=[]; p.object.effects=[];
  p.parseData(statblock,schema,items,log); p.parseSkills(statblock,schema,items,log); p.parseAbilities(statblock,schema,items,log);
  p.parseWeapons(statblock,schema,items,log); p.parseTreasure(statblock,schema,items,log); p.parseDefense(statblock,schema,items,log);
  return {schema,items,log,effects:p.object.effects,parser:p};
}
if (process.argv[1]?.endsWith('run.mjs') && process.argv[2]) {
  const r=await parse(fs.readFileSync(process.argv[2],'utf8'));
  const s=r.schema;
  console.log('LOG:'); for(const l of r.log) console.log('  ',l.success?'ok ':'ERR',l.message);
  console.log('nd',s.attributes.nd,'| pv',s.attributes.pv.max,'| pm',s.attributes.pm.max,'| defesa.base',s.attributes.defesa.base,'| tamanho',s.tracos.tamanho,'| tipo',s.detalhes.tipo,s.detalhes.raca,'| role',s.detalhes.role);
  console.log('atributos',Object.fromEntries(Object.entries(s.atributos).map(([k,v])=>[k,v.base])));
  console.log('walk',s.attributes.movement.walk.base,'fly',s.attributes.movement.fly.base,'| sentidos',JSON.stringify(s.attributes.sentidos),'| tesouro',s.detalhes.tesouro,'| ataquescac',s.detalhes.ataquescac);
  console.log('perícias com treino/outros:',Object.entries(s.pericias).filter(([k,v])=>v.treinado||v.outros).map(([k,v])=>`${k}:${v.treinado?'T':''}${v.outros?'+'+v.outros:''}`).join(' '));
  console.log('ITENS ('+r.items.length+'):'); for(const i of r.items) console.log('  -',i.type,'|',i.name,'|',JSON.stringify(i.system?.rolls?.map(x=>x.parts?.[x.parts.length>2?1:0]))?.slice(0,100));
  console.log('efeitos:',r.effects.length);
}
