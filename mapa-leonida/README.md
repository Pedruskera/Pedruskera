# Mapa de Leonida

Mapa pessoal do GTA VI com 16.418 pontos, que marca sozinho o que já foi feito a partir do save do Xbox.

## Usar

1. No PC com Windows, instale o Python 3 e o [Save Garage](https://github.com/NotHGM/save-garage/releases/latest) (versão web-based, porta 7283).
2. Entre no app Xbox do Windows com a conta do jogo.
3. No Xbox, salve, feche o GTA VI e espere sincronizar com a nuvem.
4. No Save Garage, escolha Xbox Series X|S, baixe os saves e abra um deles uma vez. Ele pede o arquivo de chaves nesse passo.
5. Com o Save Garage aberto, rode `python sincronizar.py` e abra `http://127.0.0.1:8791`.

Para abrir no celular, na mesma rede Wi-Fi: `python sincronizar.py --rede`.

Sem o sincronizador, dá para abrir `dist/index.html` direto e importar o JSON de Completion, Export progress.

## O que é automático

| Dado | Como atualiza |
|---|---|
| Percentual total e checklist dos 100% | Automático |
| Saltos, voos sob pontes, voos de faca, cestas e dobrões | Automático, ponto a ponto |
| WAiNK, cartas, revistas, relógios, submarinas, meteoritos | Só o total; os pontos são marcados à mão |
| Flamingos e demais pontos | À mão |

## Segurança

- O sincronizador só lê: as ações que gravam no save estão fora da lista permitida no código.
- Nenhuma senha ou token passa por este projeto. O login fica no app Xbox.
- O servidor atende só este computador, e entrega dois arquivos fixos. `--rede` libera para a rede local, sem senha.
- O Save Garage usa um acesso que a Microsoft não oferece oficialmente e pode parar de funcionar.

## Montar de novo

    git clone --depth 1 https://github.com/NotHGM/save-garage
    python montar.py save-garage

## Créditos

- Map data: [GTAVIMap by jeanropke](https://jeanropke.github.io/GTAVIMap/). Dados reutilizáveis, respeitados os direitos dos donos do jogo.
- Imagem do mapa: Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage), GPL-3.0.
- Projeto de fã, sem vínculo com a Rockstar Games ou a Take-Two Interactive.
