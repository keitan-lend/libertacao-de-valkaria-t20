# A Libertação de Valkaria (Tormenta20) para Foundry VTT

Material de apoio da campanha para Foundry v14 com o sistema Tormenta20 1.6.7. Não contém o texto da aventura: é preciso ter o livro.

## Instalação

Em **Add-on Modules → Install Module**, cole no campo **Manifest URL**:

```
https://github.com/keitan-lend/libertacao-de-valkaria-t20/releases/latest/download/module.json
```

## Conteúdo (versão 0.2.0)

| Compêndio | Conteúdo |
|---|---|
| Valkaria: Desafios | Allihanna, Ragnar e Glórienn: fichas, cena da masmorra e handouts |
| Valkaria: Recompensas | distinções, origem, Escolhido dos Deuses e prêmios |

## Publicar uma versão

```
git tag v0.2.0
git push --tags
```

O GitHub Actions compila os compêndios e cria a release com `module.json` e `module.zip`.
