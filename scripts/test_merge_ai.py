import json
import unittest
from merge_ai import build, parse


class TestBuild(unittest.TestCase):
    def setUp(self):
        self.src = dict(
            ink="\n".join(f"DOMAIN,h{i}.example.org" for i in range(250)),
            domains="\n".join(f"DOMAIN,h{i}.example.org" for i in range(40)),
            networks="\n".join(f"IP-CIDR,20.1.{i//256}.{i%256}/32,no-resolve" for i in range(512)),
            voice=json.dumps(dict(creationTime="2026-12-11T00:00:00Z", prefixes=[
                dict(ipv4Prefix=f"20.1.{i//256}.{i%256}/32") for i in range(512)])))

    def test_merge(self):
        manual = "DOMAIN,H1.example.org\nDOMAIN,manual.example.org\nURL-REGEX,https://example.org/"
        surge, clash = build(manual, self.src)
        for text in [surge, clash]:
            self.assertEqual(text.count("DOMAIN,h1.example.org"), 1)
            self.assertIn("DOMAIN,manual.example.org", text)
            self.assertIn("20.1.0.0/23,no-resolve", text)
        self.assertNotIn("URL-REGEX", clash)
        self.assertEqual((surge, clash), build(manual, self.src, surge))

    def test_bad_input(self):
        for key in self.src:
            with self.assertRaises(ValueError):
                build("", dict(self.src, **{key: ""}))
        with self.assertRaises(ValueError):
            build("", self.src, "# Voice: 2026-12-12 512")
        for rule in ["FINAL,DIRECT", "IP-CIDR,0.0.0.0/0", "DOMAIN,example.org,DIRECT"]:
            with self.assertRaises(ValueError):
                list(parse(rule))


if __name__ == "__main__":
    unittest.main()
