import os
import sounddevice as sd
import pandas as pd
from datetime import datetime

from PyQt6.QtWidgets import (
    QWidget, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QTextEdit,
    QTableWidget, QTableWidgetItem, QLineEdit, QComboBox
)
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtCore import QTimer

from modules.tts import speak
from modules.camera import CameraService
from modules.stt import STTService
from modules.stt import stt_queue
from modules.excel_reader import load_excel_table
from modules.scheduler import Scheduler

import cv2


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        #  Tạo timer đọc stt_queue mỗi 100ms
        self.stt_timer = QTimer()
        self.stt_timer.timeout.connect(self.read_stt_queue)
        self.stt_timer.start(100)   # 100ms đọc 1 lần

        self.scheduler = Scheduler("data/TKB.xlsx")
        self.schedule_timer = QTimer()
        self.schedule_timer.timeout.connect(self.check_schedule)
        self.schedule_timer.start(1000)  # mỗi 1s

        # đặt Tên cửa sổ, đặt kích thước cửa sổ
        self.setWindowTitle("AI Assistant")
        self.resize(1000, 700)

        self.tts_enabled = True
        self.auto_scroll = True

        self.camera = CameraService()

        self.stt = STTService("model/vosk-model-small-vn-0.4")
        # 🔥 connect signal
        self.stt.result_signal.connect(self.on_stt_result)

        # ===== CAMERA =====
        self.camera_label = QLabel()
        self.camera_label.setFixedSize(400, 300)
        self.camera_label.setStyleSheet("background-color: black;")

        self.cam_selector = QComboBox()
        self.cam_selector.addItems(["0", "1", "2"])

        self.btn_toggle_cam = QPushButton("On/Off Cam")
        self.btn_toggle_cam.clicked.connect(self.toggle_camera)

        # ===== MIC =====
        self.mic_selector = QComboBox()
        self.load_mics()

        # layout camera + mic
        cam_layout = QVBoxLayout()
        cam_layout.addWidget(self.camera_label)
        cam_layout.addWidget(QLabel("Camera"))
        cam_layout.addWidget(self.cam_selector)
        cam_layout.addWidget(self.btn_toggle_cam)

        cam_layout.addWidget(QLabel("Microphone"))
        cam_layout.addWidget(self.mic_selector)

        # ===== EXCEL =====
        self.table = QTableWidget()
        self.load_excel()

        right_layout = QVBoxLayout()
        right_layout.addWidget(QLabel("Thời khóa biểu"))
        right_layout.addWidget(self.table)

        # ===== TOP =====
        # QHBoxLayout() xếp hàng ngang từ trái sang phải
        top_layout = QHBoxLayout()
        top_layout.addLayout(cam_layout)
        top_layout.addLayout(right_layout)

        # ===== LOG =====
        self.log = QTextEdit()
        self.log.setReadOnly(True)

        self.tts_btn = QPushButton("TTS: ON")
        self.tts_btn.clicked.connect(self.toggle_tts)

        self.scroll_btn = QPushButton("Auto Scroll: ON")
        self.scroll_btn.clicked.connect(self.toggle_scroll)

        log_layout = QVBoxLayout()
        log_layout.addWidget(self.log)
        log_layout.addWidget(self.tts_btn)
        log_layout.addWidget(self.scroll_btn)

        # ===== INPUT =====
        self.input = QLineEdit()
        self.input.returnPressed.connect(self.handle_chat)

        self.btn_stt = QPushButton("STT")
        self.btn_stt.clicked.connect(self.toggle_stt)

        self.btn_chat = QPushButton("Chat")
        self.btn_chat.clicked.connect(self.handle_chat)

        input_layout = QHBoxLayout()
        input_layout.addWidget(self.input)
        input_layout.addWidget(self.btn_stt)
        input_layout.addWidget(self.btn_chat)

        # ===== MAIN =====
        # QHBoxLayout() xếp hàng dọc từ trên xuống dưới
        main_layout = QVBoxLayout()
        main_layout.addLayout(top_layout)
        main_layout.addLayout(log_layout)
        main_layout.addLayout(input_layout)

        self.setLayout(main_layout)

        # ===== TIMER =====
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_frame)

    #############################################
    # ===== LOAD MIC =====
    def load_mics(self):
        self.mic_selector.clear()
        for i, d in enumerate(sd.query_devices()):
            if d["max_input_channels"] > 0:
                self.mic_selector.addItem(f"{i}: {d['name']}", i)

    # ================= CAMERA =================
    def toggle_camera(self):
        if self.camera.cap is None:
            index = int(self.cam_selector.currentText())
            self.camera.start(index)
            self.timer.start(30)
            self.log_ai(f"Camera {index} ON")
        else:
            self.timer.stop()
            self.camera.stop()
            self.camera_label.clear()
            self.log_ai("Camera OFF")

    def update_frame(self):
        frame = self.camera.read()
        if frame is None:
            return

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        img = QImage(rgb.data, w, h, ch * w, QImage.Format.Format_RGB888)
        self.camera_label.setPixmap(QPixmap.fromImage(img))

    # ================= EXCEL =================
    def load_excel(self):
        df = load_excel_table("data/TKB.xlsx")

        if df is None:
            self.table.setRowCount(3)
            self.table.setColumnCount(3)
            self.table.setHorizontalHeaderLabels(["Time", "Task", "Note"])
            return

        self.table.setRowCount(len(df))
        self.table.setColumnCount(len(df.columns))
        self.table.setHorizontalHeaderLabels(df.columns.tolist())
        self.table.setColumnWidth(0, 20)
        self.table.setColumnWidth(1, 60)
        self.table.setColumnWidth(2, 120)
        self.table.setColumnWidth(3, 60)
        self.table.setColumnWidth(4, 120)
        self.table.setColumnWidth(5, 40)
        self.table.setColumnWidth(6, 120)

        for i in range(len(df)):
            for j in range(len(df.columns)):
                val = df.iloc[i, j]
                # 👉 xử lý NaN
                if pd.isna(val):
                    text = ""
                else:
                    text = str(val)
                item = QTableWidgetItem(text)
                self.table.setItem(i, j, item)

    # ================= CHAT =================
    def handle_chat(self):
        text = self.input.text()
        if not text:
            return

        self.log_user(text)

        reply = f"Bạn vừa nói: {text}"
        self.log_ai(reply)

        if self.tts_enabled:
            speak(reply)

        self.input.clear()

    def on_stt_result(self, text):
        self.log_ai(f"🧠 {text}")

    def on_stt_partial(self, text):
        self.log_ai(f"~ {text}")    

    def safe_handle_stt(self, text):
        self.input.setText(text)
        self.handle_chat()

    # ================= LOG =================
    def log_user(self, text):
        self.log.append(f"<span style='color:purple'><b>Me:</b> {text}</span>")
        self.scroll_if_needed()

    def log_ai(self, text):
        self.log.append(f"<b>AI:</b> {text}")
        self.scroll_if_needed()

    def scroll_if_needed(self):
        scrollbar = self.log.verticalScrollBar()
        if self.auto_scroll:
            scrollbar.setValue(scrollbar.maximum())

    def toggle_scroll(self):
        self.auto_scroll = not self.auto_scroll
        self.scroll_btn.setText(f"Auto Scroll: {'ON' if self.auto_scroll else 'OFF'}")

    # ================= TTS =================
    def toggle_tts(self):
        self.tts_enabled = not self.tts_enabled
        self.tts_btn.setText(f"TTS: {'ON' if self.tts_enabled else 'OFF'}")

    # ================= STT =================
    def toggle_stt(self):
        if not self.stt.running:
            device = self.mic_selector.currentData()

            ok = self.stt.start(device=device)
            if ok:
                self.log_ai(f"🎤 Đang nghe (mic {device})...")
            else:
                self.log_ai("❌ Không load được model")
        else:
            self.stt.stop()
            self.log_ai("⛔ Dừng STT")

    def closeEvent(self, event):
        try:
            if self.stt.running:
                self.stt.stop()

            if self.camera.cap:
                self.camera.stop()

        except Exception as e:
            print("Lỗi khi đóng:", e)

        event.accept()
    def read_stt_queue(self):
        from modules.stt import stt_queue

        while not stt_queue.empty():
            text = stt_queue.get()
            self.log_ai(f"🧠 Q {text}")
    def check_schedule(self):
        tasks = self.scheduler.check()
        now = datetime.now()
        mapping = {
            0: "Thứ hai",
            1: "Thứ ba",
            2: "Thứ tư",
            3: "Thứ năm",
            4: "Thứ sáu",
            5: "Thứ bảy",
            6: "Chủ nhật"
        }
        day = mapping[now.weekday()]

        for t in tasks:
            msg = f"Bây giờ là {now.hour} giờ {now.minute} phút, "
            msg += f"{day}, "
            msg += f"đã đến giờ {t['task']}"
            if pd.isna(t['note']) or t['note'] == "" or t['note'] == "nan":
                msg += f""
            else:    
                msg += f" - {t['note']}"
            self.log_ai(msg)
            if self.tts_enabled:
                speak(msg)