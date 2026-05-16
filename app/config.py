import json
import os
from dataclasses import dataclass
from typing import Any


DEFAULT_CAMERAS = [
    {"cameraId": "cam-001", "roadId": "road-a"},
    {"cameraId": "cam-002", "roadId": "road-b"},
    {"cameraId": "cam-003", "roadId": "road-c"},
]


@dataclass(frozen=True)
class Settings:
    rabbitmq_host: str = os.getenv("RABBITMQ_HOST", "localhost")
    rabbitmq_port: int = int(os.getenv("RABBITMQ_PORT", "5672"))
    rabbitmq_user: str = os.getenv("RABBITMQ_USER", "guest")
    rabbitmq_password: str = os.getenv("RABBITMQ_PASSWORD", "guest")
    redis_host: str = os.getenv("REDIS_HOST", "localhost")
    redis_port: int = int(os.getenv("REDIS_PORT", "6379"))
    frame_task_queue: str = os.getenv("FRAME_TASK_QUEUE", "frame.task.queue")
    analysis_result_queue: str = os.getenv("ANALYSIS_RESULT_QUEUE", "analysis.result.queue")
    capture_interval_seconds: float = float(os.getenv("CAPTURE_INTERVAL_SECONDS", "1.0"))
    sample_images_dir: str = os.getenv("SAMPLE_IMAGES_DIR", "./sample_images")
    fake_inference_seconds: float = float(os.getenv("FAKE_INFERENCE_SECONDS", "0.3"))
    detector_type: str = os.getenv("DETECTOR_TYPE", "fake")


def get_settings() -> Settings:
    return Settings()


def load_camera_config() -> list[dict[str, Any]]:
    raw = os.getenv("CAMERAS_JSON")
    if not raw:
        return DEFAULT_CAMERAS

    cameras = json.loads(raw)
    if not isinstance(cameras, list) or not cameras:
        raise ValueError("CAMERAS_JSON must be a non-empty JSON list.")

    for camera in cameras:
        if "cameraId" not in camera or "roadId" not in camera:
            raise ValueError("Each camera config must contain cameraId and roadId.")
    return cameras
