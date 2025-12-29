import os
import time
import threading
import hashlib
from datetime import datetime, date
import requests
import tkinter as tk
from tkinter import messagebox
import sys
import random

# ======= CONFIG =======
CAMERA_IDS = [
    "01", "02", "06", "08", "09", "11", "15", "17", "18", "19",
    "21", "23", "24", "25", "28", "36", "37", "38", "39", "40",
    "42", "43", "44", "49", "53", "55", "56", "70", "71", "74",
    "75", "78", "81", "88"
]

SPACING_SECONDS = 0.075        # we decided 75ms
JITTER_SECONDS  = 0.020        # +/- 20ms jitter
REQUEST_TIMEOUT = 5
ARCHIVE_DIR     = r"C:\CameraArchive"
LOGS_DIR        = os.path.join(ARCHIVE_DIR, "logs")

# NEW BASE URL (wasabi CDN)
BASE_URL        = "https://s3.us-east-1.wasabisys.com/itms/itms/jpeg{}.jpg"

# circuit breaker
CB_THRESHOLD        = 10
CB_COOLDOWN_SECONDS = 120

# ======= STATE =======
current_day = date.today().strftime("%Y-%m-%d")
log_file = None
running = True
last_hash_by_cam = {cid: None for cid in CAMERA_IDS}

# ======= LOGGING =======
def initialize_logging():
    global log_file, current_day
    os.makedirs(LOGS_DIR, exist_ok=True)
    if log_file:
        try:
            log_file.flush()
            log_file.close()
        except Exception:
            pass
    log_path = os.path.join(LOGS_DIR, f"log_{current_day}.txt")
    log_file = open(log_path, "a", encoding="utf-8")
    log(f"=== LOG STARTED FOR {current_day} ===")

def log(message):
    timestamp = datetime.now().strftime("[%Y-%m-%d %H:%M:%S]")
    full_message = f"{timestamp} {message}"
    print(full_message, flush=True)
    if log_file:
        log_file.write(full_message + "\n")
        log_file.flush()

# ======= IMAGE HASHING =======
def get_image_hash(image_bytes):
    return hashlib.md5(image_bytes).hexdigest()

# ======= WORKER LOOP =======
def worker_loop():
    global current_day, running
    for cam_id in CAMERA_IDS:
        os.makedirs(os.path.join(ARCHIVE_DIR, cam_id, current_day), exist_ok=True)

    session = requests.Session()
    session.headers.update({
        "User-Agent":
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
    })

    consecutive_failures = 0
    log("Sequential worker started (75ms ±20ms jitter).")

    while running:
        today = date.today().strftime("%Y-%m-%d")
        if today != current_day:
            current_day = today
            initialize_logging()
            for cam_id in CAMERA_IDS:
                os.makedirs(os.path.join(ARCHIVE_DIR, cam_id, current_day), exist_ok=True)

        for cam_id in CAMERA_IDS:
            if not running:
                break

            url = BASE_URL.format(cam_id)
            delay = SPACING_SECONDS + random.uniform(-JITTER_SECONDS, JITTER_SECONDS)
            if delay < 0.01:
                delay = 0.01

            try:
                resp = session.get(url, timeout=REQUEST_TIMEOUT)
                if resp.status_code == 200:
                    image_bytes = resp.content
                    current_hash = get_image_hash(image_bytes)

                    if current_hash != last_hash_by_cam.get(cam_id):
                        ts = datetime.now().strftime("%H%M%S")
                        save_dir = os.path.join(ARCHIVE_DIR, cam_id, current_day)
                        os.makedirs(save_dir, exist_ok=True)
                        filename = os.path.join(save_dir, f"frame_{ts}.jpg")
                        with open(filename, "wb") as f:
                            f.write(image_bytes)
                        last_hash_by_cam[cam_id] = current_hash

                    consecutive_failures = 0

                else:
                    log(f"[{cam_id}] HTTP {resp.status_code}")
                    consecutive_failures += 1

            except requests.exceptions.RequestException as e:
                log(f"[{cam_id}] Error: {e}")
                consecutive_failures += 1

            if consecutive_failures >= CB_THRESHOLD:
                log(f"[CB] {consecutive_failures} consecutive failures. Cooling down {CB_COOLDOWN_SECONDS}s.")
                cool_left = CB_COOLDOWN_SECONDS
                while running and cool_left > 0:
                    time.sleep(1)
                    cool_left -= 1
                consecutive_failures = 0

            slept = 0.0
            while running and slept < delay:
                chunk = min(0.02, delay - slept)
                time.sleep(chunk)
                slept += chunk

    log("Sequential worker stopped.")

# ======= GUI AND CONTROL =======
def on_close():
    global running
    if messagebox.askokcancel("Quit", "Do you really want to stop the camera recorder?"):
        running = False
        log("Program stopping...")
        try:
            if log_file:
                log_file.flush()
                log_file.close()
        except Exception:
            pass
        root.destroy()

def setup_gui():
    global root
    root = tk.Tk()
    root.title("Camera Recorder")
    label = tk.Label(root, text="Camera recording in progress...", font=("Arial", 14))
    label.pack(padx=20, pady=20)
    button = tk.Button(root, text="Stop Recording", command=on_close, font=("Arial", 12))
    button.pack(pady=10)
    root.protocol("WM_DELETE_WINDOW", on_close)

# ======= MAIN =======
if __name__ == "__main__":
    os.makedirs(ARCHIVE_DIR, exist_ok=True)
    initialize_logging()

    t = threading.Thread(target=worker_loop, daemon=True)
    t.start()

    setup_gui()
    root.mainloop()
    t.join(timeout=5)
