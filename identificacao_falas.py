import os
from pathlib import Path
from dotenv import load_dotenv
from pyannote.audio import Pipeline
import torch

load_dotenv(Path(__file__).resolve().parent / ".env")

MODELO = "pyannote/speaker-diarization-3.1"

pipeline = None


def carregar_modelo():
    global pipeline

    if pipeline is not None:
        return pipeline

    token = os.getenv("HF_TOKEN")

    if not token:
        raise ValueError("Token Hugging Face não encontrado.")

    print("Carregando modelo de identificação de falantes...")

    pipeline = Pipeline.from_pretrained(
        MODELO,
        use_auth_token=token
    )

    if pipeline is None:
        raise RuntimeError("Não foi possível carregar o modelo.")

    pipeline.to(torch.device("cpu"))

    return pipeline


def identificar_falas(caminho_audio):
    caminho = Path(caminho_audio)

    if not caminho.is_file():
        raise FileNotFoundError("Áudio não encontrado.")

    modelo = carregar_modelo()

    print("Identificando falantes...")

    diarizacao = modelo(str(caminho))

    resultado = []

    for trecho, _, falante in diarizacao.itertracks(
        yield_label=True
    ):
        resultado.append({
            "inicio": trecho.start,
            "fim": trecho.end,
            "falante": falante
        })

    return resultado


def combinar_falas(segmentos, falantes):
    resultado = []

    for segmento in segmentos:

        duracoes = {}

        for fala in falantes:

            sobreposicao = max(
                0,
                min(segmento["fim"], fala["fim"])
                - max(segmento["inicio"], fala["inicio"])
            )

            nome = fala["falante"]

            duracoes[nome] = (
                duracoes.get(nome, 0) + sobreposicao
            )

        falante = "DESCONHECIDO"

        if duracoes:
            melhor = max(duracoes, key=duracoes.get)

            if duracoes[melhor] > 0:
                falante = melhor

        resultado.append({
            "inicio": segmento["inicio"],
            "fim": segmento["fim"],
            "falante": falante,
            "texto": segmento["texto"]
        })

    return resultado
