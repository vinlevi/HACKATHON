"""API do AnFast: recebe o áudio da consulta e devolve a transcrição, o relatório SOAP e o PDF.

Reaproveita o que já existe: transcricao.py (Whisper) e relatorio.py (relatório + PDF).

Rodar:   python -m uvicorn api:app --host 0.0.0.0 --port 8000
Docs:    http://localhost:8000/docs   (tela interativa para testar sem o site)
"""
import os
import re
import shutil
import tempfile
import threading
import time
import uuid
import wave
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from fastapi import Body, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from relatorio import CONSULTA_EXEMPLO, REPORTLAB_OK, gerar_relatorio
from relatorio import _gerar_pdf as gerar_pdf
from transcricao import obter_modelo, transcrever_audio

# ---------------------------------------------------------------------------
# Configuração (ajuste aqui)
# ---------------------------------------------------------------------------
TAMANHO_MAX_MB = 15           # tamanho máximo do áudio enviado
DURACAO_MAX_S = 180           # duração máxima (só é conferida em arquivos WAV)
LIMITE_POR_HORA = 5           # consultas por visitante por hora
LIMITE_DIARIO = 200           # consultas no total por dia (protege o gasto com a API)
VALIDADE_PDF_MIN = 60         # depois disso o PDF é apagado do servidor
EXTENSOES = {".wav", ".webm", ".ogg", ".mp3", ".m4a", ".mp4"}

# Quais sites podem chamar a API. "*" libera todos (ok para o hackathon).
ORIGENS = [o.strip() for o in os.getenv("ANFAST_ORIGENS", "*").split(",")]

PASTA_PDFS = Path(tempfile.gettempdir()) / "anfast_pdfs"
PASTA_SITE = Path("site")     # se existir, o site é servido junto com a API (um link só)

# ---------------------------------------------------------------------------
# Relatório de exemplo (botão "Testar com consulta de exemplo": não usa Whisper nem a API paga)
# ---------------------------------------------------------------------------
EXEMPLO_RELATORIO = {
    "paciente": "Paciente de exemplo",
    "subjetivo": [
        "Queixa: muita dor de garganta e um pouco de febre.",
        "Início na quarta-feira.",
        "Febre medida em casa ontem à noite: 38 °C.",
        "Um pouco de coriza.",
        "Nega tosse e falta de ar.",
        "Medicamentos em uso: losartana 50 mg pela manhã, por causa da pressão.",
        "Tomou dipirona ontem.",
        "Alergia: penicilina (coceira pelo corpo todo).",
    ],
    "objetivo": [
        "Garganta bem vermelha.",
        "Amígdalas inchadas, sem placas.",
        "Temperatura: 37,8 °C.",
        "Pressão arterial: 120x80 mmHg.",
    ],
    "avaliacao": ["Hipótese: faringite viral."],
    "plano": [
        "Sem antibiótico no momento.",
        "Dipirona 500 mg de 6 em 6 horas, se dor ou febre.",
        "Beber bastante líquido e descansar.",
        "Retornar se a febre passar de 3 dias ou piorar.",
    ],
}

# ---------------------------------------------------------------------------
# Estado interno
# ---------------------------------------------------------------------------
_trava_whisper = threading.Lock()   # o Whisper atende uma consulta por vez (os outros esperam na fila)
_trava_limites = threading.Lock()
_acessos = {}                       # ip -> horários das últimas consultas
_contagem_dia = {"dia": None, "n": 0}


@asynccontextmanager
async def ciclo_de_vida(app):
    obter_modelo()   # carrega o Whisper ao ligar o servidor, para a 1ª consulta não esperar
    yield

app = FastAPI(title="AnFast API", lifespan=ciclo_de_vida)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ORIGENS,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Funções auxiliares
# ---------------------------------------------------------------------------
def _ip(request):
    encaminhado = request.headers.get("x-forwarded-for")
    if encaminhado:
        return encaminhado.split(",")[0].strip()
    return request.client.host if request.client else "desconhecido"


def _verificar_limites(ip):
    """Trava de custo: limite por visitante (por hora) e limite total (por dia)."""
    agora = time.time()
    hoje = datetime.now().date()

    with _trava_limites:
        if _contagem_dia["dia"] != hoje:
            _contagem_dia["dia"] = hoje
            _contagem_dia["n"] = 0

        if _contagem_dia["n"] >= LIMITE_DIARIO:
            raise HTTPException(
                429,
                "O limite diário de consultas do protótipo foi atingido. "
                "Use o botão de consulta de exemplo.",
            )

        recentes = [t for t in _acessos.get(ip, []) if agora - t < 3600]
        if len(recentes) >= LIMITE_POR_HORA:
            raise HTTPException(
                429,
                f"Limite de {LIMITE_POR_HORA} consultas por hora atingido. "
                "Tente mais tarde ou use a consulta de exemplo.",
            )

        recentes.append(agora)
        _acessos[ip] = recentes
        _contagem_dia["n"] += 1

def _duracao_wav(caminho):
    try:
        with wave.open(str(caminho), "rb") as wf:
            return wf.getnframes() / wf.getframerate()
    except (wave.Error, EOFError, ZeroDivisionError):
        return None


def _limpar_pdfs_antigos():
    limite = time.time() - VALIDADE_PDF_MIN * 60
    for arquivo in PASTA_PDFS.glob("*.pdf"):
        try:
            if arquivo.stat().st_mtime < limite:
                arquivo.unlink()
        except OSError:
            pass

