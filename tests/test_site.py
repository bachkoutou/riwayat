import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ROOT, "site", "index.html"), encoding="utf-8") as f:
    HTML = f.read()


class TheProjectPage(unittest.TestCase):
    """People coming from Tilawati don't know who sent them: «how to join» gives the user's address (their decision,
    2026-12-04), and the page ends with Tilawati as a sister project."""

    def test_how_to_join_gives_an_address_to_ask_for_an_invitation(self):
        join = HTML[HTML.index('id="join"'):HTML.index("</section>", HTML.index('id="join"'))]
        self.assertIn('<a href="mailto:anis.berejeb@gmail.com">anis.berejeb@gmail.com</a>', join)

    def test_the_footer_links_to_tilawati_as_another_project(self):
        footer = HTML[HTML.index("<footer>"):HTML.index("</footer>")]
        self.assertIn('مشاريعنا الأخرى: <a href="https://bachkoutou.github.io/tilawati/">تلاوتي</a>', footer)


if __name__ == "__main__":
    unittest.main()
