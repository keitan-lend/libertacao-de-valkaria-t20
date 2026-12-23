"""Efeitos das habilidades de criaturas. Bônus permanentes já vêm somados na ficha do livro, por isso só há
efeitos situacionais: 'liga' (desativado na ficha, o mestre liga) e 'uso' (marcado na rolagem)."""
A, D, P = 'system.modificadores.ataque.geral', 'system.modificadores.dano.geral', 'system.modificadores.pericias.geral'
DEF = 'system.attributes.defesa.bonus'
per = lambda k: f'system.pericias.{k}.bonus'
furia = lambda v=2: ('liga', 'Em fúria', [(A, v), (D, v)])
medo = [('liga', 'Alvo abalado: +2 no ataque', [(A, 2)]), ('liga', 'Alvo apavorado: +5 no ataque', [(A, 5)])]

EFEITOS = {
 'Armadura de Allihanna': [('liga', 'Pele de casca: Defesa +2', [(DEF, 2)])],
 'Covarde Demais…': [('liga', 'Sozinho', [(A, -5), (P, -5), (per('inti'), -5), (per('vont'), -5)])],
 'Saborear o Medo': medo,
 'Disparo Canalha': [('uso', 'Disparo Canalha +1d6', [('dano', '1d6')])],
 '…e Bastante Mortal': [furia()],
 'Ataque Furtivo': [('uso', 'Ataque Furtivo +1d6', [('dano', '1d6')])],
 'Feroz': [('liga', 'Feroz (após sofrer dano)', [(A, 2), (D, 2)])],
 'Fúria': [furia()], 'Fúria Divina': [furia()],
 'Expurgo dos Elfos': [('uso', 'Contra elfos: margem +1', [('criticoM', -1)])],
 'Marcar Inimigo': [('uso', 'Inimigo marcado +1d4', [('dano', '1d4')]), ('uso', 'Goblinoide marcado +1d8', [('dano', '1d8')])],
 'Investida Pesada': [('uso', 'Investida: +2 ataque, +4d6 dano', [('ataque', 2), ('dano', '4d6')])],
 'Dilacerar': [('uso', 'Dilacerar +2d4', [('dano', '2d4')])],
 'Forma de Morcego': [('liga', 'Forma de morcego', [(per('furt'), 5), ('system.attributes.movement.fly.base', 12)])],
 'Sem Honra': [('uso', 'Alvo vulnerável: +2 ataque e dano', [('ataque', 2), ('dano', '2')])],
 'Medo de Altura': [('liga', 'Abalado (perto de queda)', [(P, -2)])],
 'Fúria Primeva': [furia(5)],
 'Bloqueio dos Dois Céus': [('liga', 'Acertou dois ataques: Defesa +5', [(DEF, 5)])],
 'Emboscar': [],
 'Marca da Presa': [('uso', 'Presa marcada +1d12', [('dano', '1d12')]), ('uso', 'Sereia marcada +2d12', [('dano', '2d12')])],
 'Fúria dos Mares': [('liga', 'Em fúria: +4 no ataque', [(A, 4)])],
 'Esmiuçar a Alma': [('liga', 'Contra criatura abalada: perícias +2', [(P, 2)])],
 'Armas Abençoadas': [('uso', 'Contra malignos +2d8', [('dano', '2d8')])],
 'Investida Implacável': [('uso', 'Investida +6d8', [('dano', '6d8')])],
 'Fúria Incessante': [('liga', 'Fúria (1ª vez)', [(A, 5), (D, 5)]), ('liga', 'Fúria (2ª vez)', [(A, 5), (D, 5)]),
                      ('liga', 'Fúria (3ª vez)', [(A, 5), (D, 5)])],
 'Postura Pétrea': [('liga', 'Parado: RD +10', [('system.tracos.resistencias.dano.bonus', 10)])],
 'Empurrão': [('liga', 'Após empurrar: Defesa -5', [(DEF, -5)])],
 'Amor Ensandecido': [('liga', 'Frenesi: Vontade -10', [(per('vont'), -10)])],
}
POR_CRIATURA = {('Dragão Feral Venerável', 'Dilacerar'): [('uso', 'Dilacerar +4d12+20', [('dano', '4d12+20')])]}

def de(criatura, habilidade, pm):
    res = []
    for k, (modo, nome, mud) in enumerate(POR_CRIATURA.get((criatura, habilidade), EFEITOS.get(habilidade, []))):
        uso = modo == 'uso'
        res.append({"_id": f'ef{k}', "name": nome, "img": "systems/tormenta20/icons/poderes/combate.webp", "type": "base",
            "transfer": not uso, "disabled": True, "origin": None, "tint": "#ffffff", "statuses": [], "sort": 0, "flags": {},
            "description": "", "duration": {"value": None, "units": "seconds", "expiry": None, "expired": False},
            "system": {"changes": [{"key": c, "value": v, "type": "add", "priority": None, "phase": "initial"} for c, v in mud],
                       "targets": [], "status": None, "onuse": uso,
                       "abilityUse": {"description": "", "automatic": False, "aumenta": False, "custo": pm if uso and pm else None,
                                      "names": [], "types": []},
                       "aura": {"isAura": False, "range": 0}, "identifier": "", "upgrade": {"type": None, "itemType": []}}})
    return res
