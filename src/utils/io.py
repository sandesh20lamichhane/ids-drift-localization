import os
from pathlib import Path

# Folder that holds src/ and data/ (the repo root, or MyDrive/PhD_IDS_research/shared in Colab).
# Set the THESIS_ROOT environment variable to override.
THESIS_ROOT = Path(os.environ.get("THESIS_ROOT", Path(__file__).resolve().parents[2]))

def path(*parts) -> Path:
    """Build paths anchored to thesis root."""
    return THESIS_ROOT.joinpath(*parts)
