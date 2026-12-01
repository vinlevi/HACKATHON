import sys
import wave
from pathlib import Path
import numpy as np
from faster_whisper import WhisperModel
# Configuração do modelo
MODELO = "small"       # "tiny", "base", "small", "medium", "large-v3" (maior = mais preciso e mais lento)
IDIOMA = "pt"          # None = detectar automaticamente
VAD_FILTER = True      # ignora trechos de silêncio (reduz texto inventado); teste False se cortar fala baixa
# O modelo só é carregado na primeira transcrição, e depois é reaproveitado
_modelo = None

def obter_modelo():
    """Carrega o modelo Whisper uma única vez, na primeira vez que for necessário."""
    global _modelo
    if _modelo is None:
        print(f"Carregando modelo Whisper '{MODELO}' (a primeira vez baixa o modelo)...")
        _modelo = WhisperModel(MODELO, device="cpu", compute_type="int8")
    return _modelo

def carregar_wav(caminho):
    """Lê um WAV 16 kHz, mono, 16 bits (o formato do gravador) direto para um array float32.

    Assim o faster-whisper não precisa decodificar o arquivo com a biblioteca 'av'.
    Retorna None se o WAV tiver outro formato; nesse caso o caminho do arquivo é usado.
    """
    try:
        with wave.open(str(caminho), "rb") as wf:
            if wf.getframerate() != 16000 or wf.getnchannels() != 1 or wf.getsampwidth() != 2:
                return None
            dados = wf.readframes(wf.getnframes())
    except (wave.Error, EOFError):
        return None

    return np.frombuffer(dados, dtype=np.int16).astype(np.float32) / 32768.0
def transcrever_audio(caminho_audio):
    """Transforma um arquivo de áudio em texto.

    Retorna um dicionário:
        {
            "texto": "texto completo da transcrição",
            "segmentos": [{"inicio": 0.0, "fim": 3.2, "texto": "..."}, ...],
        }
    ou None se o arquivo não existir.
    """
    caminho = Path(caminho_audio)

    if not caminho.exists():
        print("Arquivo de áudio não encontrado.")
        return None

    modelo = obter_modelo()

    # Para WAV no formato do gravador, passa o array; para outros formatos, passa o caminho
    entrada = carregar_wav(caminho) if caminho.suffix.lower() == ".wav" else None
    if entrada is None:
        entrada = str(caminho)

    print("Transcrevendo áudio...")

    segmentos_whisper, _ = modelo.transcribe(
        entrada,
        language=IDIOMA,
        vad_filter=VAD_FILTER,
        beam_size=5,
        temperature=0,
        condition_on_previous_text=False,
    )
    # 'segmentos_whisper' é um gerador: a transcrição de fato acontece enquanto percorremos ele
    segmentos = [
        {
            "inicio": round(seg.start, 2),
            "fim": round(seg.end, 2),
            "texto": seg.text.strip(),
        }
        for seg in segmentos_whisper
    ]

    texto = " ".join(seg["texto"] for seg in segmentos).strip()
    print("\n===== TRANSCRIÇÃO =====")
    print(texto if texto else "(nenhuma fala detectada)")
    # Salva a transcrição em um arquivo TXT ao lado do áudio
    caminho_txt = caminho.with_suffix(".txt")
    caminho_txt.write_text(texto, encoding="utf-8")

    print(f"\nTranscrição salva em: {caminho_txt}")

    return {"texto": texto, "segmentos": segmentos}

if __name__ == "__main__":
    # Uso: python transcricao.py gravacoes/audio_2.wav
    # Sem argumento, transcreve o audio_1.wav
    alvo = sys.argv[1] if len(sys.argv) > 1 else "gravacoes/audio_1.wav"
    transcrever_audio(alvo)
