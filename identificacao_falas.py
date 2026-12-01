
from pyannote.audio import Pipeline
from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("HF_TOKEN")

MODELO = "pyannote/speaker-diarization-3.1"


def identificar_falas(caminho_audio):

    caminho = Path(caminho_audio)

    if not caminho.exists():
        print("Arquivo de áudio não encontrado.")
        return None

    if not TOKEN:
        print("Token Hugging Face não encontrado.")
        return None

    pipeline = Pipeline.from_pretrained(
        MODELO,
        use_auth_token=TOKEN
    )

    diarizacao = pipeline(str(caminho))

    resultado = []

    for trecho, _, falante in diarizacao.itertracks(
        yield_label=True
    ):
        fala = {
            "inicio": trecho.start,
            "fim": trecho.end,
            "falante": falante
        }

        resultado.append(fala)

    return resultado
