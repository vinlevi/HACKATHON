"""Ponte entre o front (Tkinter) e o back end.
AJUSTE AQUI as rotas para ficarem iguais às do seu amigo.
"""
import json
import time
import urllib.request

BASE_URL = "http://127.0.0.1:8000"       # endereço do back end
ROTA_INICIAR = "/gravacao/iniciar"        # POST: começa a gravar o áudio
ROTA_PARAR = "/gravacao/parar"            # POST: para, transcreve e devolve o texto
CHAVE_TEXTO = "texto"                     # nome do campo com a transcrição no JSON

MODO_DEMO = False   # True = simula o back end (para testar só o front)


def _post(rota, dados=None, timeout=300):
    req = urllib.request.Request(
        BASE_URL + rota,
        data=json.dumps(dados or {}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def iniciar_gravacao():
    if MODO_DEMO:
        time.sleep(0.5)
        return
    _post(ROTA_INICIAR, timeout=15)


def parar_e_transcrever():
    if MODO_DEMO:
        time.sleep(2)
        return ("Paciente relata dor de cabeça há 3 dias, pulsátil, pior pela manhã, "
                "sem febre. Nega trauma. Alergia a dipirona.")
    return _post(ROTA_PARAR)[CHAVE_TEXTO]


# --- Se o back end for só um arquivo Python (sem servidor), use assim: ---
# import backend
# def iniciar_gravacao():       backend.iniciar_gravacao()
# def parar_e_transcrever():    return backend.parar_e_transcrever()
