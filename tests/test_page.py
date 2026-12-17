import unittest

from check_page import ROOT, check_page


HTML = (ROOT / "index.html").read_text(encoding="utf-8")
ANIMATED = {".orbit", ".tiles"}
LINK = '<link rel="stylesheet" href="motion.css">'
ORBIT = '<div class="orbit" data-subject></div>'


class PageTests(unittest.TestCase):
    def test_equivalent_stylesheet_links(self):
        link = '<link rel><link rel="STYLESHEET" media="all" href="./motion.css">'
        check_page(HTML.replace(LINK, link), ANIMATED)

    def test_only_loaded_stylesheets_count(self):
        for replacement in (
            '<base href="missing/">' + LINK,
            '<base href="motion.css"><link rel="stylesheet">',
            LINK.replace('href=', 'href="missing.css" href='),
            LINK.replace('href=', 'type="text/plain" href='),
            LINK.replace('stylesheet', 'stylesheet ALTERNATE'),
            '<template>' + LINK + '</template>',
            '<noscript>' + LINK + '</noscript>',
        ):
            with self.subTest(replacement=replacement), self.assertRaises(ValueError):
                check_page(HTML.replace(LINK, replacement), ANIMATED)

    def test_subjects_belong_to_distinct_scenes(self):
        missing = HTML.replace(ORBIT, '')
        for marker in ('<footer>', '<div class="track">'):
            with self.subTest(marker=marker), self.assertRaises(ValueError):
                check_page(missing.replace(marker, ORBIT + marker), ANIMATED)

    def test_browser_class_tokens(self):
        for attr in ('class', 'class="orbit\u00a0extra"'):
            with self.subTest(attr=attr), self.assertRaises(ValueError):
                check_page(HTML.replace('class="orbit"', attr), ANIMATED)
