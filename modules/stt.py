import queue
import json
import threading
import sounddevice as sd
from vosk import Model, KaldiRecognizer

from PyQt6.QtCore import QObject, pyqtSignal

stt_queue = queue.Queue()

class STTService(QObject):
    result_signal = pyqtSignal(str)   # 🔥 signal gửi text về UI

    def __init__(self, model_path):
        super().__init__()

        self.q = queue.Queue()
        self.running = False

        try:
            self.model = Model(model_path)
        except Exception as e:
            print("❌ Load model lỗi:", e)
            self.model = None

        self.rec = None

    def audio_callback(self, indata, frames, time, status):
        self.q.put(bytes(indata))

    def start(self, device=None):
        if self.model is None:
            return False

        self.running = True
        self.rec = KaldiRecognizer(self.model, 16000)

        def run():
            try:
                with sd.RawInputStream(
                    samplerate=16000,
                    blocksize=8000,
                    dtype='int16',
                    channels=1,
                    callback=self.audio_callback,
                    device=device
                ):
                    print(f"🎤 STT chạy với device: {device}")

                    while self.running:
                        data = self.q.get()

                        if self.rec.AcceptWaveform(data):
                            result = json.loads(self.rec.Result())
                            text = result.get("text", "")

                            if text:
                                print("🧠", text)
                                stt_queue.put(text)   # 🔥 đẩy vào hàng đợi
                                # 🔥 gửi về UI (thread-safe)
                                self.result_signal.emit(text)

            except Exception as e:
                print("❌ STT lỗi:", e)

        threading.Thread(target=run, daemon=True).start()
        return True

    def stop(self):
        self.running = False