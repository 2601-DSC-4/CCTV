import itertools
import time
from datetime import datetime
from pathlib import Path

from app.config import get_settings, load_camera_config
from app.messaging import create_rabbitmq_connection, declare_queues, publish_json


SUPPORTED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def find_sample_images(sample_images_dir: str) -> list[str]:
    directory = Path(sample_images_dir)
    directory.mkdir(parents=True, exist_ok=True)

    image_paths = [
        str(path.as_posix())
        for path in sorted(directory.iterdir())
        if path.is_file() and path.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS
    ]

    if image_paths:
        return image_paths

    print(
        "No sample images found. Fake inference does not open files, "
        "so placeholder image paths will be published.",
        flush=True,
    )
    return [
        "./sample_images/road1.jpg",
        "./sample_images/road2.jpg",
        "./sample_images/road3.jpg",
    ]


def main() -> None:
    settings = get_settings()
    cameras = load_camera_config()
    image_cycle = itertools.cycle(find_sample_images(settings.sample_images_dir))
    frame_counters = {camera["cameraId"]: 0 for camera in cameras}

    input_rate = len(cameras) / settings.capture_interval_seconds
    print(
        f"Capture scheduler started. C={len(cameras)}, "
        f"T={settings.capture_interval_seconds}s, input rate={input_rate:.2f} frame/sec",
        flush=True,
    )

    connection = create_rabbitmq_connection(settings)
    channel = connection.channel()
    declare_queues(channel, settings)

    try:
        while True:
            tick_started_at = time.monotonic()

            for camera in cameras:
                camera_id = camera["cameraId"]
                frame_counters[camera_id] += 1

                message = {
                    "frameId": f"{camera_id}-{frame_counters[camera_id]:06d}",
                    "cameraId": camera_id,
                    "roadId": camera["roadId"],
                    "capturedAt": datetime.now().astimezone().isoformat(timespec="seconds"),
                    "imagePath": next(image_cycle),
                }
                publish_json(channel, settings.frame_task_queue, message)
                print(f"Published frame task: {message}", flush=True)

            elapsed = time.monotonic() - tick_started_at
            time.sleep(max(0.0, settings.capture_interval_seconds - elapsed))
    finally:
        connection.close()


if __name__ == "__main__":
    main()
