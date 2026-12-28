"""English has to be complete; every other language in web/languages may have gaps, but no mistakes."""
import ast
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parent.parent
FOLDER = ROOT / "web" / "languages"
PARTS = ("texts", "server", "suggestions")
PLACEHOLDER = re.compile(r"\{\w+\}")


def no_duplicates(pairs):
    keys = [key for key, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ValueError(f"Duplicate texts: {sorted({key for key in keys if keys.count(key) > 1})}")
    return dict(pairs)


def dictionary(code):
    return json.loads((FOLDER / f"{code}.json").read_text(), object_pairs_hook=no_duplicates)


LISTED = re.findall(r"^  '?([\w-]+)'?:'[^']+',$", (FOLDER / "list.js").read_text(), re.M)
ENGLISH, SERVER, SUGGESTIONS = (dictionary("en")[part] for part in PARTS)


class PageTexts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.texts, self.skip = set(), False

    def handle_starttag(self, tag, attrs):
        self.skip = tag in ("script", "style")
        self.texts |= {value for name, value in attrs if name in ("aria-label", "title", "placeholder") and value}

    def handle_endtag(self, tag):
        self.skip = False

    def handle_data(self, data):
        if not self.skip and data.strip():
            self.texts.add(data.strip())


class LanguageTests(unittest.TestCase):
    def test_page_texts_are_translated(self):
        page = PageTexts()
        page.feed((ROOT / "web" / "index.html").read_text())
        # The same in both languages: product name, examples and signs.
        same = {"home", ".", "lab", "home.lab", "HOME.LAB", "/", "0", "Enter", "🎬", "lab", "http://192.168.1.50:5000", "192.168.1.0/24", "https://192.168.1.2:8080"}
        self.assertEqual(page.texts - same - set(ENGLISH), set())

    def test_script_texts_are_translated(self):
        used = set()
        for name in ("app.js", "settings.js", "pwa.js"):
            source = (ROOT / "web" / name).read_text()
            used |= set(re.findall(r"\bt\('([^']+)'", source))
            for constant in ("GROUPS", "SYMBOLS", "LOG_TYPES"):
                line = re.search(rf"^const {constant} = (.*)$", source, re.M)
                used |= set(re.findall(r"'([^']+)'", line.group(1))) if line else set()
            for constant in ("ACCENTS", "TILE_SIZES"):
                line = re.search(rf"^const {constant} = (.*)$", source, re.M)
                used |= set(re.findall(r"\['([^']+)'", line.group(1))) if line else set()
        self.assertGreater(len(used), 200)
        self.assertEqual(used - set(ENGLISH), set())

    def test_no_german_text_bypasses_the_translation(self):
        for name in ("app.js", "settings.js", "pwa.js"):
            source = re.sub(r"\bt\('[^']+'", "", (ROOT / "web" / name).read_text())
            source = re.sub(r"^\s*//.*$|^const (GROUPS|LEGACY_GROUP|SYMBOLS|ACCENTS) = .*$|^function (groupIcon|suggestName)\b.*$", "", source, flags=re.M)
            self.assertEqual(re.findall(r"'[^'\n]*[äöüßÄÖÜ„][^'\n]*'", source), [], name)

    def test_server_messages_are_translated(self):
        messages = set()
        for path in (ROOT / "server").glob("*.py"):
            for node in ast.walk(ast.parse(path.read_text())):
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.startswith('{"error":'):
                    messages.add(json.loads(node.value)["error"])
                if isinstance(node, ast.Dict) and [key.value for key in node.keys if isinstance(key, ast.Constant)] == ["error"] and isinstance(node.values[0], ast.Constant):
                    messages.add(node.values[0].value)
                if not isinstance(node, ast.Call) or getattr(node.func, "id", "") not in ("ValueError", "AuthError", "Node64Error", "SwitchError") or not node.args:
                    continue
                for part in (node.args[0].body, node.args[0].orelse) if isinstance(node.args[0], ast.IfExp) else node.args[:1]:
                    if isinstance(part, ast.Constant):
                        messages.add(part.value)
                    elif isinstance(part, ast.JoinedStr):
                        numbers = iter(range(9))
                        messages.add("".join(piece.value if isinstance(piece, ast.Constant) else "{%d}" % next(numbers) for piece in part.values))
        # Internal errors that never reach the page.
        internal = {text for text in messages if re.match(r"(Invalid|Unsupported|No credential|enabled$|idle$)", text)}
        self.assertGreater(len(messages - internal), 50)
        self.assertEqual(messages - internal - set(SERVER), set())

    def test_suggested_tags_are_translated(self):
        source = (ROOT / "server" / "server.py").read_text()
        rows = re.findall(r'^    \(r?"[^"]+", "[^"]*", "[^"]+", "[^"]+", "[^"]+", "([^"]+)"\),$', source, re.M) + re.findall(r'tags="([^"]+)"', source)
        tags = {tag for row in rows for tag in row.split(", ")}
        same = {"Backup", "Proxmox", "Monitoring", "Docker", "Deployment", "NAS", "Video", "Repeater", "NVR", "ESP", "Sensor", "Smart Home", "LED", "Automation", "DNS", "Container", "Cloud", "Chat", "Proxy", "Domains", "Router", "Shelly"}
        self.assertGreater(len(tags), 30)
        self.assertEqual(tags - same - set(SUGGESTIONS), set())

    def test_every_listed_language_has_a_file(self):
        self.assertEqual(LISTED[:2], ["de", "en"])
        self.assertEqual(sorted(LISTED[1:]), sorted(path.stem for path in FOLDER.glob("*.json")))

    def test_language_files_have_no_mistakes(self):
        groups = re.findall(r"'([^']+)'", re.search(r"^const GROUPS = (.*)$", (ROOT / "web" / "app.js").read_text(), re.M).group(1))
        for code in LISTED[1:]:
            with self.subTest(language=code):
                own = dictionary(code)
                self.assertEqual(set(own) - set(PARTS), set())
                for part, english in zip(PARTS, (ENGLISH, SERVER, SUGGESTIONS)):
                    texts = own.get(part, {})
                    self.assertEqual(set(texts) - set(english), set(), "Texts that no longer exist")
                    for german, text in texts.items():
                        self.assertIsInstance(text, str, german)
                        if text:
                            self.assertEqual(sorted(PLACEHOLDER.findall(german)), sorted(PLACEHOLDER.findall(text)), german)
                shown = {own.get("texts", {}).get(group) or ENGLISH[group] for group in groups}
                self.assertEqual(len(shown), len(groups), "Two groups have the same name")

    def test_english_is_complete_and_others_report_their_progress(self):
        self.assertEqual([text for part in (ENGLISH, SERVER, SUGGESTIONS) for text, english in part.items() if not english], [])
        for code in LISTED[2:]:
            own = dictionary(code)
            missing = [english for part, texts in zip(PARTS, (ENGLISH, SERVER, SUGGESTIONS)) for german, english in texts.items() if not own.get(part, {}).get(german)]
            total = len(ENGLISH) + len(SERVER) + len(SUGGESTIONS)
            print(f"\n{code}: {total - len(missing)} of {total} texts translated" + "".join(f"\n  missing: {text}" for text in missing[:10]) + ("\n  …" if len(missing) > 10 else ""))


if __name__ == "__main__":
    unittest.main()
