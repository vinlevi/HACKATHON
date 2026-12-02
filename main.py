import os
from audio import gravar_audio
from transcricao import obter_modelo, transcrever_audio
from relatorio import gerar_relatorio, formatar_relatorio, salvar_relatorio
def main():
    print("===== ANFAST =====")
    # Avisa já no começo se a chave da API não estiver definida
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("Atenção: ANTHROPIC_API_KEY não definida. A gravação e a transcrição")
        print("funcionam, mas o relatório não será gerado.")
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
        # Retorna {"texto": ..., "segmentos": [...]} ou None se o arquivo não existir
        transcricao = transcrever_audio(caminho_audio)
        if not transcricao or not transcricao["texto"]:
            print("Nenhuma fala transcrita.")
            continue
        # 3. Gera o relatório a partir da transcrição
        relatorio = gerar_relatorio(transcricao)
        if relatorio is None:
            print("Não foi possível gerar o relatório. A transcrição foi salva.")
            continue
        print("\n===== RELATÓRIO =====")
        print(formatar_relatorio(relatorio))
        # 4. Salva o relatório ao lado do áudio
        caminho_relatorio = salvar_relatorio(relatorio, caminho_audio)
        print(f"\nRelatório salvo em: {caminho_relatorio}")
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nEncerrado.")