import os

_current_dir = os.path.dirname(os.path.abspath(__file__))
_parent_dir = os.path.dirname(_current_dir)
if os.path.exists(os.path.join(_parent_dir, "records.db")):
    BASE_DIR = _parent_dir
else:
    BASE_DIR = _current_dir
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")
MODEL_DIR = os.path.join(BASE_DIR, "models")
DB_PATH = os.path.join(BASE_DIR, "records.db")

MAX_IMAGE_MB = 10
MAX_VIDEO_MB = 80
MAX_AUDIO_MB = 25
ALLOWED_IMAGE = {"jpg", "jpeg", "png", "webp", "bmp"}
ALLOWED_VIDEO = {"mp4", "mov", "avi", "mkv", "webm"}
ALLOWED_AUDIO = {"wav", "mp3", "m4a", "ogg", "flac"}

VISION_WEIGHT = 0.58
TEXT_WEIGHT = 0.27
AUDIO_WEIGHT = 0.15

FAKE_THRESHOLD = 0.62
REAL_THRESHOLD = 0.38

APP_NAME = "IntelliDetect"
APP_VERSION = "1.0.0"
