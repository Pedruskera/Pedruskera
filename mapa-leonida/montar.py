#!/usr/bin/env python3
"""Monta o app em um único HTML (dist/index.html).

Uso:  python montar.py CAMINHO_DO_SAVE_GARAGE

O caminho é uma cópia do repositório https://github.com/NotHGM/save-garage, de onde saem:
  - ui/map/places.json e places-vehicles.json: pontos do GTAVIMap, por jeanropke
  - ui/map/leonida.json e land.webp: limites e imagem do mapa
"""
import base64
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent


def carregar_pontos(pasta):
    """Passo 1: une os dois arquivos em {categoria: {p, id, t, h}}, só com os campos que o app usa."""
    pontos = {}
    for nome in ("places.json", "places-vehicles.json"):
        dados = json.loads((pasta / nome).read_text(encoding="utf-8"))
        for categoria, bruto in dados["pts"].items():
            # Falha cedo se o formato mudar: 3 números (x, y, z) para cada id
            if len(bruto["p"]) != 3 * len(bruto["id"]):
                raise SystemExit(f"Formato inesperado na categoria {categoria}")
            pontos[categoria] = {
                "p": bruto["p"], "id": bruto["id"],
                "t": bruto.get("t", {}), "h": bruto.get("h", {}), "s": bruto.get("s", {}),
            }
    return pontos


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    pasta = Path(sys.argv[1]) / "ui" / "map"

    # Passo 2: categorias, grupos e limites geográficos da imagem do mapa
    lugares = json.loads((pasta / "places.json").read_text(encoding="utf-8"))
    terra = json.loads((pasta / "leonida.json").read_text(encoding="utf-8"))["land"]
    dados = {
        "grupos": [{"id": g["id"], "cats": g["cats"]} for g in lugares["groups"]],
        "cats": {c["id"]: {"nome": c["name"], "cor": c.get("color", "#8fd0ff"),
                           "coleta": bool(c.get("collect"))} for c in lugares["cats"]},
        "pts": carregar_pontos(pasta),
        "limites": {k: terra[k] for k in ("xMin", "xMax", "yMin", "yMax")},
        "base": lugares["source"]["fetched"],
    }

    # Passo 3: "<" vira \u003c para nenhum texto dos dados conseguir fechar a tag <script> (XSS)
    texto = json.dumps(dados, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    imagem = base64.b64encode((pasta / "land.webp").read_bytes()).decode("ascii")

    # Passo 4: grava o HTML final
    html = (AQUI / "app.template.html").read_text(encoding="utf-8")
    html = html.replace("/*__DADOS__*/null", texto).replace("__IMAGEM__", imagem)
    saida = AQUI / "dist" / "index.html"
    saida.parent.mkdir(exist_ok=True)
    saida.write_text(html, encoding="utf-8")
    total = sum(len(c["id"]) for c in dados["pts"].values())
    print(f"{saida}: {total} pontos em {len(dados['pts'])} categorias, {saida.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
