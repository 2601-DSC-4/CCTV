from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class DetectionOutput:
    vehicle_count: int


class Detector(ABC):
    @abstractmethod
    def detect(self, image_path: str) -> DetectionOutput:
        """Return vehicle detection result for one frame."""
