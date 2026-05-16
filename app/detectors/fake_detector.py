import random
import time

from app.detectors.base import DetectionOutput, Detector


class FakeDetector(Detector):
    def __init__(self, inference_seconds: float = 0.3) -> None:
        self.inference_seconds = inference_seconds

    def detect(self, image_path: str) -> DetectionOutput:
        time.sleep(self.inference_seconds)
        return DetectionOutput(vehicle_count=random.randint(0, 40))
