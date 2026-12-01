from faster_whisper import WhisperModel  # Utilizar o modelo de reconhecimento de voz
from pathlib import Path  # Faz trabalhar com caminhos de arquivos e verificar se eles existem

# Configuração do modelo
MODELO = "small"
IDIOMA = "pt"

# Carrega o modelo uma única vez
modelo = WhisperModel(
    MODELO,
    device="cpu",
    compute_type="int8"
)


def transcrever_audio(caminho_audio):
    """Transforma um arquivo de áudio em texto."""

    caminho = Path(caminho_audio)

    if not caminho.exists():
        print("Arquivo de áudio não encontrado.")
        return None

    # Realiza a transcrição
    segmentos, informacoes = modelo.transcribe(
        str(caminho),
        language=IDIOMA,
        vad_filter=False,
        beam_size=5,
        temperature=0,
        condition_on_previous_text=False
    )

    # Junta os segmentos em um único texto
    texto = ""

    for segmento in segmentos:
        texto += segmento.text + " "

    texto = texto.strip()

    # Exibe o resultado
    print("\n===== TRANSCRIÇÃO =====")
    print(texto)

    # Salva a transcrição em um arquivo TXT
    caminho_txt = caminho.with_suffix(".txt")
    caminho_txt.write_text(texto, encoding="utf-8")

    print(f"\nTranscrição salva em: {caminho_txt}")

    return texto


if __name__ == "__main__":
    transcrever_audio("gravacoes/audio_1.wav")
