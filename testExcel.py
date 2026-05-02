import time
from datetime import datetime
import threading
import pandas as pd
import os

# ======================
# LOAD TASK TỪ EXCEL
# ======================
df = pd.read_excel("data/TKB.xlsx")

tasks = []

def parse_days(day_str):
    mapping = {
        "T2": 0,
        "T3": 1,
        "T4": 2,
        "T5": 3,
        "T6": 4,
        "T7": 5,
        "CN": 6
    }

    result = []

    # hỗ trợ cả "/" hoặc ","
    for d in str(day_str).replace(",", "/").split("/"):
        d = d.strip().upper()
        if d in mapping:
            result.append(mapping[d])
        else:
            print(f"⚠️ Day không hợp lệ: {d}")

    return result

for _, row in df.iterrows():
    if row["Check"] == 1:
        tasks.append({
            "task": row["Task"],
            "start": row["Start"],
            "end": row["End"],
            "days": parse_days(row["Day"])
        })

# ======================
# HÀM PHÁT ÂM THANH
# ======================
def play_sound():
    # Windows đơn giản:
    os.system('powershell -c (New-Object Media.SoundPlayer "C:\\Windows\\Media\\notify.wav").PlaySync();')
    print("Cố lên 💪")

# ======================
# CHECK TASK
# ======================
def check_tasks():
    last_trigger = {}
    print(df.columns)
    while True:
        now = datetime.now()
        current_time = now.strftime("%H:%M")
        current_seconds = now.second
        weekday = now.weekday()

        for t in tasks:
            if weekday not in t["days"]:
                continue

            # if t["start"] <= current_time <= t["end"]:
            #     key = t["task"]

            #     # tránh spam liên tục → mỗi 10s
            #     if key not in last_trigger or time.time() - last_trigger[key] >= 10:
            #         print(f"🔔 {t['task']}")
            #         play_sound()
            #         last_trigger[key] = time.time()

        time.sleep(1)

# ======================
# RUN
# ======================
thread = threading.Thread(target=check_tasks)
thread.daemon = True
thread.start()

print("Scheduler đang chạy...")
while True:
    time.sleep(10)