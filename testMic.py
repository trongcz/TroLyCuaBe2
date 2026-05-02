import sys
import queue
import json
import threading
import sounddevice as sd
import numpy as np

from vosk import Model, KaldiRecognizer

from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout,
    QPushButton, QComboBox, QTextEdit, QLabel
)
from PyQt6.QtCore import QTimer


MODEL_PATH = "model/vosk-model-small-vn-0.4"


class MicSTTTestUI(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Mic + STT Test")
        self.resize(500, 400)

        self.q = queue.Queue()
        self.stream = None
        self.running = False

        # ===== LOAD MODEL =====
        try:
            self.model = Model(MODEL_PATH)
            self.rec = KaldiRecognizer(self.model, 16000)
            self.model_ok = True
        except Exception as e:
            self.model_ok = False
            print("❌ Load model lỗi:", e)

        layout = QVBoxLayout()

        self.label = QLabel("Chọn microphone:")
        layout.addWidget(self.label)

        # ===== MIC LIST =====
        self.device_box = QComboBox()
        self.devices = self.get_input_devices()

        for idx, name in self.devices:
            self.device_box.addItem(f"{idx}: {name}", idx)

        layout.addWidget(self.device_box)

        # ===== BUTTON =====
        self.btn_toggle = QPushButton("Start")
        self.btn_toggle.clicked.connect(self.toggle)
        layout.addWidget(self.btn_toggle)

        # ===== LOG MIC =====
        self.log_mic = QTextEdit()
        self.log_mic.setReadOnly(True)
        self.log_mic.setPlaceholderText("Log MIC (volume)...")
        layout.addWidget(self.log_mic)

        # ===== LOG STT =====
        self.log_stt = QTextEdit()
        self.log_stt.setReadOnly(True)
        self.log_stt.setPlaceholderText("Log STT (text)...")
        layout.addWidget(self.log_stt)

        self.setLayout(layout)

        # Timer UI update
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_ui)

    # ===== DEVICES =====
    def get_input_devices(self):
        devices = []
        for i, d in enumerate(sd.query_devices()):
            if d["max_input_channels"] > 0:
                devices.append((i, d["name"]))
        return devices

    def get_selected_device(self):
        return self.device_box.currentData()

    # ===== AUDIO CALLBACK =====
    def audio_callback(self, indata, frames, time, status):
        self.q.put(bytes(indata))

    # ===== START / STOP =====
    def toggle(self):
        if not self.running:
            if not self.model_ok:
                self.log_stt.append("❌ Model chưa load được")
                return

            device = self.get_selected_device()

            try:
                self.stream = sd.RawInputStream(
                    device=device,
                    samplerate=16000,
                    blocksize=8000,
                    dtype='int16',
                    channels=1,
                    callback=self.audio_callback
                )

                self.stream.start()
                self.running = True
                self.timer.start(100)

                self.log_mic.append(f"🎤 Start mic: {device}")
                self.btn_toggle.setText("Stop")

                # thread xử lý STT
                threading.Thread(target=self.stt_loop, daemon=True).start()

            except Exception as e:
                self.log_mic.append(f"❌ Lỗi: {e}")

        else:
            self.running = False

            if self.stream:
                self.stream.stop()
                self.stream.close()
                self.stream = None

            self.timer.stop()
            self.log_mic.append("⛔ Stop mic")
            self.btn_toggle.setText("Start")

    # ===== STT LOOP =====
    def stt_loop(self):
        while self.running:

            data = self.q.get()

            audio_np = np.frombuffer(data, dtype=np.int16)

            # ===== BOOST GAIN =====
            audio_np = np.clip(audio_np * 3, -32768, 32767).astype(np.int16)
            data = audio_np.tobytes()

            # ===== TÍNH VOLUME SAU KHI BOOST =====
            vol = np.linalg.norm(audio_np) / 1000

            # ===== NOISE FILTER (khuyên dùng) =====
            if vol < 3:
                continue

            # ===== STT =====
            if self.rec.AcceptWaveform(data):
                result = json.loads(self.rec.Result())
                text = result.get("text", "")

                if text:
                    self.log_stt.append(f"🧠 {text}")

    # ===== UI UPDATE =====
    def update_ui(self):
        # chỉ để giữ UI không bị treo
        pass


# ===== RUN =====
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MicSTTTestUI()
    window.show()
    sys.exit(app.exec())