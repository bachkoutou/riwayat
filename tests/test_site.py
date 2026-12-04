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

    def test_our_other_projects_shows_tilawati_as_a_card_with_its_logo_before_the_footer(self):
        at = HTML.index('<section class="sister-projects">')
        self.assertLess(at, HTML.index("<footer>"))
        self.assertRegex(HTML[at:], r'^<section class="sister-projects">\s*<h2>مشاريعنا الأخرى</h2>\s*'
                         r'<a class="sister" href="https://bachkoutou.github.io/tilawati/"><img src="tilawati-icon.png"')
        self.assertTrue(os.path.getsize(os.path.join(ROOT, "site", "tilawati-icon.png")) > 1000)

if __name__ == "__main__":
    unittest.main()
