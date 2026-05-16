from pydantic import BaseModel, Field


class FrameTask(BaseModel):
    frameId: str
    cameraId: str
    roadId: str
    capturedAt: str
    imagePath: str


class AnalysisResult(BaseModel):
    frameId: str
    roadId: str
    vehicleCount: int = Field(ge=0)
    congestionLevel: str
    processingTimeMs: int = Field(ge=0)
