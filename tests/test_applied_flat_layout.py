#!/usr/bin/env python3
"""Applied section is a flat date-sorted list with company brand column."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_qj():
    path = REPO_ROOT / "quickjobs.py"
    spec = importlib.util.spec_from_file_location("quickjobs_mod_applied", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


class TestAppliedFlatLayout(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.qj = _load_qj()

    def test_render_pipeline_section_is_flat_date_sorted(self) -> None:
        mod = self.qj
        cfg = {"companies": [], "profile": {"home_zip": "00000"}}
        jobs = [
            mod.Job(
                title="Older Role",
                company_id="acme",
                company_name="Acme",
                url="https://example.com/a",
                pipeline_status="applied",
                pipeline_applied_at="2026-05-01",
            ),
            mod.Job(
                title="Newer Role",
                company_id="beta",
                company_name="Beta",
                url="https://example.com/b",
                pipeline_status="applied",
                pipeline_applied_at="2026-07-20",
            ),
        ]
        results = [
            mod.CompanyResult(id="acme", name="Acme", label="Acme", section="matching", jobs=[]),
            mod.CompanyResult(id="beta", name="Beta", label="Beta", section="matching", jobs=[]),
        ]
        html = "\n".join(
            mod.render_pipeline_section(jobs, results, "≤50 mi from 00000", cfg, lazy=None)
        )
        self.assertNotIn("<h3>", html)
        self.assertNotIn("company-group", html)
        self.assertIn("job-applied-row", html)
        self.assertIn("job-applied-company-col", html)
        self.assertIn("job-company-brand", html)
        # Newer applied date appears before older.
        newer = html.find("Newer Role")
        older = html.find("Older Role")
        self.assertGreater(newer, 0)
        self.assertGreater(older, newer)

    def test_client_sorts_applied_panel_by_date(self) -> None:
        src = (REPO_ROOT / "quickjobs.py").read_text(encoding="utf-8")
        self.assertIn("function sortAppliedPanelByDate()", src)
        self.assertIn("job-applied-company-col", src)
        self.assertIn("grid-template-columns: 4.5rem 4.75rem minmax(0, 1fr)", src)
        self.assertNotIn(
            ".job.job-applied .job-company-brand {{ display: none; }}",
            src,
        )
        # Flat Applied must not hide the section for lack of company-group shells.
        self.assertIn("lazyPending", src)
        self.assertIn(".job-applied-row, .job.job-applied", src)
        self.assertIn(".job.job-applied .badge-col-loc {{ display: none !important; }}", src)

    def test_applied_status_move_awaits_lazy_mount(self) -> None:
        """Marking Applied must not lose the card to a lazy-section innerHTML race."""
        src = (REPO_ROOT / "quickjobs.py").read_text(encoding="utf-8")
        commit = src.split("async function commitPipelineStatusChange(", 1)[1].split(
            "function wirePipelineStatusSelects(", 1
        )[0]
        self.assertIn("await ensureAppliedSectionMounted()", commit)
        self.assertIn("placePipelineJobByKey(", commit)
        self.assertIn("function relocatePendingAppliedJobs()", src)
        self.assertIn("await mountExpandedLazySections()", src)
        mount_now = src.split("async function mountLazySectionNow(", 1)[1].split(
            "async function mountExpandedLazySections(", 1
        )[0]
        self.assertIn("const preserved = [];", mount_now)
        self.assertIn("relocatePendingAppliedJobs()", mount_now)
        relocate = src.split("function relocateAppliedJob(", 1)[1].split(
            "function restoreJobFromApplied(", 1
        )[0]
        # Class before date-row wrap so syncAppliedDateBadge does not unwrap.
        sync_i = relocate.find("syncJobPipelineUi(job, entry.status || '')")
        wrap_i = relocate.find("ensureAppliedDateRow(job)")
        self.assertGreater(sync_i, 0)
        self.assertGreater(wrap_i, sync_i)

    def test_applied_section_preview_limit(self) -> None:
        src = (REPO_ROOT / "quickjobs.py").read_text(encoding="utf-8")
        for needle in (
            "applied-section-limit-note",
            "APPLIED_SECTION_PREVIEW_LIMIT = 10",
            "function applyAppliedSectionLimit",
            "Displaying first 10 entries.",
            "applied-section-expand-link",
            "hidden-applied-limit",
            "panel.insertAdjacentElement('afterend', note)",
            "function appliedSectionIsExpanded()",
            "appliedSectionShowAll = false",
            "#applied-section-panel.is-collapsed + .applied-section-limit-note",
        ):
            self.assertIn(needle, src)
        # Static markup: panel before limit note (message under the preview rows).
        static_panel = 'data-lazy-section="applied"'
        static_note = (
            'id="applied-section-limit-note" class="applied-section-limit-note meta" hidden>'
        )
        panel_i = src.find(static_panel)
        note_i = src.find(static_note)
        self.assertGreater(panel_i, 0)
        self.assertGreater(note_i, panel_i)
        # Collapse Applied restores first-10; note only while section is open.
        collapse = src.split("function initSectionCollapse(", 1)[1].split(
            "function appliedSectionContentRoot(", 1
        )[0]
        self.assertIn("key === 'applied'", collapse)
        self.assertIn("appliedSectionShowAll = false", collapse)
        limit = src.split("function applyAppliedSectionLimit()", 1)[1].split(
            "function closeFooterAccordionPanels(", 1
        )[0]
        self.assertIn("appliedSectionIsExpanded()", limit)
        self.assertIn("sectionOpen", limit)

    def test_applied_cards_omit_location_badge(self) -> None:
        mod = self.qj
        job = mod.Job(
            title="Applied Role",
            company_id="acme",
            company_name="Acme",
            url="https://example.com/a",
            loc="remote",
            loc_label="Remote - US",
            pipeline_status="applied",
            pipeline_applied_at="2026-07-20",
        )
        html = mod.render_job(
            job,
            "≤50 mi from 00000",
            {"companies": [], "profile": {"home_zip": "00000"}},
            lazy=None,
            pool="applied",
            company=mod.CompanyResult(
                id="acme", name="Acme", label="Acme", section="matching", jobs=[]
            ),
        )
        self.assertIn("job-applied", html)
        self.assertNotIn("badge-loc", html)
        self.assertIn('<div class="badge-cell badge-col-loc"></div>', html)

    def test_applied_section_is_applied_and_screen_only(self) -> None:
        """Active returns to main listings; Rejected is omitted from Applied."""
        mod = self.qj
        cfg = {"companies": [], "profile": {"home_zip": "00000"}}
        live = mod.Job(
            title="Still Open",
            company_id="acme",
            company_name="Acme",
            url="https://example.com/active",
            loc="remote",
            pipeline_status="",
            pipeline_applied_at="2026-08-02",
        )
        applied = mod.Job(
            title="Applied Role",
            company_id="acme",
            company_name="Acme",
            url="https://example.com/applied",
            loc="remote",
            pipeline_status="applied",
            pipeline_applied_at="2026-08-03",
        )
        rejected = mod.Job(
            title="Rejected Role",
            company_id="acme",
            company_name="Acme",
            url="https://example.com/rejected",
            loc="remote",
            pipeline_status="rejected",
            pipeline_applied_at="2026-08-01",
        )
        co = mod.CompanyResult(
            id="acme",
            name="Acme",
            label="Acme",
            section="matching",
            jobs=[live, applied, rejected],
        )
        pipeline = {
            "https://example.com/active": {
                "status": "",
                "applied_at": "2026-08-02",
            },
            "https://example.com/applied": {
                "status": "applied",
                "applied_at": "2026-08-03",
            },
            "https://example.com/rejected": {
                "status": "rejected",
                "applied_at": "2026-08-01",
            },
        }
        collected = mod.collect_applied_history_jobs([co], pipeline, cfg)
        titles = [j.title for j in collected]
        self.assertEqual(titles, ["Applied Role"])
        self.assertTrue(mod.job_is_active_in_sections(live))
        self.assertFalse(mod.job_is_active_in_sections(applied))
        self.assertFalse(mod.job_is_active_in_sections(rejected))

        # Active + applied_at is a normal card, not an Applied flat row.
        active_html = mod.render_job(
            live, "≤50 mi from 00000", cfg, lazy=None, pool="matching", company=co
        )
        self.assertNotIn("job-applied-row", active_html)

        src = (REPO_ROOT / "quickjobs.py").read_text(encoding="utf-8")
        self.assertIn("function statusBelongsInAppliedSection(status)", src)
        place = src.split("function applyPipelineJobPlacement(", 1)[1].split(
            "function relocateAllPipelineJobs(", 1
        )[0]
        self.assertIn("statusBelongsInAppliedSection(st)", place)
        self.assertIn("st === 'rejected' || st === 'ghosted'", place)


if __name__ == "__main__":
    unittest.main()
