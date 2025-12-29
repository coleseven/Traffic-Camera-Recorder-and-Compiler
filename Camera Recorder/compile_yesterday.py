import os
import glob
import subprocess
from datetime import datetime
import shutil

# ======= CONFIG =======
SOURCE_DIR = r"C:\CameraArchive"
DEST_DIR = r"D:\CameraArchive"
FRAME_RATE = 1  # frames per second
FFMPEG_PATH = r"C:\Users\cwj67\Desktop\ffmpeg-2025-06-02-git-688f3944ce-full_build\ffmpeg-2025-06-02-git-688f3944ce-full_build\bin\ffmpeg.exe"
CAMERA_IDS = [
    "01", "02", "06", "08", "09", "11", "15", "17", "18", "19",
    "21", "23", "24", "25", "28", "36", "37", "38", "39", "40",
    "42", "43", "44", "49", "53", "55", "56", "70", "71", "74",
    "75", "78", "81", "88"
]
MAX_DAYS_TO_KEEP = 90
TEST_MODE = False
TODAY = datetime.now().strftime("%Y-%m-%d")


def compile_video(cam_id, source_day_folder):
    print(f"\n[{cam_id}] Processing {source_day_folder}...")

    date_str = os.path.basename(source_day_folder)
    if not TEST_MODE and date_str == TODAY:
        print(f"  Skipping today's live folder.")
        return

    dest_day_folder = os.path.join(DEST_DIR, cam_id, date_str)
    os.makedirs(dest_day_folder, exist_ok=True)

    # Generate a non-overwriting filename with optional _vN suffix
    base_filename = f"{cam_id}_{date_str}"
    output_path = os.path.join(dest_day_folder, f"{base_filename}.mp4")
    version = 2
    while os.path.exists(output_path):
        output_path = os.path.join(dest_day_folder, f"{base_filename}_v{version}.mp4")
        version += 1

    print(f"  💾 Output will be: {os.path.basename(output_path)}")

    frame_files = glob.glob(os.path.join(source_day_folder, "*.jpg"))
    if not frame_files:
        print(f"  No frames found, skipping.")
        return

    frame_files.sort(key=os.path.getmtime)

    list_path = os.path.join(source_day_folder, "input.txt")
    with open(list_path, "w", encoding="utf-8") as f:
        for img_path in frame_files:
            escaped_path = img_path.replace("\\", "/")
            f.write(f"file '{escaped_path}'\n")

    cmd = [
        FFMPEG_PATH,
        "-loglevel", "error",
        "-f", "concat",
        "-safe", "0",
        "-r", str(FRAME_RATE),
        "-i", list_path,
        "-c:v", "hevc_nvenc",
        "-preset", "p5",
        "-rc", "vbr",
        "-cq", "28",
        "-b:v", "0.5M",
        "-maxrate", "1M",
        "-bufsize", "2M",
        "-pix_fmt", "yuv420p",
        output_path
    ]

    try:
        subprocess.run(cmd, check=True)
        print(f"  ✅ Video created: {output_path}")

        for f in frame_files:
            os.remove(f)
        print(f"  🧹 Deleted {len(frame_files)} JPGs from source folder.")

        prune_oldest_output_folder(os.path.join(DEST_DIR, cam_id))

    except subprocess.CalledProcessError as e:
        print(f"  ❌ FFmpeg failed: {e}")
    finally:
        if os.path.exists(list_path):
            os.remove(list_path)


def prune_oldest_folder(cam_path):
    """Prune oldest folder in SOURCE_DIR if over limit"""
    day_folders = [
        f for f in os.listdir(cam_path)
        if os.path.isdir(os.path.join(cam_path, f)) and f[:4].isdigit()
    ]
    if len(day_folders) > MAX_DAYS_TO_KEEP:
        oldest = sorted(day_folders)[0]
        oldest_path = os.path.join(cam_path, oldest)
        try:
            shutil.rmtree(oldest_path)
            print(f"[{os.path.basename(cam_path)}] 🧹 Removed oldest folder: {oldest}")
        except Exception as e:
            print(f"[{os.path.basename(cam_path)}] ⚠️ Failed to delete {oldest}: {e}")


def prune_oldest_output_folder(dest_cam_path):
    """Prune oldest folder in DEST_DIR if over limit"""
    if not os.path.isdir(dest_cam_path):
        return

    folders = [
        f for f in os.listdir(dest_cam_path)
        if os.path.isdir(os.path.join(dest_cam_path, f)) and f[:4].isdigit()
    ]
    if len(folders) > MAX_DAYS_TO_KEEP:
        oldest = sorted(folders)[0]
        oldest_path = os.path.join(dest_cam_path, oldest)
        try:
            shutil.rmtree(oldest_path)
            print(f"[{os.path.basename(dest_cam_path)}] 🧹 Deleted old output folder: {oldest}")
        except Exception as e:
            print(f"[{os.path.basename(dest_cam_path)}] ⚠️ Failed to delete output folder {oldest}: {e}")


def main():
    print(f"{'=' * 40}\nStarting video compilation from C: to D:")
    if TEST_MODE:
        print("🧪 TEST MODE ENABLED — including today's folders.\n")
    else:
        print("📅 Production mode — skipping today's folders.\n")

    for cam_id in CAMERA_IDS:
        cam_path = os.path.join(SOURCE_DIR, cam_id)
        if not os.path.isdir(cam_path):
            continue

        prune_oldest_folder(cam_path)

        for day_folder in sorted(os.listdir(cam_path)):
            full_day_path = os.path.join(cam_path, day_folder)
            if os.path.isdir(full_day_path):
                compile_video(cam_id, full_day_path)

    print("\n✅ All videos compiled.\n" + "=" * 40)


if __name__ == "__main__":
    main()
