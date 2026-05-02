import pandas as pd
from datetime import datetime


class Scheduler:
    def __init__(self, excel_path):
        self.tasks = []
        self.triggered = set()
        self.load(excel_path)

    def parse_time(self, val):
        if pd.isna(val):
            return None

        if hasattr(val, "hour"):
            return val

        s = str(val).strip()

        try:
            return datetime.strptime(s[:5], "%H:%M").time()
        except:
            print("Sai format time:", s)
            return None

    # ✅ FIX: thêm self
    def parse_days(self, day_str):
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

        for d in str(day_str).replace(",", "/").split("/"):
            d = d.strip().upper()
            if d in mapping:
                result.append(mapping[d])
            else:
                print(f"⚠️ Day không hợp lệ: {d}")

        return result

    def load(self, path):
        df = pd.read_excel(path)

        self.tasks = []

        for _, row in df.iterrows():
            day = self.parse_days(row.get("Day"))
            start = self.parse_time(row.get("Start"))
            task = str(row.get("Task", "")).strip()

            note = str(row.get("Note", ""))
            if pd.isna(note):
                note = ""

            if start is None or task == "":
                continue

            self.tasks.append({
                "days": day,   # đổi tên cho rõ
                "time": start,
                "task": task,
                "note": note
            })

    def check(self):
        now = datetime.now()
        triggered_now = []

        weekday = now.weekday()

        for t in self.tasks:
            # ✅ key có cả ngày → không bị chặn sai
            key = f"{weekday}_{t['time']}_{t['task']}"

            if key in self.triggered:
                continue

            # ✅ FIX: check đúng ngày + giờ
            if (
                weekday in t["days"]
                and now.hour == t["time"].hour
                and now.minute == t["time"].minute
            ):
                triggered_now.append(t)
                self.triggered.add(key)

        return triggered_now