from app.config import Settings
from app.detectors.base import Detector
from app.detectors.fake_detector import FakeDetector
from app.detectors.yolo_detector import YoloDetector


def create_detector(settings: Settings) -> Detector:
    if settings.detector_type == "fake":
        return FakeDetector(inference_seconds=settings.fake_inference_seconds)
    if settings.detector_type == "yolo":
        return YoloDetector()
    raise ValueError(f"Unsupported DETECTOR_TYPE: {settings.detector_type}")
