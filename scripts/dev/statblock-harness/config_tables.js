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