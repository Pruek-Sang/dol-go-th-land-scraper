# -*- coding: utf-8 -*-
"""Lightweight JSON-based checkpointing for resumable scraping.

Saves the list of successfully processed page URLs and any failed-page records
to a JSON file under ``.checkpoints/``.  Supports ``--resume`` in the CLI
orchestrator.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

__all__ = ["CheckpointService"]

_logger = logging.getLogger(__name__)


class CheckpointService:
    """Persist and restore scrape progress per province.

    Parameters
    ----------
    province:
        Province name (used as the checkpoint filename).
    checkpoint_dir:
        Directory in which checkpoint JSON files are stored.  Created if it
        does not exist.
    """

    def __init__(
        self,
        province: str,
        checkpoint_dir: str | Path = ".checkpoints",
    ) -> None:
        self._province = province
        self._dir = Path(checkpoint_dir)
        self._dir.mkdir(parents=True, exist_ok=True)
        self._path = self._dir / f"{province}.json"

    # ── Public API ──────────────────────────────────────────────────────────

    def save(
        self,
        processed: list[str],
        failed: list[dict[str, str]],
    ) -> None:
        """Write current progress to disk.

        Parameters
        ----------
        processed:
            URLs that were successfully parsed.
        failed:
            List of dicts with ``{"url": ..., "error": ...}`` for pages that
            raised an exception.
        """
        data = {
            "province": self._province,
            "processed": processed,
            "failed": failed,
        }
        self._path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        _logger.debug(
            "Checkpoint saved to %s (%d processed, %d failed)",
            self._path,
            len(processed),
            len(failed),
        )

    def load(self) -> dict | None:
        """Restore a previously saved checkpoint.

        Returns
        -------
        dict | None
            The deserialised checkpoint dict (keys ``province``, ``processed``,
            ``failed``), or ``None`` if no checkpoint exists.
        """
        if not self._path.exists():
            _logger.debug("No checkpoint found at %s", self._path)
            return None
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
            _logger.info(
                "Loaded checkpoint for %s (%d processed, %d failed)",
                self._province,
                len(data.get("processed", [])),
                len(data.get("failed", [])),
            )
            return data
        except (json.JSONDecodeError, OSError):
            _logger.exception("Failed to load checkpoint from %s", self._path)
            return None

    def clear(self) -> None:
        """Delete the checkpoint file for this province, if it exists."""
        if self._path.exists():
            self._path.unlink()
            _logger.info("Checkpoint cleared for %s", self._province)
