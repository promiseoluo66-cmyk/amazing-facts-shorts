"""RED contract tests for rejecting unsafe SVG input before rasterization."""
import importlib
import unittest


class SVGSecurityTests(unittest.TestCase):
    def load_module(self):
        name = "scripts.stickman.character_svg.validation"
        try:
            return importlib.import_module(name)
        except ModuleNotFoundError as exc:
            self.fail(
                f"RED: expected SVG security module {name!r} is not implemented "
                f"(missing module: {exc.name})"
            )

    def test_validator_accepts_a_small_self_contained_svg_document(self):
        validation = self.load_module()
        safe_svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
            '<circle cx="50" cy="50" r="20" fill="#2577b8"/>'
            '</svg>'
        )
        self.assertIsNone(validation.validate_svg(safe_svg))

    def test_validator_rejects_scripts_external_images_event_handlers_and_xxe(self):
        validation = self.load_module()
        unsafe_documents = (
            '<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
            '<svg xmlns="http://www.w3.org/2000/svg"><image href="https://evil.example/a.png"/></svg>',
            '<svg xmlns="http://www.w3.org/2000/svg"><image href="//evil.example/a.png"/></svg>',
            '<svg xmlns="http://www.w3.org/2000/svg"><rect onload="alert(1)" width="2" height="2"/></svg>',
            '<svg xmlns="http://www.w3.org/2000/svg"><rect onclick="alert(1)" width="2" height="2"/></svg>',
            '<!DOCTYPE svg [<!ENTITY xxe SYSTEM "file:///etc/passwd">]>'
            '<svg xmlns="http://www.w3.org/2000/svg"><text>&xxe;</text></svg>',
        )
        for document in unsafe_documents:
            with self.subTest(document=document[:80]):
                with self.assertRaises(validation.SVGValidationError):
                    validation.validate_svg(document)

    def test_validator_rejects_malformed_xml_instead_of_passing_it_to_cairo(self):
        validation = self.load_module()
        with self.assertRaises(validation.SVGValidationError):
            validation.validate_svg("<svg><g></svg>")


if __name__ == "__main__":
    unittest.main()
