from audio import gravar_audio
from transcricao import obter_modelo, transcrever_audio
def main():
    print("===== ANFAST =====")
    # Carrega o Whisper agora, para a espera acontecer uma vez só, antes das gravações
    obter_modelo()
    while True:
        comando = input(
            "\nENTER = iniciar gravação | digite 'sair' para fechar: "
        ).strip().lower()

        if comando in ("sair", "q"):
            print("Encerrando o AnFast...")
            break
        if comando != "":
            print("Comando inválido. Use ENTER ou 'sair'.")
            continue
        # 1. Grava o áudio
        caminho_audio = gravar_audio()
        if caminho_audio is None:
            continue
        # 2. Transcreve o áudio
        # None = arquivo não encontrado; texto vazio = áudio sem fala (o transcritor já avisa)
        texto = transcrever_audio(caminho_audio)

        if texto is None:
            print("Não foi possível realizar a transcrição.")
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nEncerrado.")