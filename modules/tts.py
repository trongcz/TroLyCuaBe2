import edge_tts
import tempfile
import subprocess
import threading


# import simpleaudio as sa
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# FFMPEG = os.path.join(BASE_DIR, "ffmpeg", "bin", "ffmpeg.exe")
# FFPROBE = os.path.join(BASE_DIR, "ffmpeg", "bin", "ffprobe.exe")
FFPLAY = os.path.join(BASE_DIR, "ffmpeg", "bin", "ffplay.exe")

# os.environ["PATH"] += os.pathsep + os.path.dirname(FFMPEG)

# from pydub import AudioSegment

# AudioSegment.converter = FFMPEG
# AudioSegment.ffprobe = FFPROBE



def speak(text):
    def run():
        try:
            # tạo file tạm
            with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as f:
                temp_file = f.name

            # tạo audio
            communicate = edge_tts.Communicate(text, voice="vi-VN-HoaiMyNeural")
            communicate.save_sync(temp_file)

            # 🔥 phát bằng ffmpeg (ổn định)
            subprocess.run([
                FFPLAY,
                "-nodisp",
                "-autoexit",
                "-loglevel", "quiet",
                temp_file
            ])

        except Exception as e:
            print("TTS lỗi:", e)

    threading.Thread(target=run, daemon=True).start()