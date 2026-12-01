from audio import gravar_audio
from transcricao import obter_modelo, transcrever_audio
from identificacao_falas import (
    identificar_falas,
    combinar_falas,
)
def main():
    print("===== ANFAST =====")
    # Carrega o Whisper agora, para a espera acontecer uma vez só, antes das gravações
    obter_modelo()
    while True:
        comando = input(
            "\nENTER = iniciar gravação | sair = fechar: "
        ).strip().lower()

        if comando in ("sair", "q"):
            print("Encerrando o AnFast...")
            break

        if comando != "":
            print("Comando inválido. Use ENTER ou 'sair'.")
            continue

        # 1. Gravação
        caminho_audio = gravar_audio()

        if caminho_audio is None:
            continue

        # 2. Transcrição
        # Retorna {"texto": ..., "segmentos": [...]} ou None se o arquivo não existir
        resultado_transcricao = transcrever_audio(caminho_audio)

        if not resultado_transcricao or not resultado_transcricao["segmentos"]:
            print("Nenhuma fala transcrita.")
            continue
        segmentos = resultado_transcricao["segmentos"]
        try:
            # 3. Identificação dos falantes
            falantes = identificar_falas(caminho_audio)
            # 4. Combinação das duas IAs
            resultado = combinar_falas(segmentos, falantes)
            print("\n===== CONVERSA IDENTIFICADA =====")
            linhas = []
            for fala in resultado:
                linha = (
                    f"[{fala['inicio']:.2f}s - "
                    f"{fala['fim']:.2f}s] "
                    f"{fala['falante']}: "
                    f"{fala['texto']}"
                )

                print(linha)
                linhas.append(linha)

            # 5. Salvamento da conversa identificada
            caminho_txt = caminho_audio.with_name(
                caminho_audio.stem + "_identificado.txt"
            )
            caminho_txt.write_text("\n".join(linhas), encoding="utf-8")

            print(f"\nConversa salva em: {caminho_txt}")
        except Exception as erro:
            print(f"Erro na identificação: {erro}")
            print("A transcrição original foi preservada.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nAnFast encerrado.")