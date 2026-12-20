#!/usr/bin/env python3
"""Board status dropdown offers Active / Applied / Hide only."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_qj():
    path = REPO_ROOT / "quickjobs.py"
    spec = importlib.util.spec_from_file_location("quickjobs_mod_pipeline_select", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


class PipelineSelectStatusesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.qj = _load_qj()
        cls.src = (REPO_ROOT / "quickjobs.py").read_text(encoding="utf-8")

    def test_pipeline_statuses_are_applied_and_hide(self) -> None:
        self.assertEqual(self.qj.PIPELINE_STATUSES, ("applied", "pass"))

    def test_render_loop_uses_pipeline_statuses(self) -> None:
        # Same inline options loop as before; list is just shorter.
        self.assertIn("for val in PIPELINE_STATUSES:", self.src)
        self.assertNotIn("PIPELINE_SELECT_STATUSES", self.src)
        self.assertNotIn("def pipeline_status_options_html", self.src)
        self.assertIn('options = [\'<option value="">Active</option>\']', self.src)


if __name__ == "__main__":
    unittest.main()