def _salvar_pdf(relatorio_dict, agora=None):
    """Gera o PDF numa pasta temporária e devolve o id para baixar depois."""
    if not REPORTLAB_OK:
        raise HTTPException(500, "O servidor não tem a biblioteca reportlab instalada.")
    PASTA_PDFS.mkdir(exist_ok=True)
    _limpar_pdfs_antigos()
    id_pdf = uuid.uuid4().hex
    gerar_pdf(relatorio_dict, PASTA_PDFS / f"{id_pdf}.pdf", None, agora)
    return id_pdf

def _resposta(id_pdf, transcricao, relatorio_dict, exemplo=False):
    return {
        "id": id_pdf,
        "exemplo": exemplo,
        "gerado_em": datetime.now().isoformat(timespec="seconds"),
        "transcricao": transcricao,      # {"texto": "...", "segmentos": [{"inicio", "fim", "texto"}]}
        "relatorio": relatorio_dict,     # {"paciente", "subjetivo", "objetivo", "avaliacao", "plano"}
        "pdf_url": f"/pdf/{id_pdf}",
    }


# ---------------------------------------------------------------------------
# Rotas
# ---------------------------------------------------------------------------
@app.get("/saude")
def saude():
    """Confere se o servidor está de pé e configurado (não mostra a chave)."""
    return {
        "status": "ok",
        "chave_api_definida": bool(os.getenv("ANTHROPIC_API_KEY")),
        "pdf_disponivel": REPORTLAB_OK,
    }


@app.get("/exemplo")
def exemplo():
    """Relatório de exemplo, sem gastar API. Serve para o botão 'Testar com consulta de exemplo'."""
    id_pdf = _salvar_pdf(EXEMPLO_RELATORIO)
    transcricao = {"texto": CONSULTA_EXEMPLO, "segmentos": []}
    return _resposta(id_pdf, transcricao, EXEMPLO_RELATORIO, exemplo=True)


@app.post("/consulta")
def consulta(request: Request, audio: UploadFile = File(...)):
    """Recebe o áudio, transcreve, gera o relatório SOAP e o PDF."""
    extensao = Path(audio.filename or "").suffix.lower()
    if extensao not in EXTENSOES:
        raise HTTPException(
            415, f"Formato de áudio não aceito. Use: {', '.join(sorted(EXTENSOES))}."
        )

    _verificar_limites(_ip(request))

    # O áudio fica numa pasta temporária e é apagado no final, qualquer que seja o resultado
    pasta = Path(tempfile.mkdtemp(prefix="anfast_"))
    try:
        caminho = pasta / f"audio{extensao}"
        tamanho = 0
        with open(caminho, "wb") as destino:
            while True:
                bloco = audio.file.read(1024 * 1024)
                if not bloco:
                    break
                tamanho += len(bloco)
                if tamanho > TAMANHO_MAX_MB * 1024 * 1024:
                    raise HTTPException(413, f"Áudio acima do limite de {TAMANHO_MAX_MB} MB.")
                destino.write(bloco)

        if extensao == ".wav":
            duracao = _duracao_wav(caminho)
            if duracao and duracao > DURACAO_MAX_S:
                raise HTTPException(
                    413, f"Áudio muito longo. O limite é {DURACAO_MAX_S} segundos."
                )

        try:
            with _trava_whisper:
                transcricao = transcrever_audio(caminho)
        except Exception:
            raise HTTPException(
                422, "Não foi possível ler o áudio. Envie um WAV 16 kHz mono."
            )

        if not transcricao or not transcricao["texto"]:
            raise HTTPException(422, "Nenhuma fala detectada no áudio.")

        relatorio_dict = gerar_relatorio(transcricao)
        if relatorio_dict is None:
            raise HTTPException(502, "Não foi possível gerar o relatório. Tente novamente.")

        id_pdf = _salvar_pdf(relatorio_dict)
    finally:
        shutil.rmtree(pasta, ignore_errors=True)

    return _resposta(id_pdf, transcricao, relatorio_dict)


def _limpar_relatorio(dados):
    """Confere e limita o relatório recebido do site (tamanho e formato)."""
    if not isinstance(dados, dict):
        raise HTTPException(422, "Relatório inválido.")
    paciente = str(dados.get("paciente") or "").strip()[:120]
    limpo = {"paciente": paciente or None}
    for chave in ("subjetivo", "objetivo", "avaliacao", "plano"):
        itens = dados.get(chave)
        itens = itens if isinstance(itens, list) else []
        limpo[chave] = [str(i).strip()[:500] for i in itens[:30] if str(i).strip()] or ["Não informado"]
    return limpo


@app.post("/pdf")
def pdf_de_relatorio(corpo: dict = Body(...)):
    """Gera o PDF de um relatório que já existe (registro de pacientes). Não usa Whisper nem a API paga."""
    relatorio_dict = _limpar_relatorio(corpo.get("relatorio"))
    try:
        agora = datetime.fromisoformat(str(corpo.get("gerado_em")))
    except ValueError:
        agora = None
    return {"pdf_url": f"/pdf/{_salvar_pdf(relatorio_dict, agora)}"}

@app.get("/pdf/{id_pdf}")
def baixar_pdf(id_pdf: str):
    """Baixa o PDF de um relatório gerado (fica disponível por um tempo limitado)."""
    if not re.fullmatch(r"[0-9a-f]{32}", id_pdf):
        raise HTTPException(404, "PDF não encontrado.")
    caminho = PASTA_PDFS / f"{id_pdf}.pdf"
    if not caminho.exists():
        raise HTTPException(404, "PDF não encontrado ou expirado.")
    return FileResponse(caminho, media_type="application/pdf", filename="relatorio_consulta.pdf")

# O site fica por último, para não "esconder" as rotas da API
if PASTA_SITE.is_dir():
    app.mount("/", StaticFiles(directory=PASTA_SITE, html=True), name="site")