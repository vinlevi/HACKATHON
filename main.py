from audio import gravar_audio
from transcricao import transcrever_audio

caminho = gravar_audio()

if caminho is not None:
    texto = transcrever_audio(caminho)
