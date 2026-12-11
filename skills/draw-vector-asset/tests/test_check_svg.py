import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest

module_path = Path(__file__).parents[1] / "scripts/check_svg.py"
spec = importlib.util.spec_from_file_location("check_svg", module_path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class CheckSvgTests(unittest.TestCase):
    def check(self, content):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "asset.svg"
            data = content.encode()
            path.write_bytes(data)
            result = module.inspect_svg(path)
            self.assertEqual(path.read_bytes(), data)
            self.assertEqual(result["sha256"], hashlib.sha256(data).hexdigest())
            return result

    def test_valid_self_contained_icon_has_no_issues(self):
        result = self.check('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" aria-hidden="true"><defs><linearGradient id="g"/></defs><path fill="url(#g)" d="M2 2h20v20H2z"/></svg>')
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["issues"], [])

    def test_imported_active_and_external_content_is_detected(self):
        cases = [
            ('<script>alert(1)</script>', 'active_element'),
            ('<path onmouseover="alert(1)"/>', 'event_handler'),
            ('<image href="https://example.invalid/image.png"/>', 'external_resource'),
            ('<foreignObject><div/></foreignObject>', 'active_element'),
            ('<style>@import url(https://example.invalid/style.css);</style>', 'external_css'),
            ('<path style="fill:url(file:///tmp/other.svg)"/>', 'external_resource'),
            ('<animate attributeName="href" values="https://example.invalid/a.svg"/>', 'animated_resource'),
        ]
        for fragment, expected in cases:
            with self.subTest(fragment=fragment):
                result = self.check('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" aria-hidden="true">' + fragment + '</svg>')
                self.assertEqual(result["status"], "fail")
                self.assertIn(expected, [issue["code"] for issue in result["issues"]])

    def test_duplicate_and_unresolved_local_ids_fail(self):
        result = self.check('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" aria-hidden="true"><path id="same"/><path id="same" fill="url(#missing)"/></svg>')
        codes = [issue["code"] for issue in result["issues"]]
        self.assertIn("duplicate_id", codes)
        self.assertIn("unresolved_reference", codes)

    def test_root_canvas_and_namespace_are_checked(self):
        for content, code in [('<svg viewBox="0 0 24 24"/>', 'root_namespace'), ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 -1 24"/>', 'viewbox'), ('<svg xmlns="http://www.w3.org/2000/svg">', 'xml_parse')]:
            result = self.check(content)
            self.assertIn(code, [issue["code"] for issue in result["issues"]])

    def test_doctype_and_xml_stylesheet_are_rejected_without_loading(self):
        for content in ['<!DOCTYPE svg [<!ENTITY x SYSTEM "file:///tmp/unused">]><svg/>', '<?xml-stylesheet href="https://example.invalid/a.css"?><svg/>']:
            result = self.check(content)
            self.assertEqual(result["status"], "fail")
            self.assertIn("xml_directive", [issue["code"] for issue in result["issues"]])

    def test_informative_title_and_animation_report(self):
        result = self.check('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" role="img" aria-labelledby="t"><title id="t">test icon</title><path><animate attributeName="opacity" from="0" to="1" dur="1s"/></path></svg>')
        self.assertEqual(result["status"], "pass")
        self.assertTrue(result["animation_present"])
        self.assertFalse(result["visual_verified"])
        self.assertFalse(result["browser_executed"])

if __name__ == "__main__":
    unittest.main()
