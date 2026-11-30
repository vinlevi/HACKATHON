import wave
import numpy as np
import sounddevice as sd

taxaAmostragem = 44100
canais = 1
blocos = []  #guarda o pedaço de cada audio ok


def callback(indata, frames, time, status):
    if status:
        print("Aviso:", status)
    # .copy() é importante porque o buffer indata é reutilizado pelo sounddevice
    blocos.append(indata.copy())


print("Gravando... Pressione ENTER para parar.")

with sd.InputStream(
    samplerate=taxaAmostragem,
    channels=canais,
    dtype="float32",
    callback=callback,
):
    input()  # Fica esperando você apertar ENTER

print("Gravação finalizada!")

# Junta todos os pedaços em um único array de áudio
if blocos:
    audio = np.concatenate(blocos, axis=0)

    audio_int16 = (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16)

    with wave.open("gravacao.wav", "wb") as wf:
        wf.setnchannels(canais)
        wf.setsampwidth(2)  # 2 bytes = 16 bits
        wf.setframerate(taxaAmostragem)
        wf.writeframes(audio_int16.tobytes())

    print("Salvo em gravacao.wav")

    sd.play(audio, samplerate=taxaAmostragem)
    sd.wait()
else:
    print("Nenhum áudio foi capturado.")