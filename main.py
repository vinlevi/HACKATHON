from audio import gravar_audio
from transcricao import transcrever_audio


def main():
    print("===== ANFAST =====")

    while True:
        comando = input(
            "\nENTER = iniciar gravação | digite 'sair' para fechar: "
        ).strip().lower()

        if comando in ("sair", "q"):
            print("Encerrando o AnFast...")
            break

        if comando != "":
            print("Comando inválido.")
            continue

        # 1. Grava o áudio
        caminho_audio = gravar_audio()

        if caminho_audio is None:
            continue

        # 2. Transcreve o áudio
        texto = transcrever_audio(caminho_audio)

        if texto is None:
            print("Não foi possível realizar a transcrição.")


if __name__ == "__main__":
    main()
