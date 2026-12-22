import {PACKS,T20,clone} from './env.mjs';
import fs from 'node:fs';
const {parse}=await import('./run.mjs');
const TOKEN=JSON.parse(fs.readFileSync(new URL('./token_template.json',import.meta.url),'utf8')).prototypeToken;
const rid=(()=>{const a='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';let s=1;const r=()=>{s=(s*1664525+1013904223)%4294967296;return s/4294967296;};return ()=>Array.from({length:16},()=>a[Math.floor(r()*62)]).join('');})();
const slugN=(s)=>s.normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
const STOP=new Set(['de','da','do','das','dos','e','em','a','o','com','para','por']);
const titleCase=(s)=>s.toLowerCase().split(' ').map((w,i)=>(i>0&&STOP.has(w))?w:w.charAt(0).toUpperCase()+w.slice(1)).join(' ');
const actKey=Object.fromEntries(Object.entries(T20.abilityActivationTypes).map(([k,v])=>[String(v).toLowerCase(),k]));
const LABEL=/^(INICIATIVA|DEFESA|PONTOS DE VIDA|PONTOS DE MANA|DESLOCAMENTO|CORPO A CORPO|À DISTÂNCIA|FOR [-–]?\d|PERÍCIAS|EQUIPAMENTO|TESOURO)/;
function clean(text){
  return text.split('\n').map(l=>{
    l=l.replace(/\s{3,}\S{1,2}$/,'').replace(/^[-,.a-zA-Z]{1,2}\s{2,}/,'').replace(/\s{3,}/g,' ').trim();
    l=l.replace(/([.)])\s+e\s*$/,'$1').replace(/\[BANDO\]\s*/g,'').replace(/(\d)\.(\d{3})\b/g,'$1$2').replace(/–/g,'-');
    return l;
  }).filter(l=>l.length>2).join('\n');
}
function paragraphs(lines){
  const P=[]; let cur=null; let seenMagias=false;
  const headRe=/^((?:[A-ZÀ-ÚÇ’'\-]{2,}\s+)+)(\([^)]*\))?\s*(.*)$/;
  for(const raw of lines){
    const l=raw.trim(); if(!l) continue;
    const prev=cur?cur.text.trim():'';
    const endsPar=!cur||/[.)!:]$/.test(prev)||/-$/.test(prev)===false&&cur.kind!=='ability'&&LABEL.test(l);
    let kind=null;
    if(LABEL.test(l)) kind='label';
    else if(/^•\s/.test(l) && seenMagias) kind='spell';
    else if(/^(MAGIAS)\b/.test(l)) { kind='magias'; seenMagias=true; }
    else if(headRe.test(l) && (!cur||/[.)!:]$/.test(prev))) kind='ability';
    if(kind){ cur={kind,text:l}; P.push(cur); }
    else if(cur){ cur.text+= (/-$/.test(cur.text)?'':' ')+l; if(/-$/.test(cur.text)) cur.text=cur.text.slice(0,-1); }
    else { cur={kind:'head',text:l}; P.push(cur); }
  }
  return P;
}
function newItemBase(tpl){const d=clone(tpl);d._id=rid();delete d.uuid;d.folder=null;d.sort=0;d.ownership={default:0};d.flags=d.flags||{};d._stats={coreVersion:'14.370',systemId:'tormenta20',systemVersion:'1.6.7'};d.effects=(d.effects||[]).map(e=>{const x=clone(e);x._id=rid();delete x._key;delete x._stats;x.origin=null;return x;});return d;}

const LABEL_T=/^(Iniciativa\s+[+-]?\d|Defesa\s+\d|Pontos de Vida\s+\d|Pontos de Mana\s+\d|Deslocamento\b|Corpo a Corpo\b|À Distância\b|For\s+[-—–\d]|Perícias\b|Equipamento\b|Tesouro\b)/i;
const STARTERS=new Set(['Uma','Um','O','A','Os','As','Quando','Se','Sempre','Você','Ela','Ele','Eles','Elas','Enquanto','Ao','No','Na','Nos','Nas','Em','Pode','Seu','Sua','Seus','Suas','Cada','Todo','Toda','Esta','Este','Essa','Esse','Como','Para','Por','Durante','Dois','Duas','Três','Qualquer','Caso','Após','Antes','Quem','Sob','Ganha','Recebe','Usa','Pelo','Pela','De']);
const CONN=new Set(['de','da','do','das','dos','e','em','com','para','por','ao','à','a','o']);
const ABIL_NAMES=new Set([...PACKS['habilidades-de-criaturas'],...PACKS['poderes']].map(i=>slugN(i.name)));
function titleHeading(line,own){
  const tok=line.split(/\s+/); const ownW=new Set(own.split(/\s+/).map(w=>w.toLowerCase()));
  let i=0; const H=[]; let paren=null;
  while(i<tok.length){
    const w=tok[i];
    if(w.startsWith('(')){ let j=i,s=''; while(j<tok.length){ s+=(s?' ':'')+tok[j]; if(tok[j].includes(')')) break; j++; } paren=s; i=j+1; break; }
    if(/^[A-ZÀ-Ú][A-Za-zÀ-úçÇ’'\-]*$/.test(w)){ H.push(w); i++; }
    else if(CONN.has(w) && H.length && i+1<tok.length && /^[A-ZÀ-Ú]/.test(tok[i+1])){ H.push(w); i++; }
    else break;
  }
  if(!H.length) return null;
  const next=tok[i];
  let h=[...H];
  if(!paren){
    // tira palavras iniciais de frase / nome da própria criatura do fim do título
    while(h.length>1 && (STARTERS.has(h[h.length-1]) || ownW.has(h[h.length-1].toLowerCase()))) h.pop();
    if(h.length===H.length) return null;                 // nada sobrou como "início de frase": não é título
    if(h.length<2 && !ABIL_NAMES.has(slugN(h.join(' ')))) return null;
    const restStart=H.slice(h.length).join(' ')+(next?' '+tok.slice(i).join(' '):'');
    return {heading:h.join(' '),paren:null,rest:(H.slice(h.length).join(' ')+' '+tok.slice(i).join(' ')).trim()};
  }
  return {heading:h.join(' '),paren,rest:tok.slice(i).join(' ')};
}
function paragraphsTitle(lines,own){
  const P=[]; let cur=null; let seenLabel=false; let seenMagias=false;
  for(const raw of lines){
    const l=raw.trim(); if(!l) continue;
    if(LABEL_T.test(l)){ seenLabel=true; cur={kind:'label',text:l}; P.push(cur); continue; }
    if(/^Magias\b/.test(l)&&seenLabel){ cur={kind:'magias',text:l}; seenMagias=true; P.push(cur); continue; }
    if(/^•\s/.test(l)&&seenMagias){ cur={kind:'spell',text:l}; P.push(cur); continue; }
    if(!seenLabel){ cur={kind:'head',text:l}; P.push(cur); continue; }
    const th=cur&&['label','magias','spell','ability'].includes(cur.kind)?titleHeading(l,own):null;
    if(th && !(cur&&cur.kind==='label'&&/^(Perícias|Equipamento|Tesouro|For)\b/i.test(cur.text))){ cur={kind:'ability',text:`${th.heading.toUpperCase()}${th.paren?' '+th.paren:''} ${th.rest}`.trim()}; P.push(cur); continue; }
    if(cur){ cur.text+=(/-$/.test(cur.text)?'':' ')+l; if(/-$/.test(cur.text)) cur.text=cur.text.slice(0,-1); }
  }
  return P;
}

const GENERIC=PACKS['habilidades-de-criaturas'].find(i=>i.name==='Agarrar Aprimorado')||PACKS['poderes'][0];
function findPack(packs,name){const s=slugN(name);for(const p of packs){const f=p.find(i=>slugN(i.name)===s);if(f)return f;}return null;}
function mkAbility(heading,paren,body){
  const name=titleCase(heading.trim());
  let it=findPack([PACKS['habilidades-de-criaturas'],PACKS['poderes']],name);
  const d=newItemBase(it||GENERIC); d.name=name; d.type='poder';
  if(!it){ d.system.rolls=[]; d.effects=[]; d.img='systems/tormenta20/icons/poderes/combate.webp'; d.system.tipo='ability'; d.system.subtipo=''; }
  let exec='',pm=0;
  if(paren){ const inner=paren.replace(/[()]/g,''); const [a,b]=inner.split(','); exec=actKey[a.trim().toLowerCase()]||''; const m=(b||'').match(/(\d+)/); pm=m?Number(m[1]):0; }
  d.system.ativacao={...(d.system.ativacao||{}),execucao:exec,custo:pm,qtd:'',condicao:'',special:''};
  d.system.description={value:`<p>${body}</p>`,unidentified:''};
  return d;
}
function mkSpell(line){
  const m=line.replace(/^•\s*/,'').match(/^(.+?)\s*\(([^)]*)\)\s*(.*)$/);
  const name=(m?m[1]:line).trim(); const paren=m?.[2]||''; const body=m?.[3]||'';
  const it=findPack([PACKS['magias']],name);
  const d=newItemBase(it|| {type:'magia',name,img:'icons/svg/book.svg',system:{description:{value:'',unidentified:''},rolls:[]},effects:[]});
  d.name=name; d.type='magia';
  const pmm=paren.match(/(\d+)\s*PM/i); 
  d.system.description={value:`<p>${body}</p>`,unidentified:''};
  return {item:d,found:!!it};
}

const DMG=Object.fromEntries(Object.entries(T20.damageTypes).map(([k,v])=>[slugN(String(v)),k]));
const COND=Object.fromEntries(Object.entries(T20.conditionTypes).map(([k,v])=>[slugN(String(v)),k]));
function parseResist(defLine,s,log){
  const rest=defLine.replace(/^DEFESA\s+\d+,\s*FORT\s*[+-]?\d+,\s*REF\s*[+-]?\d+,\s*VON\s*[+-]?\d+[,;]?\s*/i,'');
  if(!rest) return;
  const groups=rest.split(/(?=(?:imunidade a|redução de|reducao de|resistência a|vulnerabilidade a|evasão)\b)/i).map(x=>x.replace(/[,;]\s*$/,'').trim()).filter(Boolean);
  const ic=[]; const txt=[];
  for(const g of groups){
    let m;
    if((m=g.match(/^imunidade a (.*)$/i))){ for(const it of m[1].split(/,| e /).map(x=>x.trim()).filter(Boolean)){ const k=slugN(it); if(COND[k]) ic.push(COND[k]); else if(DMG[k]) s.tracos.resistencias[DMG[k]].imunidade=true; } }
    else if((m=g.match(/^redu[cç][aã]o de (.+?) (\d+)/i))){ const k=DMG[slugN(m[1])]; if(k&&s.tracos.resistencias[k]) s.tracos.resistencias[k].base=Number(m[2]); }
    else if((m=g.match(/^vulnerabilidade a (.*)$/i))){ for(const it of m[1].split(/,| e /)){ const k=DMG[slugN(it.trim())]; if(k) s.tracos.resistencias[k].vulnerabilidade=true; } }
    txt.push(g);
  }
  if(ic.length) s.tracos.ic.value=[...new Set(ic)];
  s.detalhes.resistencias=txt.join('; ');
}
function fallbackWeapons(line,s,parser,items){
  const body=line.replace(/^(CORPO A CORPO|À DISTÂNCIA)\s*/i,'');
  const re=/([A-Za-zÀ-ú' ]+?)(?:\s+x(\d+))?\s+([+-]\d+)\s*\(([^)]*)\)/g; let m;
  while((m=re.exec(body))){
    let nome=m[1].replace(/^(e|ou)\s+/i,'').replace(/,\s*alcance.*$/i,'').trim(); const qtd=Number(m[2]||1); const atk=Number(m[3]);
    if(items.some(i=>i.type==='arma'&&slugN(i.name)===slugN(nome))) continue;
    const base=PACKS['equipamentos'].find(i=>i.type==='arma'&&i.name==='Adaga'); const d=newItemBase(base);
    d.name=titleCase(nome); d.img='systems/tormenta20/icons/itens/equipamentos/adaga.webp'; d.system.description={value:'',unidentified:''};
    d.system.preco=0; d.system.espacos=0; d.system.equipado=1; if(qtd>1) d.system.qtd=qtd;
    const dm=m[4].split(',')[0].match(/(\d+d\d+(?:[+-]\d+)?)/); const crit=(m[4].split(',')[1]||'').trim().match(/(\d+)?\/?(x\d+)?/);
    const dano=d.system.rolls.find(r=>r.type==='dano'); if(dano&&dm) dano.parts=[[dm[1],'corte','weapon'],['','','']];
    d.system.criticoM=crit&&crit[1]?Number(crit[1]):20; d.system.criticoX=crit&&crit[2]?Number(crit[2].slice(1)):2;
    if(!s.pericias.luta.treinado){ s.pericias.luta.value=atk; parser.parseSkill('luta',s.pericias.luta,s); }
    items.push(d);
  }
}

export async function buildActor(block,opts={}){
  const lines=clean(block.text).split('\n');
  const upper=/^INICIATIVA/m.test(lines.join('\n'));
  const P=upper?paragraphs(lines):paragraphsTitle(lines,block.name);
  { // descarta tudo depois da linha de Tesouro (texto narrativo que o extrator pode ter trazido) e corta no primeiro ponto final
    const ti=P.findIndex(p=>p.kind==='label'&&/^Tesouro\b/i.test(p.text));
    if(ti>=0){ P.length=ti+1; let depth=0,cut=-1; const t=P[ti].text; for(let k=0;k<t.length;k++){ const ch=t[k]; if(ch==='(')depth++; else if(ch===')')depth--; else if(ch==='.'&&depth===0){cut=k;break;} } if(cut>0) P[ti].text=t.slice(0,cut+1); }
  }
  const struct=P.filter(p=>['head','label'].includes(p.kind)).map(p=>p.text);
  const r=await parse(struct.join('\n'));
  const s=r.schema, log=r.log.filter(l=>!l.success&&!/Imunidades|Armas|Deslocamentos/.test(l.message)).map(l=>l.message);
  // movimento: primeiro "Deslocamento"
  const mv=struct.find(l=>/^DESLOCAMENTO/i.test(l));
  if(mv){
    const mov=s.attributes.movement; for(const k of ['walk','fly','swim','climb','burrow']) if(mov[k]) mov[k].base=0;
    for(const seg of mv.replace(/^DESLOCAMENTO\s*/i,'').split(/,\s*/)){
      const m=seg.match(/(\d+(?:,\d+)?)\s*m/); if(!m) continue; const v=Math.round(parseFloat(m[1].replace(',','.')));
      const k=/voo/i.test(seg)?'fly':/nata[çc][ãa]o/i.test(seg)?'swim':/escalada/i.test(seg)?'climb':/escava/i.test(seg)?'burrow':'walk';
      if(mov[k]) mov[k].base=v;
    }
  }
  if(block.nd && /^S\+?$/i.test(block.nd)) s.attributes.nd=block.nd.toUpperCase();   // ND S e S+ (dragões-reis)
  const items=[...r.items];
  const defLine=struct.find(l=>/^DEFESA/i.test(l)); if(defLine) parseResist(defLine,s,log);
  const atkLines=struct.filter(l=>/^(CORPO A CORPO|À DISTÂNCIA)/i.test(l)); if(!items.some(i=>i.type==='arma')) for(const l of atkLines) fallbackWeapons(l,s,r.parser,items);
  const notes=[];
  for(const p of P){
    if(p.kind==='ability'){
      const m=p.text.match(/^((?:[A-ZÀ-ÚÇ’'\-]{2,}\s+)+)(\([^)]*\))?\s*(.*)$/);
      if(m && !/^(PARCEIRO)/.test(m[1])) items.push(mkAbility(m[1],m[2],m[3]));
    } else if(p.kind==='magias'){
      const cd=p.text.match(/CD\s+(\d+)/); if(cd) s.attributes.cd=Number(cd[1]);
      s.detalhes.biography.value+=`<p>${p.text}</p>`;
    } else if(p.kind==='spell'){
      const {item,found}=mkSpell(p.text); items.push(item); if(!found) notes.push('magia fora do compêndio: '+item.name);
    }
  }
  for(let k=items.length-1;k>=0;k--){ if(/^(Perícias|Equipamento|Tesouro|Magias|Deslocamento|Defesa|Iniciativa|Pontos)/i.test(items[k].name)) items.splice(k,1); else if(items[k].type==='arma') items[k].name=items[k].name.charAt(0).toUpperCase()+items[k].name.slice(1); }
  { // limite de tesouros: texto narrativo que escapou do corte não deve virar itens
    const ts=items.filter(i=>i.type==='tesouro'); if(ts.length>3) for(const t of ts.slice(3)) items.splice(items.indexOf(t),1); }
  const tk=opts.token;
  const imgPath=(tk===null||tk===''||tk===undefined&&false)?'icons/svg/mystery-man.svg':(tk&&tk.includes('/'))?`modules/duelo-de-dragoes-t20/assets/${tk}.webp`:`modules/duelo-de-dragoes-t20/assets/aventura-${String(opts.adv).padStart(2,'0')}/tokens/${tk||slugN(block.name)}.webp`;
  const size=s.tracos.tamanho; const dim={min:0.5,peq:0.8,med:1,gra:2,eno:3,col:4}[size]||1;
  const tok=clone(TOKEN); tok.name=block.name; tok.texture={...(tok.texture||{}),src:imgPath}; tok.width=dim; tok.height=dim; tok.actorLink=false; tok.disposition=-1;
  const actor={_id:rid(),name:block.name,type:'npc',img:imgPath,system:s,items:items.map((i,k)=>({...i,sort:(k+1)*100000})),effects:[],folder:opts.folder||null,sort:0,flags:{},ownership:{default:0},prototypeToken:tok,_stats:{coreVersion:'14.370',systemId:'tormenta20',systemVersion:'1.6.7'}};
  return {actor,log,notes};
}
if(process.argv[2]){
  const blocks=JSON.parse(fs.readFileSync(process.argv[2],'utf8')); const out=[];
  for(const b of blocks){ const {actor,log,notes}=await buildActor(b,{adv:Number(process.argv[4]||11),token:b.token});
    const s=actor.system; const byType={}; for(const i of actor.items) byType[i.type]=(byType[i.type]||0)+1;
    console.log(`${b.name.padEnd(30)} ND ${String(s.attributes.nd).padEnd(3)} PV ${String(s.attributes.pv.max).padEnd(4)} PM ${String(s.attributes.pm.max).padEnd(3)} Def.base ${String(s.attributes.defesa.base).padEnd(3)} CD ${String(s.attributes.cd).padEnd(3)} walk ${s.attributes.movement.walk.base} fly ${s.attributes.movement.fly.base} | itens ${JSON.stringify(byType)} | falhas: ${log.join('; ')||'—'} ${notes.length?'| '+notes.join('; '):''}`);
    out.push(actor); }
  fs.writeFileSync(process.argv[3]||'actors11.json',JSON.stringify(out,null,1));
}
