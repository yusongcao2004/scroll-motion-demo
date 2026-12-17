import codecs
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from check_motion import motion_rules, read_css


FRAMES = "@keyframes turn { from { opacity: .8; } to { opacity: 1; } }"


def rules(body, frames=FRAMES):
    return motion_rules(frames + " .orbit {" + body + "}")


class MotionTests(unittest.TestCase):
    def test_shorthand_resets_earlier_longhands(self):
        with self.assertRaisesRegex(ValueError, "after the animation"):
            rules("animation-timeline: view(); animation: turn;")
        with self.assertRaisesRegex(ValueError, "automatic"):
            rules("animation-duration: auto; animation: turn 1s; animation-timeline: view();")
        self.assertIn(".orbit", rules(
            "animation: turn 1s; animation-duration: auto; animation-timeline: view();"
        ))

    def test_invalid_animation_values(self):
        for value in ("turn unknown", "turn turn", "turn linear ease", "turn -1s"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "single defined"):
                rules(f"animation: {value}; animation-timeline: view();")
        for timeline in ("view(unknown)", "view(x y)", "scroll(root self)"):
            with self.subTest(timeline=timeline), self.assertRaisesRegex(ValueError, "timeline"):
                rules(f"animation: turn; animation-timeline: {timeline};")

    def test_percentage_range(self):
        for stop in ("-1%", "101%"):
            with self.subTest(stop=stop), self.assertRaisesRegex(ValueError, "keyframe selector"):
                rules("animation: turn; animation-timeline: view();", FRAMES.replace("to {", stop + " {"))
        for stop in ("0%", ".5%", "100.0%"):
            with self.subTest(stop=stop):
                self.assertIn(".orbit", rules(
                    "animation: turn; animation-timeline: view();", FRAMES.replace("to {", stop + " {")
                ))

    def test_whitespace_and_optional_settings(self):
        for timeline in ("view( )", "scroll(root block)", "view(inline 10% auto)"):
            with self.subTest(timeline=timeline):
                self.assertEqual(rules(f"; animation: linear both turn;; animation-timeline: {timeline};"),
                                 {".orbit": {"opacity"}})

    def test_unicode_signature(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "motion.css"
            path.write_bytes(codecs.BOM_UTF8 + (ROOT / "motion.css").read_bytes())
            self.assertEqual(motion_rules(read_css(path)), motion_rules(read_css(ROOT / "motion.css")))
