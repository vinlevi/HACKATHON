import wave
import numpy as np
import sounddevice as sd

TAXA = 16000
CANAIS = 1

def gravar_ate_enter(caminho_wav="gravacao.wav", device=None, limite_s=300):
    blocos, avisos = [], []

    def callback(indata, frames, time, status):
        if status:
            avisos.append(str(status))
        blocos.append(indata.copy())

    print("Fale agora... ENTER para encerrar (Ctrl+C cancela).")
    try:
        with sd.InputStream(samplerate=TAXA, channels=CANAIS,
                            dtype="float32", device=device, callback=callback):
            input()
    except KeyboardInterrupt:
        print("\nGravação cancelada.")
        return None

    for a in set(avisos):
        print(f"Aviso do stream: {a}")

    if not blocos:
        print("Nenhum áudio capturado.")
        return None

    audio = np.concatenate(blocos, axis=0).squeeze()
    audio = audio[: TAXA * limite_s]

    rms = float(np.sqrt(np.mean(audio ** 2)))
    if rms < 1e-3:
        print(f"Áudio praticamente mudo (RMS: {rms:.5f}). Verifique o microfone.")
        return None

    pcm = (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16)
    with wave.open(caminho_wav, "wb") as wf:
        wf.setnchannels(CANAIS)
        wf.setsampwidth(2)
        wf.setframerate(TAXA)
        wf.writeframes(pcm.tobytes())
    print(f"Salvo em '{caminho_wav}' ({len(audio)/TAXA:.1f}s, RMS: {rms:.4f}).")
    return audio
if __name__ == "__main__":
    gravar_ate_enter()