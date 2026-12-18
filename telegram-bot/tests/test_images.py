import unittest
from urllib.parse import parse_qs, urlsplit

from telegram_bot.images import build_pollinations_url


class PollinationsUrlTests(unittest.TestCase):
    def test_encodes_prompt_and_includes_generation_options(self):
        url = build_pollinations_url("  city at night/blue  ", seed=1234)
        parsed = urlsplit(url)

        self.assertEqual(parsed.netloc, "image.pollinations.ai")
        self.assertEqual(parsed.path, "/prompt/city%20at%20night%2Fblue")
        self.assertEqual(
            parse_qs(parsed.query),
            {
                "width": ["768"],
                "height": ["768"],
                "model": ["flux"],
                "nologo": ["true"],
                "seed": ["1234"],
            },
        )

    def test_omits_seed_when_not_provided(self):
        parsed = urlsplit(build_pollinations_url("landscape"))
        self.assertNotIn("seed", parse_qs(parsed.query))


if __name__ == "__main__":
    unittest.main()
