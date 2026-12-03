#!/usr/bin/env python3
"""AI compact copy must keep real duties; strip interview privacy / SPA chrome."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from preview_compact_copy import (  # noqa: E402
    classify_para,
    proposed_compact,
    strip_chrome,
)

REDDIT_PRIVACY_TAIL = (
    "Interviews will be recorded, transcribed and summarized by artificial intelligence (AI). "
    "You will have the opportunity to opt out of recording, transcription and summarization "
    "prior to any scheduled interviews. During the interview, we will collect the following "
    "categories of personal information: Identifiers, Professional and Employment-Related "
    "Information, Sensory Information (audio/video recording), and any other categories of "
    "personal information you choose to share with us."
)

REDDIT_JD = f"""
Reddit is a community of communities.

Reddit’s Platforms & Infrastructure organization builds and operates the compute behind Reddit.

What you’ll do: Guide security architecture and technical direction across product, infrastructure,
IT, and product engineering teams. Design and deliver security systems and improvements, including
work in areas such as access control, cloud and Kubernetes security, identity and access management,
observability, and CI/CD. Partner with teams on design reviews and threat modeling.

Who you might be: An experienced security or software engineer who has led technical work across a
large, complex organization. Skilled at securing systems across cloud infrastructure and Kubernetes.

Pay Transparency: This job posting may span more than one career level.

{REDDIT_PRIVACY_TAIL}
"""

EIGHTFOLD_SPA = (
    '{{"themeOptions": {{"foo": 1}}, "pcsxConfig": {{"bar": 2}}, '
    '"domain": "careers.dexcom.com", "configPath": "/x"}}'
)


class CompactCopyPrivacyTests(unittest.TestCase):
    def test_strip_chrome_cuts_interview_privacy_footer(self) -> None:
        cleaned = strip_chrome(REDDIT_JD)
        self.assertIn("What you’ll do", cleaned)
        self.assertIn("Kubernetes", cleaned)
        self.assertNotIn("opt out of recording", cleaned)
        self.assertNotIn("categories of personal information", cleaned)

    def test_strip_chrome_cuts_mid_paragraph_privacy(self) -> None:
        # Real Greenhouse text often glues the privacy sentence onto pay/EEO prose.
        glued = (
            "Mentor engineers across the organization. "
            "Pay Transparency: ranges vary. "
            "Interviews will be recorded, transcribed and summarized by AI. "
            "You will have the opportunity to opt out of recording."
        )
        cleaned = strip_chrome(glued)
        self.assertIn("Mentor engineers", cleaned)
        self.assertNotIn("opt out of recording", cleaned)
        self.assertNotIn("Interviews will be recorded", cleaned)

    def test_privacy_para_classified_as_fluff(self) -> None:
        self.assertEqual(classify_para(REDDIT_PRIVACY_TAIL), "fluff")

    def test_proposed_compact_keeps_reddit_duties_not_privacy(self) -> None:
        compact, meta = proposed_compact(REDDIT_JD)
        self.assertIn("Guide security architecture", compact)
        self.assertIn("Kubernetes", compact)
        self.assertNotIn("opt out of recording", compact)
        self.assertNotIn("categories of personal information", compact)
        self.assertGreaterEqual(meta.get("n_duty", 0), 1)

    def test_privacy_only_blob_does_not_become_duties(self) -> None:
        compact, _meta = proposed_compact(
            "What you’ll do:\n\n" + REDDIT_PRIVACY_TAIL + "\n\nWho you might be:\n"
        )
        self.assertNotIn("opt out of recording", compact)
        # Empty or near-empty is fine; must not ship privacy as the body.
        self.assertNotIn("Sensory Information", compact)


if __name__ == "__main__":
    unittest.main()
