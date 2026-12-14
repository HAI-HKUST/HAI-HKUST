"""Regression tests for the HAI-HKUST static site."""
import base64
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest
from unittest.mock import patch
from urllib.request import urlopen
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("hai_build", ROOT / "scripts/build.py")
site = importlib.util.module_from_spec(spec)
spec.loader.exec_module(site)


class SiteContracts(unittest.TestCase):
    def test_metadata_and_discovery(self):
        identity = site.site_identity(ROOT)
        urls = []
        for name in site.PAGES:
            source = (ROOT / name).read_text(encoding="utf-8")
            schema_text = re.search(r'<script type="application/ld\+json">(.*?)</script>', source)[1]
            schema = json.loads(schema_text)
            url = site.page_url(identity, name)
            self.assertEqual(schema["url"], url)
            self.assertEqual(schema["@id"], url)
            self.assertEqual(schema["isPartOf"]["url"], identity["origin"] + "/")
            digest = base64.b64encode(sha256(schema_text.encode()).digest()).decode()
            self.assertIn("'sha256-" + digest + "'", source)
            self.assertNotIn("'unsafe-inline'", source)
            self.assertNotIn("'unsafe-eval'", source)
            if name != "talk.html":
                self.assertIn(f'<link rel="canonical" href="{url}">', source)
                urls.append(url)
        generated = site.discovery(ROOT, identity)
        sitemap = ElementTree.fromstring(generated["sitemap.xml"])
        actual = [node.text for node in sitemap.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
        ids = re.findall(r"^\s+id:\s*'([^']+)'", (ROOT / "assets/js/talks-data.js").read_text(encoding="utf-8"), re.M)
        self.assertEqual(actual, urls + [identity["origin"] + "/talk.html?id=" + key for key in ids])
        self.assertEqual(len(actual), len(set(actual)))
        self.assertIn("Sitemap: " + identity["origin"] + "/sitemap.xml", generated["robots.txt"])

    def test_stale_metadata_is_rejected(self):
        path = ROOT / "team.html"
        read_text = Path.read_text
        with patch.object(
            Path,
            "read_text",
            lambda file, *args, **kwargs: read_text(file, *args, **kwargs).replace("og:title", "og:broken")
            if file == path
            else read_text(file, *args, **kwargs),
        ):
            with self.assertRaisesRegex(ValueError, "Stale SEO"):
                site.verify(ROOT)

    def test_pages_assets_translations(self):
        site.verify(ROOT)

    def test_missing_script_image_is_rejected(self):
        image = ROOT / "assets/images/brand/hai-hkust.png"
        is_file = Path.is_file
        with patch.object(Path, "is_file", lambda path: path != image and is_file(path)):
            with self.assertRaisesRegex(ValueError, "Invalid local reference"):
                site.verify(ROOT)

    def test_single_shared_layout(self):
        for name in site.PAGES:
            html = (ROOT / name).read_text(encoding="utf-8")
            with self.subTest(page=name):
                self.assertNotIn('<header class="site-header">', html)

    def test_stable_talk_ids(self):
        data = (ROOT / "assets/js/talks-data.js").read_text(encoding="utf-8")
        ids = re.findall(r"^\s+id:\s*'([^']+)'", data, re.M)
        self.assertGreaterEqual(len(ids), 2)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(re.findall(r"^\s+'zh-Hant':\s*\{", data, re.M)), len(ids))

    def test_no_manual_cache_versions(self):
        for page in site.PAGES:
            self.assertNotRegex((ROOT / page).read_text(encoding="utf-8"), r"\?v=[\w-]+")
        for js in (ROOT / "assets/js").glob("*.js"):
            self.assertNotRegex(js.read_text(encoding="utf-8"), r"\?v=[\w-]+")
        manifest = (ROOT / "assets/favicon/site.webmanifest").read_text(encoding="utf-8")
        self.assertNotRegex(manifest, r"\?v=[\w-]+")

    def test_build_output_and_preview_server(self):
        site.build()
        for name in (*site.PAGES, "robots.txt", "sitemap.xml", ".nojekyll"):
            self.assertTrue((site.OUTPUT / name).is_file(), f"Missing built file: {name}")
        with subprocess.Popen(
            [sys.executable, str(ROOT / "preview.py"), "--port", "0"],
            cwd=str(ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        ) as proc:
            try:
                url = None
                for line in proc.stdout:
                    match = re.search(r"http://127\.0\.0\.1:\d+/", line)
                    if match:
                        url = match.group(0)
                        break
                self.assertIsNotNone(url, "Preview server did not report a local URL")
                with urlopen(url, timeout=5) as response:
                    self.assertEqual(response.status, 200)
                    self.assertIn("text/html", response.headers.get("Content-Type", ""))
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=5)


if __name__ == "__main__":
    unittest.main()
