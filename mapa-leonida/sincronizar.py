#!/usr/bin/env python3
"""Lê o progresso do GTA VI no Xbox e serve o mapa já atualizado. Somente leitura: nunca grava no seu save.

Caminho dos dados:
  Xbox -> nuvem do Xbox -> Save Garage (neste PC com Windows) -> dist/progresso.json -> mapa

Antes de usar: o Save Garage precisa estar aberto, e o app Xbox do Windows logado na conta do jogo.

Uso:  python sincronizar.py                 sincroniza a cada 60 min e abre http://127.0.0.1:8791
      python sincronizar.py --uma-vez       sincroniza uma vez e sai
      python sincronizar.py --rede          libera o mapa para o celular na mesma rede Wi-Fi
"""
import argparse
import json
import os
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, urlsplit

DIST = Path(__file__).resolve().parent / "dist"
PROGRESSO = DIST / "progresso.json"
GTA6 = "2035456122"          # identificador público do GTA VI na loja do Xbox
LIMITE = 32 * 1024 * 1024    # teto de resposta aceita, em bytes

# SEGURANÇA: lista fechada do que este script pode pedir ao Save Garage.
# upload, restore, putback e place gravam no save e ficam de fora de propósito.
ACOES_LEITURA = {"signin", "confirm", "download", "editor", "leave"}


class Falha(Exception):
    """Erro com mensagem pronta para mostrar."""


class SaveGarage:
    def __init__(self, porta):
        # Só fala com este computador, e ignora proxy do sistema
        self.base = f"http://127.0.0.1:{porta}"
        self.http = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def pedir(self, caminho, corpo=None):
        dados = None if corpo is None else json.dumps(corpo).encode()
        req = urllib.request.Request(self.base + caminho, data=dados,
                                     headers={"Content-Type": "application/json"})
        try:
            with self.http.open(req, timeout=60) as r:
                bruto = r.read(LIMITE + 1)
        except urllib.error.HTTPError as e:
            raise Falha(f"Save Garage recusou {urlsplit(caminho).path}: {e.read(300).decode('utf-8', 'replace')}")
        except OSError:
            raise Falha(f"Save Garage não respondeu em {self.base}. Abra o programa e tente de novo.")
        if len(bruto) > LIMITE:
            raise Falha("Resposta grande demais do Save Garage.")
        try:
            return json.loads(bruto)
        except ValueError:
            raise Falha("O Save Garage respondeu em um formato inesperado.")

    def acao(self, nome, corpo=None, espera=600):
        """Dispara uma tarefa e espera ela terminar."""
        if nome not in ACOES_LEITURA:
            raise Falha(f"Ação bloqueada, este script só lê: {nome}")
        antes = (self.pedir("/api/state").get("job") or {}).get("id") or 0
        self.pedir(f"/api/xbox-cloud/{nome}", corpo or {})
        fim = time.monotonic() + espera
        while time.monotonic() < fim:
            job = self.pedir("/api/state").get("job") or {}
            if (job.get("id") or 0) > antes and job.get("status") != "running":
                if job.get("status") == "error":
                    codigo = (job.get("error") or {}).get("code")
                    if codigo == "xbox_keys_missing":
                        raise Falha("Falta o arquivo de chaves. Abra um save do Xbox uma vez na tela do Save Garage.")
                    raise Falha(f"'{nome}' falhou no Save Garage: {codigo}")
                return
            time.sleep(1)
        raise Falha(f"'{nome}' passou de {espera} segundos.")


def sincronizar(sg):
    """Passo a passo de uma sincronização."""
    # 1. Não atropela edições que você esteja fazendo no Save Garage
    estado = sg.pedir("/api/state")
    if any(s.get("modified") for s in estado.get("slots") or []):
        raise Falha("Há edições abertas no Save Garage. Termine ou desfaça antes de sincronizar.")

    # 2. Conecta à conta do app Xbox (só na primeira vez) e baixa os saves da nuvem
    if not (estado.get("xboxCloud") or {}).get("connected"):
        sg.acao("signin")
        sg.acao("confirm", {"titleId": GTA6})
    sg.acao("download")

    # 3. Abre os saves para leitura e escolhe o mais recente (manual ou automático)
    sg.acao("editor", {"fetchKeys": False})
    try:
        slots = [s for s in sg.pedir("/api/state").get("slots") or [] if s.get("file")]
        if not slots:
            raise Falha("Nenhum save de história encontrado na nuvem.")
        atual = max(slots, key=lambda s: s.get("savedAt") or "")

        # 4. Exporta o progresso, sem nome de conta nem caminho de arquivo
        doc = sg.pedir("/api/progress-export?format=json&file=" + quote(atual["file"], safe=""))
    finally:
        sg.acao("leave")
    if doc.get("format") != "save-garage-progress" or doc.get("version") != 1:
        raise Falha("Formato de progresso desconhecido. O Save Garage pode ter mudado de versão.")
    doc["savedAt"] = atual.get("savedAt")

    # 5. Grava em arquivo temporário e troca, para o mapa nunca ler um arquivo pela metade
    DIST.mkdir(exist_ok=True)
    temporario = PROGRESSO.with_suffix(".tmp")
    temporario.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    os.replace(temporario, PROGRESSO)
    return (doc.get("overall") or {}).get("percent")


class Servidor(BaseHTTPRequestHandler):
    # SEGURANÇA: só estes endereços existem. Nada é montado a partir do que o navegador pede.
    ROTAS = {"/": (DIST / "index.html", "text/html; charset=utf-8"),
             "/progresso.json": (PROGRESSO, "application/json; charset=utf-8")}

    def do_GET(self):
        rota = self.ROTAS.get(urlsplit(self.path).path)
        if not rota or not rota[0].is_file():
            self.send_error(404)
            return
        dados = rota[0].read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", rota[1])
        self.send_header("Content-Length", str(len(dados)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.end_headers()
        self.wfile.write(dados)

    def log_message(self, *_):
        pass


def main():
    p = argparse.ArgumentParser(description="Sincroniza o mapa com o save do Xbox (somente leitura).")
    p.add_argument("--uma-vez", action="store_true")
    p.add_argument("--rede", action="store_true", help="aceita acesso de outros aparelhos da rede local")
    p.add_argument("--minutos", type=int, default=60, help="intervalo entre sincronizações (mínimo 15)")
    p.add_argument("--porta", type=int, default=8791)
    p.add_argument("--porta-save-garage", type=int, default=7283)
    a = p.parse_args()
    sg = SaveGarage(a.porta_save_garage)

    def rodar():
        try:
            print(time.strftime("%H:%M"), "Sincronizado. Total no jogo:", sincronizar(sg), "%", flush=True)
            return True
        except Falha as e:
            print(time.strftime("%H:%M"), "Não sincronizou:", e, flush=True)
            return False

    if a.uma_vez:
        raise SystemExit(0 if rodar() else 1)

    # O servidor fica em segundo plano; a sincronização repete no intervalo escolhido
    endereco = "0.0.0.0" if a.rede else "127.0.0.1"
    servidor = ThreadingHTTPServer((endereco, a.porta), Servidor)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    print(f"Mapa em http://127.0.0.1:{a.porta}  (Ctrl+C para sair)", flush=True)
    if a.rede:
        print(f"No celular: http://IP-DESTE-PC:{a.porta}  Qualquer aparelho da sua rede consegue abrir.", flush=True)
    try:
        while True:
            rodar()
            time.sleep(max(15, a.minutos) * 60)
    except KeyboardInterrupt:
        servidor.shutdown()


if __name__ == "__main__":
    main()
