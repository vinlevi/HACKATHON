import wave
import numpy as np
import sounddevice as sd
taxa_amostragem = 16000  # Padrão ideal para fala / Whisper
canais = 1
blocos = []
def callback(indata, frames, time, status):
    if status:
        print(f"\nAviso do stream: {status}")
    blocos.append(indata.copy())

def gravar_ate_enter(caminho_wav="gravacao.wav"):
    blocos.clear()
    print("Fale agora... pressione ENTER para encerrar (ou Ctrl+C para cancelar).")

    try:
        with sd.InputStream(
            samplerate=taxa_amostragem,
            channels=canais,
            dtype="float32",
            callback=callback,
        ):
            input()
    except KeyboardInterrupt:
        print("\nGravação cancelada.")
        return None

    if not blocos:
        print("Nenhum bloco de áudio capturado.")
        return None

    audio = np.concatenate(blocos, axis=0).squeeze()
    # Verifica se há sinal mínimo (evita transcrever silêncio absoluto)
    pico = float(np.max(np.abs(audio)))
    if pico < 1e-4:
        print("Aviso: o áudio parece estar em silêncio ou o microfone está muito baixo.")

    audio_int16 = (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16)

    with wave.open(caminho_wav, "wb") as wf:
        wf.setnchannels(canais)
        wf.setsampwidth(2)
        wf.setframerate(taxa_amostragem)
        wf.writeframes(audio_int16.tobytes())
    print(f"Áudio salvo em '{caminho_wav}' (pico: {pico:.4f}).")
    return audio
if __name__ == "__main__":
    gravar_ate_enter()
    