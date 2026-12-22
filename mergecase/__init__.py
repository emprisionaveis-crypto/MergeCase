"""Find file and folder names that can collide after a Git merge."""
from .paths import analyze, classify
__all__ = ["analyze", "classify"]
__version__ = "0.1.0"
