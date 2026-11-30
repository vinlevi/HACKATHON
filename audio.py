import sounddevice as sd
import wave
import numpy as np
taxaAmostragem = 44100
duracao = 5
canais = 1
print("Gravando...")
audio = sd.rec(
    int(duracao * taxaAmostragem),
    samplerate=taxaAmostragem,
    channels=canais,
    dtype="float32",
)

sd.wait()
print("Gravação finalizada!")

audio_int16 = (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16)

with wave.open("gravacao.wav", "wb") as wf:
    wf.setnchannels(canais)
    wf.setsampwidth(2)  # 2 bytes = 16 bits
    wf.setframerate(taxaAmostragem)
    wf.writeframes(audio_int16.tobytes())

sd.play(audio,samplerate = taxaAmostragem)
sd.wait()