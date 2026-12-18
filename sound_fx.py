import os
import math
import wave
import struct
import random
import tempfile
import subprocess
import threading

def _play_wav_async(samples, sample_rate=22050):
    def _worker():
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as fp:
                tmp_path = fp.name
            with wave.open(tmp_path, "w") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(sample_rate)
                wf.writeframes(
                    b"".join(struct.pack("<h", max(-32767, min(32767, int(s)))) for s in samples)
                )
            subprocess.run(["aplay", "-q", tmp_path], check=False)
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except Exception:
            pass

    threading.Thread(target=_worker, daemon=True).start()

def play_roar():
    """Cute low-pitched dragon growl/chirp."""
    sr = 22050
    dur = 0.35
    samples = []
    for i in range(int(sr * dur)):
        t = i / sr
        freq = 160 - (70 * (t / dur)) + 15 * math.sin(2 * math.pi * 28 * t)
        env = math.sin(math.pi * (t / dur))
        val = env * 14000 * (
            0.6 * math.sin(2 * math.pi * freq * t)
            + 0.4 * math.sin(2 * math.pi * freq * 1.5 * t)
        )
        samples.append(val)
    _play_wav_async(samples, sr)

def play_fire():
    """Filtered noise whoosh for breathing fire."""
    sr = 22050
    dur = 0.55
    samples = []
    prev = 0.0
    for i in range(int(sr * dur)):
        t = i / sr
        env = math.sin(math.pi * (t / dur)) ** 0.7
        noise = random.uniform(-1, 1)
        prev = 0.75 * prev + 0.25 * noise
        samples.append(env * 22000 * prev)
    _play_wav_async(samples, sr)

def play_flap():
    """Soft low thump for wing flap."""
    sr = 22050
    dur = 0.14
    samples = []
    for i in range(int(sr * dur)):
        t = i / sr
        freq = 95 - 45 * (t / dur)
        env = (1 - t / dur) ** 1.5
        samples.append(env * 12000 * math.sin(2 * math.pi * freq * t))
    _play_wav_async(samples, sr)

def play_translator_beep():
    """Sci-fi double-blip when putting on translator headset & glasses."""
    sr = 22050
    samples = []
    for freq in (660, 880):
        dur = 0.08
        for i in range(int(sr * dur)):
            t = i / sr
            env = math.sin(math.pi * (t / dur))
            samples.append(env * 9000 * math.sin(2 * math.pi * freq * t))
    _play_wav_async(samples, sr)
