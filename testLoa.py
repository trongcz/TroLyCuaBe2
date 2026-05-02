import sys
import asyncio
import edge_tts
import io
import numpy as np
import sounddevice as sd

import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

FFMPEG = os.path.join(BASE_DIR, "ffmpeg", "bin", "ffmpeg.exe")
FFPROBE = os.path.join(BASE_DIR, "ffmpeg", "bin", "ffprobe.exe")

# ⚠️ set ENV TRƯỚC
os.environ["PATH"] += os.pathsep + os.path.dirname(FFMPEG)

# 👉 import SAU
from pydub import AudioSegment

# 👉 set lại (để chắc chắn)
AudioSegment.converter = FFMPEG
AudioSegment.ffprobe   = FFPROBE

from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QPushButton, QComboBox, QLabel
)




class AudioTestUI(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Audio Test")
        self.resize(400, 200)

        layout = QVBoxLayout()

        self.label = QLabel("Chọn audio output:")
        layout.addWidget(self.label)

        self.device_box = QComboBox()
        self.devices = self.get_output_devices()

        for idx, name in self.devices:
            self.device_box.addItem(f"{idx}: {name}", idx)

        layout.addWidget(self.device_box)

        self.btn_beep = QPushButton("Test Beep (driver)")
        self.btn_beep.clicked.connect(self.test_beep)
        layout.addWidget(self.btn_beep)

        self.btn_tts = QPushButton("Test TTS")
        self.btn_tts.clicked.connect(self.test_tts)
        layout.addWidget(self.btn_tts)

        self.setLayout(layout)

    def get_output_devices(self):
        devices = []
        for i, d in enumerate(sd.query_devices()):
            if d["max_output_channels"] > 0:
                devices.append((i, d["name"]))
        return devices

    def get_selected_device(self):
        return self.device_box.currentData()

    # ===== TEST 1: Beep =====
    def test_beep(self):
        device = self.get_selected_device()

        fs = 44100
        t = np.linspace(0, 1, fs)
        tone = 0.2 * np.sin(2 * np.pi * 440 * t)

        sd.play(tone, samplerate=fs, device=device)
        sd.wait()

    # ===== TEST 2: TTS =====
    def test_tts(self):
        device = self.get_selected_device()

        async def run():
            communicate = edge_tts.Communicate(
                "Xin chào, đây là test âm thanh",
                voice="vi-VN-HoaiMyNeural"
            )

            audio_bytes = b""
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio_bytes += chunk["data"]

            audio = AudioSegment.from_file(io.BytesIO(audio_bytes), format="mp3")

            samples = np.array(audio.get_array_of_samples())
            if audio.channels == 2:
                samples = samples.reshape((-1, 2))

            sd.play(samples, samplerate=audio.frame_rate, device=device)
            sd.wait()

        asyncio.run(run())


# ===== RUN =====
app = QApplication(sys.argv)
window = AudioTestUI()
window.show()
sys.exit(app.exec())