from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class PublishResult:
    success: bool
    external_post_id: Optional[str] = None
    post_url: Optional[str] = None
    error: Optional[str] = None


class PlatformAdapter(ABC):
    platform = None

    @abstractmethod
    def check_connection(self):
        """Verify an authorized platform connection."""
        raise NotImplementedError

    @abstractmethod
    def validate_content(self, content, media_path=None):
        """Check platform-specific publishing requirements."""
        raise NotImplementedError

    @abstractmethod
    def publish(self, content, media_path=None):
        """Publish only after the central approval gate authorizes it."""
        raise NotImplementedError

    @abstractmethod
    def check_publication(self, external_post_id):
        """Verify publication status with the platform."""
        raise NotImplementedError
