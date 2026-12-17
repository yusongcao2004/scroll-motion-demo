"""Verify that the checked stylesheets and subjects are the ones the page uses."""

from html.parser import HTMLParser
from pathlib import Path
import re
import sys
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from check_motion import motion_rules, read_css

HTML_TOKEN = re.compile(r"[^ \t\r\n\f]+")


class Page(HTMLParser):
    # These elements contain text when the browser has scripting enabled.
    CDATA_CONTENT_ELEMENTS = HTMLParser.CDATA_CONTENT_ELEMENTS + ("title", "textarea", "noscript")

    def __init__(self):
        super().__init__()
        self.stylesheets = []
        self.base = None
        self.scenes = []
        self.scene_tag = None
        self.scene_depth = 0
        self.template_depth = 0

    def handle_starttag(self, tag, attributes):
        if tag == "template":
            self.template_depth += 1
        if self.template_depth:
            return
        attrs = {}
        for name, value in attributes:
            attrs.setdefault(name, value or "")  # HTML uses the first occurrence.
        if tag in {"style", "script"} or "style" in attrs:
            raise ValueError("the demo keeps its styles in the linked CSS files")
        if tag == "base" and "href" in attrs and self.base is None:
            self.base = attrs["href"]
        if tag == "link":
            rel = HTML_TOKEN.findall(attrs.get("rel", "").lower())
            if "stylesheet" not in rel:
                return
            if (not attrs.get("href", "").strip() or "disabled" in attrs or "alternate" in rel
                    or attrs.get("media", "").strip().lower() not in {"", "all"}
                    or attrs.get("type", "").strip().lower() not in {"", "text/css"}):
                raise ValueError("the three stylesheets must load unconditionally")
            self.stylesheets.append(attrs["href"])
        if "data-subject" in attrs:
            if not self.scene_depth:
                raise ValueError("each subject must be inside a scene")
            classes = HTML_TOKEN.findall(attrs.get("class", ""))
            self.scenes[-1].append({"." + name for name in classes})
        if "data-scene" in attrs:
            if self.scene_depth:
                raise ValueError("scenes must be separate")
            self.scene_tag = tag
            self.scenes.append([])
        if tag == self.scene_tag:
            self.scene_depth += 1

    def handle_endtag(self, tag):
        if self.template_depth:
            if tag == "template":
                self.template_depth -= 1
        elif tag == self.scene_tag:
            self.scene_depth -= 1
            if not self.scene_depth:
                self.scene_tag = None


def check_page(source, animated):
    page = Page()
    page.feed(source)
    page.close()
    document = (ROOT / "index.html").as_uri()
    base = urljoin(document, page.base or "")
    expected = [urljoin(document, name) for name in ("layout.css", "motion.css", "reduced-motion.css")]
    if [urljoin(base, href) for href in page.stylesheets] != expected:
        raise ValueError("load layout.css, motion.css, then reduced-motion.css")

    if len(page.scenes) != 2 or any(len(subjects) != 1 for subjects in page.scenes):
        raise ValueError("each of the two scenes must contain one subject")
    matches = [subjects[0] & animated for subjects in page.scenes]
    if len(animated) != 2 or any(len(m) != 1 for m in matches) or set.union(*matches) != animated:
        raise ValueError("the two subjects must each match a different animated rule")


def main():
    layout = (ROOT / "layout.css").read_text(encoding="utf-8")
    layout = re.sub(r"/\*.*?\*/", "", layout, flags=re.DOTALL)
    if re.search(r"@(?:import|(?:-webkit-)?keyframes)\b|\b(?:animation|transition)[\w-]*\s*:", layout, re.I):
        raise ValueError("keep motion in the checked motion stylesheet")
    animated = set(motion_rules(read_css(ROOT / "motion.css")))
    check_page((ROOT / "index.html").read_text(encoding="utf-8"), animated)
    print("PASS: page loads both motion sheets in order and uses both animated selectors")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(f"FAIL: {error}")
