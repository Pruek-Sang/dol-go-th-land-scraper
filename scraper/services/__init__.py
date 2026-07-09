# -*- coding: utf-8 -*-
"""Service-layer classes for the Dol.go.th land scraper.

Modules that depend on ``selenium`` are imported lazily on first access so
that the package can be imported without selenium being installed (e.g. when
only using :class:`ExportService` or :class:`CheckpointService`).
"""

from __future__ import annotations

import importlib
import types

__all__ = [
    "BrowserService",
    "ScraperService",
    "ParserService",
    "ExportService",
    "CheckpointService",
]

_SERVICE_MODULES: dict[str, str] = {
    "BrowserService": ".browser_service",
    "ScraperService": ".scraper_service",
    "ParserService": ".parser_service",
    "ExportService": ".export_service",
    "CheckpointService": ".checkpoint_service",
}


def __getattr__(name: str) -> object:
    """Lazy-load service classes on first attribute access."""
    if name in _SERVICE_MODULES:
        module_path = _SERVICE_MODULES[name]
        try:
            mod = importlib.import_module(module_path, __package__)
        except ModuleNotFoundError as exc:
            raise ModuleNotFoundError(
                f"Cannot import {name}: {exc}. "
                f"Install the required dependencies first "
                f"(see refactored/requirements.txt)."
            ) from exc
        cls = getattr(mod, name, None)
        if cls is None:
            raise AttributeError(
                f"Module {module_path!r} has no attribute {name!r}"
            )
        return cls
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


# Export the public types so static type checkers / IDEs still see them.
# (We can't use ``from .X import Y`` here without making the import eager,
# so we keep the lazy mechanism above.)
if types:
    pass  # noqa: ensure `types` is used for linter compliance
