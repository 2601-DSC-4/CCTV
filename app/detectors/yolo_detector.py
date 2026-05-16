from app.detectors.base import DetectionOutput, Detector


class YoloDetector(Detector):
    """Placeholder for a future CPU YOLO detector implementation."""

    def __init__(self) -> None:
        raise NotImplementedError(
            "YOLO detector is not included in the first MVP. "
            "Set DETECTOR_TYPE=fake or implement this class with ultralytics later."
        )

    def detect(self, image_path: str) -> DetectionOutput:
        raise NotImplementedError
