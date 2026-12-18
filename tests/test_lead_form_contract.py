from __future__ import annotations

import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "index.html").read_text(encoding="utf-8")
CLUSTER_JS = (ROOT / "uslugi" / "assets" / "cluster.js").read_text(encoding="utf-8")
RKO_INDEX = (ROOT / "rko" / "index.html").read_text(encoding="utf-8")
SERVICE_PAGES = sorted((ROOT / "uslugi").glob("*/index.html"))


class LeadFormContractTests(unittest.TestCase):
    def test_primary_and_fallback_endpoints_are_configured(self) -> None:
        for source in (INDEX, CLUSTER_JS):
            self.assertIn("https://wb.snezhko.ru/webhook/lead-form", source)
            self.assertNotIn("https://n8n.82-38-69-40.sslip.io/webhook/lead-form", source)
            self.assertNotIn("https://n8n.snezhko.store/webhook/lead-form", source)

    def test_rko_curator_lead_form_is_removed(self) -> None:
        self.assertNotIn("lead-form", RKO_INDEX)
        self.assertNotIn('id="curator"', RKO_INDEX)

    def test_success_requires_telegram_confirmation(self) -> None:
        for source in (INDEX, CLUSTER_JS):
            compact = source.replace(" ", "")
            self.assertIn("responseBody?.ok!==true", compact)
            self.assertIn("new AbortController()", source)
            self.assertIn("signal:controller.signal", compact)

    def test_payload_has_id_and_attribution(self) -> None:
        for source in (INDEX, CLUSTER_JS):
            for marker in (
                "lead_id:",
                "utm_source:",
                "utm_medium:",
                "utm_campaign:",
                "referrer:",
                "landing_path:",
            ):
                self.assertIn(marker, source)

    def test_success_screen_is_green_and_explicit(self) -> None:
        css = (ROOT / "uslugi" / "assets" / "cluster.css").read_text(encoding="utf-8")
        self.assertIn("Заявка отправлена", INDEX)
        self.assertIn("Заявка отправлена", CLUSTER_JS)
        self.assertIn(".form-success-screen", css)
        self.assertIn("var(--ok)", css)
        self.assertIn("color:#72d5a5", INDEX)

    def test_all_nine_service_forms_use_shared_submission_code(self) -> None:
        self.assertEqual(9, len(SERVICE_PAGES))
        for page in SERVICE_PAGES:
            source = page.read_text(encoding="utf-8")
            self.assertIn('class="lead-form form-grid"', source, page)
            self.assertIn('<script src="/uslugi/assets/cluster.js" defer></script>', source, page)

    def test_service_hub_routes_to_working_main_form(self) -> None:
        hub = (ROOT / "uslugi" / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="/#calculator"', hub)

    def test_trap_is_offscreen_and_not_focusable_in_every_form(self) -> None:
        for page in [ROOT / "index.html", *SERVICE_PAGES]:
            with self.subTest(page=page):
                source = page.read_text(encoding="utf-8")
                form = re.search(r"<form\b[^>]*>(.*?)</form>", source, re.S).group(1)
                self.assertEqual(form.count('name="company_url"'), 1)
                trap = re.search(r'<div ([^>]*)>\s*<input ([^>]*name="company_url"[^>]*)>', form)
                self.assertIsNotNone(trap)
                wrapper, field = trap.groups()
                for marker in ('aria-hidden="true"', "position:absolute", "left:-10000px"):
                    self.assertIn(marker, wrapper)
                for marker in ('tabindex="-1"', 'autocomplete="off"'):
                    self.assertIn(marker, field)
                self.assertNotIn("required", field)
                self.assertNotIn('minlength="10"', form)  # «Нужен бот» is valid.

    def test_both_handlers_include_anti_spam_metadata(self) -> None:
        for source in (INDEX, CLUSTER_JS):
            for marker in ("company_url:", "honeypot:", "form_loaded_at", "elapsed_ms:",
                           "performance.now()", "anti_spam:'v1'", "2500"):
                self.assertTrue(marker in source.replace(" ", ""), marker)

    def test_archived_pages_redirect_without_submission_code(self) -> None:
        for file in ("v2.html", "v3.html", "index-v1-backup.html", "index-v3-backup.html"):
            with self.subTest(file=file):
                source = (ROOT / file).read_text(encoding="utf-8")
                self.assertTrue('http-equiv="refresh" content="0;url=/"' in source)
                self.assertTrue('rel="canonical" href="https://snezhko.ru/"' in source)
                self.assertFalse("<form" in source or "/webhook/" in source)


if __name__ == "__main__":
    unittest.main()
