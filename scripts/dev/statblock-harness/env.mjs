
import fs from 'node:fs'; import path from 'node:path';
const SYS=process.env.T20_SYS||"/tmp/t20sys/Tormenta20-v1.6.7";
const lang=JSON.parse(fs.readFileSync(SYS+'/lang/pt-BR.json','utf8'));
const loc=(k)=>{ if(typeof k!=='string'||!k.startsWith('T20.')) return k; let o=lang; for(const p of k.split('.')) o=o?.[p]; return typeof o==='string'?o:k; };
const clone=(o)=>JSON.parse(JSON.stringify(o));
String.prototype.capitalize=function(){ return this.length? this.charAt(0).toUpperCase()+this.slice(1):''; };
String.prototype.titleCase=function(){ return this.toLowerCase().replace(/(^|\s)\S/g,(c)=>c.toUpperCase()); };
String.prototype.slugify=function(){ return this.normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9\s$*_+~.()'"!\-:@]/g,'').trim().replace(/\s+/g,'-'); };
Number.isNumeric=(n)=>{ if(n instanceof Array) return false; if(typeof n==='string' && n.trim()==='') return false; return !isNaN(Number(n)) && isFinite(n); };
Math.clamp=(v,a,b)=>Math.min(Math.max(v,a),b);
const T20={};
T20.creatureTypes = {
	ani: "T20.CreatureBeast",
	con: "T20.CreatureConstruct",
	esp: "T20.CreatureSpirit",
	hum: "T20.CreatureHumanoid",
	mon: "T20.CreatureMonstrosity",
	mor: "T20.CreatureUndead"
};
T20.creatureRoles = {
	solo: "T20.FoeRoleSolo",
	lackey: "T20.FoeRoleLackey",
	special: "T20.FoeRoleSpecial"
};
T20.actorSizes = {
	min: "T20.SizeTiny",
	peq: "T20.SizeSmall",
	med: "T20.SizeMedium",
	gra: "T20.SizeLarge",
	eno: "T20.SizeHuge",
	col: "T20.SizeGargantuan"
};
T20.pericias = {
	acro: { abl: "des", systems: ["core"], armorPenalty: true, label: "T20.SkillAcro" },
	ades: { abl: "car", systems: ["core"], trainedOnly: true, label: "T20.SkillAdes" },
	atle: { abl: "for", systems: ["core"], label: "T20.SkillAtle" },
	atua: { abl: "car", systems: ["core"], trainedOnly: true, label: "T20.SkillAtua" },
	cava: { abl: "des", systems: ["core"], label: "T20.SkillCava" },
	conh: { abl: "int", systems: ["core"], trainedOnly: true, label: "T20.SkillConh" },
	cura: { abl: "sab", systems: ["core"], label: "T20.SkillCura" },
	dipl: { abl: "car", systems: ["core"], label: "T20.SkillDipl" },
	enga: { abl: "car", systems: ["core"], label: "T20.SkillEnga" },
	fort: { abl: "con", systems: ["core"], label: "T20.SkillFort" },
	furt: { abl: "des", systems: ["core"], armorPenalty: true, sizeMod: true, label: "T20.SkillFurt" },
	guer: { abl: "int", systems: ["core"], trainedOnly: true, label: "T20.SkillGuer" },
	inic: { abl: "des", systems: ["core"], label: "T20.SkillInic" },
	inti: { abl: "car", systems: ["core"], label: "T20.SkillInti" },
	intu: { abl: "sab", systems: ["core"], label: "T20.SkillIntu" },
	inve: { abl: "int", systems: ["core"], label: "T20.SkillInve" },
	joga: { abl: "car", systems: ["core"], trainedOnly: true, label: "T20.SkillJoga" },
	ladi: { abl: "des", systems: ["core"], trainedOnly: true, armorPenalty: true, label: "T20.SkillLadi" },
	luta: { abl: "for", systems: ["core"], label: "T20.SkillLuta" },
	mist: { abl: "int", systems: ["core"], trainedOnly: true, label: "T20.SkillMist" },
	nobr: { abl: "int", systems: ["core"], trainedOnly: true, label: "T20.SkillNobr" },
	perc: { abl: "sab", systems: ["core"], label: "T20.SkillPerc" },
	pilo: { abl: "des", systems: ["core"], trainedOnly: true, label: "T20.SkillPilo" },
	pont: { abl: "des", systems: ["core"], label: "T20.SkillPont" },
	refl: { abl: "des", systems: ["core"], label: "T20.SkillRefl" },
	reli: { abl: "sab", systems: ["core"], trainedOnly: true, label: "T20.SkillReli" },
	sobr: { abl: "sab", systems: ["core"], label: "T20.SkillSobr" },
	vont: { abl: "sab", systems: ["core"], label: "T20.SkillVont" },

	// Ofícios
	alfa: { abl: "int", systems: ["core"], trainedOnly: true, crafting: true, label: "T20.SkillAlfa" },
	alqu: { abl: "int", systems: ["core"], trainedOnly: true, crafting: true, label: "T20.SkillAlqu" },
	arme: { abl: "int", systems: ["core"], trainedOnly: true, crafting: true, label: "T20.SkillArme" },
	arte: { abl: "int", systems: ["core"], trainedOnly: true, crafting: true, label: "T20.SkillArte" },
	cozi: { abl: "int", systems: ["core"], trainedOnly: true, crafting: true, label: "T20.SkillCozi" },
	enge: { abl: "int", systems: ["core"], armorPenalty: true, trainedOnly: true, crafting: true, label: "T20.SkillEnge" }
};
T20.damageTypes = {
	dano: "T20.Damage",
	perda: "T20.DamageLoss",
	acido: "T20.DamageAcid",
	corte: "T20.DamageSlashing",
	eletricidade: "T20.DamageLightning",
	essencia: "T20.DamageForce",
	fogo: "T20.DamageFire",
	frio: "T20.DamageCold",
	impacto: "T20.DamageBludgeoning",
	luz: "T20.DamageRadiant",
	psiquico: "T20.DamagePsychic",
	perfuracao: "T20.DamagePiercing",
	trevas: "T20.DamageNecrotic"
};
T20.effectTypes = {
	arcano: "T20.EffectTypeArcane",
	atordoamento: "T20.EffectTypeStun",
	cansaco: "T20.EffectTypeWeariness",
	climatico: "T20.EffectTypeClimatic",
	cura: "T20.EffectTypeHealing",
	dano: "T20.EffectTypeDamage",
	divino: "T20.EffectTypeHoly",
	luz: "T20.EffectTypeLight",
	magico: "T20.EffectTypeMagic",
	medo: "T20.EffectTypeFear",
	mental: "T20.EffectTypeMental",
	metabolismo: "T20.EffectTypeMetabolism",
	metamorfose: "T20.EffectTypePolymorph",
	movimento: "T20.EffectTypeMovement",
	sentidos: "T20.EffectTypeSenses",
	trevas: "T20.EffectTypeDarkness",
	veneno: "T20.EffectTypePoison"
};
T20.sizeModifiers = {min:5,peq:2,med:0,gra:-2,eno:-5,col:-10};

T20.senses = {
	penumbra: "T20.SenseDimVision",
	escuro: "T20.SenseDarkVision",
	cegas: "T20.SenseBlindSight",
	faro: "T20.SenseScent"
};
T20.timePeriods = {
	inst: "T20.TimeInst",
	scene: "T20.TimeScene",
	turn: "T20.TimeTurn",
	round: "T20.TimeRound",
	sust: "T20.TimeSust",
	minute: "T20.TimeMinute",
	hour: "T20.TimeHour",
	day: "T20.TimeDay",
	month: "T20.TimeMonth",
	year: "T20.TimeYear",
	perm: "T20.TimePerm",
	special: "T20.Special"
};
T20.abilityActivationTypes = {
	// none: "T20.None",
	passive: "T20.ActionPassive",
	action: "T20.ActionNormal",
	move: "T20.ActionMove",
	full: "T20.ActionFull",
	reaction: "T20.ActionReaction",
	free: "T20.ActionFree",
	minute: T20.timePeriods.minute,
	hour: T20.timePeriods.hour,
	day: T20.timePeriods.day,
	special: T20.timePeriods.special
};
function localize(o){ for(const k of Object.keys(o)){ const v=o[k]; if(typeof v==='string') o[k]=loc(v); else if(v&&typeof v==='object') localize(v); } }
for(const t of ['creatureTypes','creatureRoles','actorSizes','effectTypes','damageTypes','senses','abilityActivationTypes']) localize(T20[t]);
for(const k of Object.keys(T20.pericias)) T20.pericias[k].label=loc(T20.pericias[k].label);
const cond={"envenenado": "Envenenado", "abalado": "Abalado", "vulneravel": "Vulnerável", "fascinado": "Fascinado", "exausto": "Exausto", "imovel": "Imóvel", "confuso": "Confuso", "enfeiticado": "Enfeitiçado", "apavorado": "Apavorado", "surdo": "Surdo", "alquebrado": "Alquebrado", "sustentando": "Sustentando", "ofuscado": "Ofuscado", "enjoado": "Enjoado", "atordoado": "Atordoado", "invisivel": "Invisível", "sangrando": "Sangrando", "paralisado": "Paralisado", "agarrado": "Agarrado", "enredado": "Enredado", "indefeso": "Indefeso", "doente": "Doente", "surpreendido": "Surpreendido", "petrificado": "Petrificado", "lento": "Lento", "esmorecido": "Esmorecido", "emchamas": "Em Chamas", "sobrecarregado": "Sobrecarregado", "fraco": "Fraco", "frustrado": "Frustrado", "inconsciente": "Inconsciente", "morto": "Morto", "fatigado": "Fatigado", "desprevenido": "Desprevenido", "debilitado": "Debilitado", "caido": "Caído", "cego": "Cego", "pasmo": "Pasmo"};
Object.defineProperty(T20,'conditionTypes',{get:()=>({...T20.effectTypes,...cond})});
function despluralizar(palavra, pulaUS = true) {
	if (palavra.endsWith("ões") || palavra.endsWith("ães")) {
		return `${palavra.slice(0, -3)}ão`;
	} else if (palavra.endsWith("is") && palavra.length > 3) {
		return `${palavra.slice(0, -2)}l`;
	} else if (palavra.endsWith("res")) {
		return palavra.slice(0, -2);
	} else if (palavra.endsWith("ses")) {
		return palavra.slice(0, -2);
	} else if (palavra.endsWith("s") && (!pulaUS || !palavra.endsWith("us"))) {
		return palavra.slice(0, -1);
	}
	return palavra;
}

function wordToNumber(str) {
	return (
		{
			zero: 0,
			um: 1,
			uma: 1,
			dois: 2,
			duas: 2,
			três: 3,
			quatro: 4,
			cinco: 5,
			seis: 6,
			sete: 7,
			oito: 8,
			nove: 9,
			dez: 10
		}[str.toLowerCase()] ?? 1
	);
}

// índices de compêndio
function walk(d,acc=[]){ for(const f of fs.readdirSync(d,{withFileTypes:true})){ const p=path.join(d,f.name); if(f.isDirectory()) walk(p,acc); else if(f.name.endsWith('.json')) acc.push(p); } return acc; }
function index(pack){ const out=[]; for(const f of walk(SYS+'/src/packs/'+pack)){ let d; try{d=JSON.parse(fs.readFileSync(f,'utf8'));}catch(e){continue;} if(d&&d.type&&d.system&&d._id) out.push({...d,uuid:`Compendium.tormenta20.${pack}.Item.${d._id}`}); } return out; }
const PACKS={}; for(const p of ['equipamentos','equipamentos-magicos','magias','poderes','habilidades-de-criaturas']) PACKS[p]=index(p);
globalThis.CONFIG={T20}; globalThis.T20=T20;
globalThis.foundry={utils:{invertObject:(o)=>Object.fromEntries(Object.entries(o).map(([k,v])=>[v,k])),mergeObject:(a,b)=>Object.assign(a,b),deepClone:clone}};
globalThis.game={i18n:{localize:loc,translations:lang},packs:{get:(n)=>({getIndex:async()=>PACKS[n]})},items:{filter:()=>[],fromCompendium:(x)=>{const c=clone(x); delete c._id; delete c.uuid; return c;}},tormenta20:{utils:{wordToNumber,despluralizar}}};
class ItemT20{ constructor(d){this.d=d;} toObject(){
  const all=Object.values(PACKS).flat(); const t=this.d.type;
  let tpl=(t==='arma'?all.find(i=>i.type==='arma'&&i.name==='Adaga'):null)||all.find(i=>i.type===t)||{system:{}};
  const o=clone(tpl); delete o.uuid; delete o._id; o.effects=[]; o.flags=o.flags||{};
  o.system=o.system||{}; o.system.description={value:'',unidentified:''};
  return {...o,...this.d,_id:'tmp'}; } }
globalThis.tormenta20={documents:{ItemT20}};
globalThis.ActiveEffect=class{constructor(d,o){Object.assign(this,d);} toObject(){return {...this};} };
globalThis.FormApplication=class{constructor(o={}){this.object=o;} static get defaultOptions(){return {};} render(){} };
export {PACKS,T20,clone};
