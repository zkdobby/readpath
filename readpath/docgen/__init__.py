"""Task generator: documents with a known reading path, drawn so content order is not the answer."""

from .layout import GENERATOR_VERSION, MODES, Task, make_task

__all__ = ["GENERATOR_VERSION", "MODES", "Task", "make_task"]
