import sys
from pathlib import Path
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

def transcrever_audio(caminho_audio):
    """Transforma um arquivo de áudio em texto. Retorna o texto ou None se o arquivo não existir."""
    caminho = Path(caminho_audio)

    if not caminho.exists():
        print("Arquivo de áudio não encontrado.")
        return None

    modelo = obter_modelo()
    # Realiza a transcrição
    segmentos, _ = modelo.transcribe(
        str(caminho),
        language=IDIOMA,
        vad_filter=VAD_FILTER,
        beam_size=5,
        temperature=0,
        condition_on_previous_text=False,
    )
    # 'segmentos' é um gerador: a transcrição de fato acontece enquanto percorremos ele
    texto = " ".join(seg.text.strip() for seg in segmentos).strip()

    print("\n===== TRANSCRIÇÃO =====")
    print(texto if texto else "(nenhuma fala detectada)")
    # Salva a transcrição em um arquivo TXT ao lado do áudio
    caminho_txt = caminho.with_suffix(".txt")
    caminho_txt.write_text(texto, encoding="utf-8")
    print(f"\nTranscrição salva em: {caminho_txt}")
    return texto
if __name__ == "__main__":
    alvo = sys.argv[1] if len(sys.argv) > 1 else "gravacoes/audio_1.wav"
    transcrever_audio(alvo)