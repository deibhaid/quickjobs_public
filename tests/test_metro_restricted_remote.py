#!/usr/bin/env python3
"""Hub-restricted remote (reside in City, ST) must not become Remote US nationwide."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

spec = importlib.util.spec_from_file_location("quickjobs_david", ROOT / "quickjobs.py")
mod = importlib.util.module_from_spec(spec)
sys.modules["quickjobs_david"] = mod
assert spec.loader is not None
spec.loader.exec_module(mod)

_OSCAR_JD_BOSTON = (
    "Work Location: This is a remote position, open to candidates who reside in: "
    "Boston, MA. You will be fully remote; however, our approach to work may adapt "
    "over time. Future models could potentially involve a hybrid presence at the "
    "hub office associated with your metro area. #LI-Remote"
)
_OSCAR_JD_SF = (
    "Work Location: This is a remote position, open to candidates who reside in: "
    "San Francisco, CA. You will be fully remote; however, our approach to work "
    "may adapt over time. #LI-Remote"
)


class MetroRestrictedRemoteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cfg = {"profile": {"home_zip": "00000", "local_radius_miles": 50}}

    def test_extracts_reside_in_places(self) -> None:
        places = mod.extract_remote_reside_in_places(_OSCAR_JD_BOSTON)
        self.assertEqual(places, ["Boston, MA"])
        places_sf = mod.extract_remote_reside_in_places(_OSCAR_JD_SF)
        self.assertEqual(places_sf, ["San Francisco, CA"])
        self.assertTrue(mod.description_has_metro_restricted_remote(_OSCAR_JD_BOSTON))

    def test_oscar_boston_not_nationwide_remote_us(self) -> None:
        job_loc, label = mod.classify_location_with_fallback(
            "Boston, Massachusetts, United States",
            "us",
            "",
            self.cfg,
            title="Senior Software Engineer, Cloud Infrastructure / SRE",
            description_text=_OSCAR_JD_BOSTON,
        )
        self.assertEqual(job_loc, "excluded")
        self.assertTrue(label and "Boston" in label)

        job = mod.Job(
            title="Senior Software Engineer, Cloud Infrastructure / SRE",
            company_id="oscar",
            company_name="Oscar Health",
            url="https://job-boards.greenhouse.io/oscar/jobs/7573018",
            loc=job_loc or "excluded",
            loc_label=label or "Boston, Massachusetts, United States",
            description_text=_OSCAR_JD_BOSTON,
        )
        self.assertFalse(mod.job_is_nationwide_us_remote(job, self.cfg))
        self.assertFalse(mod.job_is_remote_workable_from_home(job, self.cfg))

    def test_oscar_sf_not_nationwide_remote_us(self) -> None:
        job_loc, label = mod.classify_location_with_fallback(
            "San Francisco, California, United States",
            "us",
            "",
            self.cfg,
            title="Senior Software Engineer, Cloud Infrastructure / SRE",
            description_text=_OSCAR_JD_SF,
        )
        self.assertEqual(job_loc, "excluded")
        self.assertTrue(label and "San Francisco" in label)
        job = mod.Job(
            title="Senior Software Engineer, Cloud Infrastructure / SRE",
            company_id="oscar",
            company_name="Oscar Health",
            url="https://job-boards.greenhouse.io/oscar/jobs/7573019",
            loc=job_loc or "excluded",
            loc_label=label or "San Francisco, California, United States",
            description_text=_OSCAR_JD_SF,
        )
        self.assertFalse(mod.job_is_nationwide_us_remote(job, self.cfg))

    def test_true_nationwide_li_remote_still_remote_us(self) -> None:
        """City HQ + #LI-Remote without reside-in lock remains Remote US."""
        jd = "We are a remote-first team across the United States. #LI-Remote"
        job_loc, label = mod.classify_location_with_fallback(
            "New York, New York, United States",
            "us",
            "",
            self.cfg,
            title="Staff Engineer",
            description_text=jd,
        )
        self.assertEqual(job_loc, "remote")
        job = mod.Job(
            title="Staff Engineer",
            company_id="example",
            company_name="Example",
            url="https://example.com/job",
            loc="remote",
            loc_label=label or "Remote US",
            description_text=jd,
        )
        self.assertTrue(mod.job_is_nationwide_us_remote(job, self.cfg))


if __name__ == "__main__":
    unittest.main()
