"""research-presentation shared library.

This package is internal to the skill. Public CLI entry points live in
``scripts/*.py`` and ``scripts/build_presentation.js``.
"""

from .errors import ResearchPresentationError

__all__ = ["ResearchPresentationError"]
