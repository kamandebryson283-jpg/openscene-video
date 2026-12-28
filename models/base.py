from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

@dataclass
class GenerationRequest:
    image_path: Path
    prompt: str
    duration_seconds: int = 5
    aspect_ratio: str = "16:9"
    resolution: str = "480p"
    seed: int = -1

class VideoModelAdapter(ABC):
    name: str

    @abstractmethod
    def generate(self, request: GenerationRequest, output_path: Path) -> Path:
        """Generate an MP4 or intermediate video and return its path."""
        raise NotImplementedError
