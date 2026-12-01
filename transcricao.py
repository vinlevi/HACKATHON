
from faster_whisper import WhisperModel
from pathlib import Path

MODELO = "small"
IDIOMA = "pt"

modelo = WhisperModel(
    MODELO,
    device="cpu",
    compute_type="int8"
)


def transcrever_audio(caminho_audio):

    caminho = Path(caminho_audio)

    if not caminho.exists():
        print("Arquivo de áudio não encontrado.")
        return None

    print("Transcrevendo áudio...")

    segmentos, informacoes = modelo.transcribe(
        str(caminho),
        language=IDIOMA,
        vad_filter=False,
        beam_size=5,
        temperature=0,
        condition_on_previous_text=False
    )

    resultado = []

    for segmento in segmentos:
        resultado.append({
            "inicio": segmento.start,
            "fim": segmento.end,
            "texto": segmento.text.strip()
        })

    texto = " ".join(
        segmento["texto"] for segmento in resultado
    )

    print("\n===== TRANSCRIÇÃO =====")
    print(texto)

    caminho_txt = caminho.with_suffix(".txt")

    caminho_txt.write_text(
        texto,
        encoding="utf-8"
    )

    print(f"\nTranscrição salva em: {caminho_txt}")

    return resultado
