#!/usr/bin/env python3
"""Cross-source same-role dedupe: ATS preferred over LinkedIn / WWR."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_qj():
    path = REPO_ROOT / "quickjobs.py"
    spec = importlib.util.spec_from_file_location("quickjobs_mod_same_role", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


class SameRoleDedupeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.qj = _load_qj()

    def test_source_rank_ats_beats_linkedin_and_wwr(self) -> None:
        qj = self.qj
        gh = qj.Job(
            title="Principal Engineer, Security",
            company_id="reddit",
            company_name="Reddit",
            url="https://job-boards.greenhouse.io/reddit/jobs/8399817",
        )
        li = qj.Job(
            title="Principal Engineer, Security",
            company_id="linkedin",
            company_name="Reddit",
            url="https://www.linkedin.com/jobs/view/1234567890/",
        )
        wwr = qj.Job(
            title="Principal Engineer, Security",
            company_id="weworkremotely",
            company_name="Reddit",
            url="https://weworkremotely.com/remote-jobs/reddit-principal-engineer-security",
        )
        self.assertLess(qj.job_listing_source_rank(gh), qj.job_listing_source_rank(li))
        self.assertLess(qj.job_listing_source_rank(li), qj.job_listing_source_rank(wwr))
        self.assertEqual(qj.job_listing_source_rank(gh), 10)

    def test_greenhouse_wins_over_wwr_same_role(self) -> None:
        qj = self.qj
        reddit = qj.CompanyResult(
            id="reddit",
            name="Reddit",
            label="Reddit",
            section="matching",
            source_group="company",
            jobs=[
                qj.Job(
                    title="Principal Engineer, Security",
                    company_id="reddit",
                    company_name="Reddit",
                    url="https://job-boards.greenhouse.io/reddit/jobs/8399817",
                    description_text="Full Greenhouse JD with requirements.",
                )
            ],
        )
        wwr = qj.CompanyResult(
            id="weworkremotely",
            name="We Work Remotely",
            label="We Work Remotely",
            section="aggregated",
            source_group="job_sites",
            jobs=[
                qj.Job(
                    title="Principal Engineer, Security",
                    company_id="weworkremotely",
                    company_name="Reddit",
                    url=(
                        "https://weworkremotely.com/remote-jobs/"
                        "reddit-principal-engineer-security"
                    ),
                    description_text="Short WWR blurb.",
                )
            ],
        )
        companies = [
            {"id": "reddit", "name": "Reddit", "source_group": "company"},
            {
                "id": "weworkremotely",
                "name": "We Work Remotely",
                "source_group": "job_sites",
            },
        ]
        removed = qj.dedupe_same_role_across_sources([reddit, wwr], companies)
        self.assertEqual(removed, 1)
        self.assertEqual(len(reddit.jobs), 1)
        self.assertEqual(len(wwr.jobs), 0)
        self.assertIn("greenhouse.io", reddit.jobs[0].url or "")

    def test_ats_wins_over_linkedin_same_role(self) -> None:
        qj = self.qj
        affirm = qj.CompanyResult(
            id="affirm",
            name="Affirm",
            label="Affirm",
            section="matching",
            source_group="company",
            jobs=[
                qj.Job(
                    title="Staff Software Engineer, Frontend",
                    company_id="affirm",
                    company_name="Affirm",
                    url="https://job-boards.greenhouse.io/affirm/jobs/111",
                    description_text="ATS body",
                )
            ],
        )
        linkedin = qj.CompanyResult(
            id="linkedin",
            name="LinkedIn",
            label="LinkedIn",
            section="aggregated",
            source_group="job_sites",
            jobs=[
                qj.Job(
                    title="Staff Software Engineer, Frontend",
                    company_id="linkedin",
                    company_name="Affirm",
                    url="https://www.linkedin.com/jobs/view/222/",
                    description_text="Guest card",
                )
            ],
        )
        companies = [
            {"id": "affirm", "name": "Affirm", "source_group": "company"},
            {"id": "linkedin", "name": "LinkedIn", "source_group": "job_sites"},
        ]
        removed = qj.dedupe_same_role_across_sources([affirm, linkedin], companies)
        self.assertEqual(removed, 1)
        self.assertEqual(len(affirm.jobs), 1)
        self.assertEqual(len(linkedin.jobs), 0)

    def test_distinct_titles_are_kept(self) -> None:
        qj = self.qj
        discord = qj.CompanyResult(
            id="discord",
            name="Discord",
            label="Discord",
            section="matching",
            source_group="company",
            jobs=[
                qj.Job(
                    title="Senior Software Engineer, Enterprise Platform",
                    company_id="discord",
                    company_name="Discord",
                    url="https://job-boards.greenhouse.io/discord/jobs/1",
                )
            ],
        )
        wwr = qj.CompanyResult(
            id="weworkremotely",
            name="We Work Remotely",
            label="We Work Remotely",
            section="aggregated",
            source_group="job_sites",
            jobs=[
                qj.Job(
                    title="Senior Software Engineer, Voice Platform",
                    company_id="weworkremotely",
                    company_name="Discord",
                    url=(
                        "https://weworkremotely.com/remote-jobs/"
                        "discord-senior-software-engineer-voice-platform"
                    ),
                )
            ],
        )
        removed = qj.dedupe_same_role_across_sources(
            [discord, wwr],
            [
                {"id": "discord", "name": "Discord"},
                {"id": "weworkremotely", "name": "We Work Remotely", "source_group": "job_sites"},
            ],
        )
        self.assertEqual(removed, 0)
        self.assertEqual(len(discord.jobs), 1)
        self.assertEqual(len(wwr.jobs), 1)

    def test_same_ats_identical_titles_kept(self) -> None:
        qj = self.qj
        affirm = qj.CompanyResult(
            id="affirm",
            name="Affirm",
            label="Affirm",
            section="matching",
            source_group="company",
            jobs=[
                qj.Job(
                    title="Staff Software Engineer",
                    company_id="affirm",
                    company_name="Affirm",
                    url="https://job-boards.greenhouse.io/affirm/jobs/111",
                ),
                qj.Job(
                    title="Staff Software Engineer",
                    company_id="affirm",
                    company_name="Affirm",
                    url="https://job-boards.greenhouse.io/affirm/jobs/222",
                ),
            ],
        )
        removed = qj.dedupe_same_role_across_sources(
            [affirm],
            [{"id": "affirm", "name": "Affirm"}],
        )
        self.assertEqual(removed, 0)
        self.assertEqual(len(affirm.jobs), 2)

    def test_careers_page_beats_wwr(self) -> None:
        qj = self.qj
        dropbox = qj.CompanyResult(
            id="dropbox",
            name="Dropbox",
            label="Dropbox",
            section="matching",
            source_group="company",
            jobs=[
                qj.Job(
                    title="Security Engineer, IAM",
                    company_id="dropbox",
                    company_name="Dropbox",
                    url="https://jobs.dropbox.com/listing/8328534?gh_jid=8328534",
                    description_text="Careers JD",
                )
            ],
        )
        wwr = qj.CompanyResult(
            id="weworkremotely",
            name="We Work Remotely",
            label="We Work Remotely",
            section="aggregated",
            source_group="job_sites",
            jobs=[
                qj.Job(
                    title="Security Engineer, IAM",
                    company_id="weworkremotely",
                    company_name="Dropbox",
                    url="https://weworkremotely.com/remote-jobs/dropbox-security-engineer-iam",
                )
            ],
        )
        removed = qj.dedupe_same_role_across_sources(
            [dropbox, wwr],
            [
                {"id": "dropbox", "name": "Dropbox"},
                {"id": "weworkremotely", "name": "We Work Remotely", "source_group": "job_sites"},
            ],
        )
        self.assertEqual(removed, 1)
        self.assertEqual(len(dropbox.jobs), 1)
        self.assertEqual(len(wwr.jobs), 0)


if __name__ == "__main__":
    unittest.main()
