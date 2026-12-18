import threading
import speech_recognition as sr
from PyQt6.QtCore import QObject, pyqtSignal

class VoiceListener(QObject):
    wake_detected = pyqtSignal()
    speech_heard = pyqtSignal()
    speech_recognized = pyqtSignal(str)

    def __init__(self, wake_words=("dragon", "hey dragon", "hi dragon", "pixel", "hey pixel")):
        super().__init__()
        self.wake_words = tuple(w.lower() for w in wake_words)
        self.running = False
        self.paused = False
        self.recognizer = sr.Recognizer()
        self.recognizer.energy_threshold = 300
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.pause_threshold = 0.48
        self.recognizer.non_speaking_duration = 0.35
        self._active_until = 0.0

    def keep_listening(self, seconds=12):
        import time
        self._active_until = time.time() + seconds

    def start(self):
        self.running = True
        threading.Thread(target=self._listen_loop, daemon=True).start()

    def stop(self):
        self.running = False

    def _listen_loop(self):
        import time
        try:
            with sr.Microphone() as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=0.35)
                while self.running:
                    if self.paused:
                        time.sleep(0.2)
                        continue
                    try:
                        audio = self.recognizer.listen(source, timeout=1.5, phrase_time_limit=6.0)
                        is_follow_up = time.time() < self._active_until
                        if is_follow_up:
                            self.speech_heard.emit()
                        text = self.recognizer.recognize_google(audio).strip()
                        low = text.lower()
                        if is_follow_up:
                            self.speech_recognized.emit(text)
                        else:
                            for w in self.wake_words:
                                if w in low:
                                    self.wake_detected.emit()
                                    cmd = low.split(w, 1)[1].strip(" ,.!?")
                                    if cmd:
                                        self.speech_heard.emit()
                                        self.speech_recognized.emit(cmd)
                                    else:
                                        self.keep_listening(10)
                                    break
                    except (sr.WaitTimeoutError, sr.UnknownValueError):
                        continue
                    except Exception:
                        time.sleep(0.4)
        except Exception:
            pass
