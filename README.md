# A Libertação de Valkaria (Tormenta20) para Foundry VTT

Material de apoio da campanha para Foundry v14 com o sistema Tormenta20 1.6.7. Não contém o texto da aventura: é preciso ter o livro.

> [!IMPORTANT]
> **Projeto de fã, sem fins lucrativos e sem vínculo com a editora.**
> Tormenta 20 é propriedade da [Jambô Editora](https://jamboeditora.com.br/).
> Este módulo não substitui as revistas — seja um apoiador em https://site.jamboeditora.com.br/dragao-brasil/.
>
> **Caso solicitado pela editora esse módulo será tirado do ar imediatamente!**

## Instalação

Em **Add-on Modules → Install Module**, cole no campo **Manifest URL**:

```
https://github.com/keitan-lend/libertacao-de-valkaria-t20/releases/latest/download/module.json
```

## Conteúdo (versão 0.3.0)

| Compêndio | Conteúdo |
|---|---|
| Valkaria: Desafios | os 20 desafios: fichas, cena da masmorra e handouts |
| Valkaria: Recompensas | distinções, origem, Escolhido dos Deuses e prêmios |

## Publicar uma versão

```
git tag v0.3.0
git push --tags
```

O GitHub Actions compila os compêndios e cria a release com `module.json` e `module.zip`.

## Efeitos

As fichas das criaturas já trazem os bônus permanentes. Os situacionais (fúria, ataque furtivo etc.) vêm desativados na ficha ou como opção na rolagem.
