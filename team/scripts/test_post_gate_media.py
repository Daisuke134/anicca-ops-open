"""RULE MEDIA-REQUIRED-SOCIAL (成田さん t5044u 2026-12-11): text-only Postiz posts are refused."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import post_gate as pg


def payload(image):
    return {"type": "now", "posts": [{"integration": {"id": "cmvv0yppi03iio91cax0bwmjx"},
            "value": [{"content": "hello", "image": image}], "settings": {"__type": "linkedin"}}]}


class TestMediaRequired(unittest.TestCase):
    def test_text_only_is_refused_before_any_other_check(self):
        with self.assertRaises(pg.Refused) as cm:
            pg.check_postiz_payload(payload([]), "grok-sanbo", "create", "https://example.com/w")
        self.assertIn("MEDIA-REQUIRED-SOCIAL", str(cm.exception))

    def test_schedule_without_media_is_refused(self):
        with self.assertRaises(pg.Refused):
            pg.check_postiz_payload(payload([]), "grok-sanbo", "schedule", "https://example.com/w")


if __name__ == "__main__":
    unittest.main()
