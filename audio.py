import wave
from pathlib import Path
import numpy as np
import sounddevice as sd
TAXA = 16000          # 16 kHz, formato nativo do Whisper
CANAIS = 1            # mono
PASTA = Path("gravacoes")
PREFIXO = "audio_"
LIMITE_RMS = 1e-3     # só gera aviso; ajuste depois de medir o seu microfone
DEVICE = None         # None = microfone padrão; use sd.query_devices() para listar

def gravar_ate_enter(device=None):
    """Grava do microfone até o usuário apertar ENTER. Retorna array float32 ou None."""
    blocos, avisos = [], []

    def callback(indata, frames, time, status):
        # Sem print aqui: o callback roda em thread de tempo real
        if status:
            avisos.append(str(status))
        blocos.append(indata.copy())

    try:
        with sd.InputStream(
            samplerate=TAXA,
            channels=CANAIS,
            dtype="float32",
            device=device,
            callback=callback,
        ):
            input("Gravando... ENTER para parar (Ctrl+C cancela).\n")
    except KeyboardInterrupt:
        print("\nGravação cancelada.")
        return None

    for aviso in set(avisos):
        print(f"Aviso do stream: {aviso}")

    if not blocos:
        print("Nenhum áudio capturado.")
        return None
    return np.concatenate(blocos, axis=0).squeeze()

def salvar_wav(audio, caminho):
    pcm = (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16)
    with wave.open(str(caminho), "wb") as wf:
        wf.setnchannels(CANAIS)
        wf.setsampwidth(2)
        wf.setframerate(TAXA)
        wf.writeframes(pcm.tobytes())

def proximo_numero(pasta, prefixo=PREFIXO):
    """Próximo número livre (audio_1, audio_2, ...), sem sobrescrever execuções anteriores."""
    numeros = []
    for p in pasta.glob(f"{prefixo}*.wav"):
        sufixo = p.stem.removeprefix(prefixo)
        if sufixo.isdigit():
            numeros.append(int(sufixo))
    return max(numeros, default=0) + 1


def gravar_audio():
    """Grava, salva e retorna o caminho do áudio."""

    PASTA.mkdir(exist_ok=True)

    audio = gravar_ate_enter(device=DEVICE)

    if audio is None:
        return None

    rms = float(np.sqrt(np.mean(audio ** 2)))

    if rms < LIMITE_RMS:
        print("Atenção: áudio muito baixo ou mudo.")

    caminho = PASTA / f"{PREFIXO}{proximo_numero(PASTA)}.wav"

    salvar_wav(audio, caminho)

    print(f"Áudio salvo: {caminho}")
    print(f"Duração: {len(audio) / TAXA:.1f} segundos")
    print(f"RMS: {rms:.4f}")

    return caminho

def main():
    PASTA.mkdir(exist_ok=True)
    print(f"Os áudios serão salvos em '{PASTA}/'.")

    while True:
        cmd = input("\nENTER = gravar | digite 'sair' = fechar o programa: ").strip().lower()

        if cmd in ("sair", "q"):
            break
        if cmd != "":
            print("Comando inválido. Use ENTER ou 'sair'.")
            continue

        audio = gravar_ate_enter(device=DEVICE)
        if audio is None:
            continue

        rms = float(np.sqrt(np.mean(audio ** 2)))
        if rms < LIMITE_RMS:
            print(f"Atenção: áudio muito baixo ou mudo (RMS: {rms:.5f}). Salvando mesmo assim.")

        caminho = PASTA / f"{PREFIXO}{proximo_numero(PASTA)}.wav"
        salvar_wav(audio, caminho)
        print(f"Salvo: {caminho} ({len(audio) / TAXA:.1f}s, RMS: {rms:.4f})")
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nEncerrado.")
