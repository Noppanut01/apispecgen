import os
from abc import ABC, abstractmethod
from apispecgen.models import RouteInfo

SKIP_DIRS = {"node_modules", "venv", ".venv", "__pycache__", ".git", ".tox", "dist", "build", "env"}


class BaseParser(ABC):
    def __init__(self, project_path: str, entry_files: list[str] | None = None):
        self.project_path = project_path
        self.entry_files = entry_files or []

    @abstractmethod
    def parse(self) -> tuple[list[RouteInfo], dict]:
        pass

    def find_source_files(self, extensions: tuple[str, ...]) -> list[str]:
        files = []
        for root, dirs, filenames in os.walk(self.project_path):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for f in filenames:
                if f.endswith(extensions):
                    files.append(os.path.join(root, f))
        return files
