"""Renderer contract only. A PLY file is not assumed to contain animation."""
from typing import TypedDict
class GaussianManifest(TypedDict):
    asset_url: str
    format: str
    driver: str
    time_unit: str
    capabilities: list[str]
# Implement a renderer against contracts/README.md before enabling it in TeacherStage.
