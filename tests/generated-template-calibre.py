"""Runs templates made by the ship generator through Calibre's real template engine.

Run it with Calibre's own Python (Calibre must be installed, and so must Node):

    /Applications/calibre.app/Contents/MacOS/calibre-debug tests/generated-template-calibre.py

It prints "ALL PASSED" and exits 0 when everything matches, or lists each
problem and exits 1.

Why this file raises errors by hand instead of using `assert`: calibre-debug
switches Python's assert statement off, so an assert here would never fail.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

from calibre.ebooks.metadata.book.base import Metadata
from calibre.ebooks.metadata.book.formatter import SafeFormat

ROOT = Path(__file__).resolve().parents[1]
GENERATOR = ROOT / "assets" / "js" / "ship-generator.js"
LIMIT = 32767

def find_node():
    """Return the first Node that actually runs. Calibre can see a different PATH than a terminal does."""
    candidates = [shutil.which("node"), "/opt/homebrew/bin/node", "/usr/local/bin/node"]
    candidates += sorted(str(p) for p in (Path.home() / ".nvm" / "versions" / "node").glob("*/bin/node"))[::-1]
    for candidate in candidates:
        if not candidate or not Path(candidate).exists():
            continue
        try:
            if subprocess.run([candidate, "--version"], capture_output=True).returncode == 0:
                return candidate
        except OSError:
            continue  # for example, a copy built for a different kind of Mac chip
    return None


NODE = find_node()
if not NODE:
    print("FAILED: no working Node was found, so templates cannot be generated.")
    sys.exit(1)

# Ships used for the main checks. Several are deliberately awkward.
ROWS = [
    {"pairing": "Sherlock Holmes/John Watson", "shortName": "Johnlock", "aliases": ["John/Sherlock", "Sherlock/John"]},
    {"pairing": "Shane Hollander/Ilya Rozanov", "shortName": "Hollanov", "aliases": []},
    {"pairing": "A/B/C", "shortName": "Triad", "aliases": []},
    {"pairing": "A/B", "shortName": "Pair", "aliases": []},
    {"pairing": "Steve Harrington/Eddie Munson", "shortName": "Steddie", "aliases": ["Eddie Munson/Steve Harrington"]},
    {"pairing": "J. Edgar Hoover/Clyde Tolson (RPF)", "shortName": "Edgar+Clyde", "aliases": []},
    {"pairing": "Nick O'Malley/Kit", "shortName": "Nick's", "aliases": []},
    {"pairing": "X/Y", "shortName": 'Say "hi"', "aliases": []},
]

# (#all_slashes, #ship, #ao3_category) -> expected cover text for:
# [2 ships, 3 ships, 2 ships with the AO3 category fallback].
# These answers came from the previous if/elif generator run in Calibre, so they
# prove the compact format behaves exactly as the old one did.
CASES = [
    (("Sherlock Holmes/John Watson, Shane Hollander/Ilya Rozanov", "", ""), ["Johnlock, Hollanov", "Johnlock, Hollanov", "Johnlock, Hollanov"]),
    (("sherlock holmes/john watson, Sherlock Holmes/John Watson, Eddie Munson/Steve Harrington", "", ""), ["Johnlock, Steddie", "Johnlock, Steddie", "Johnlock, Steddie"]),
    (("John/Sherlock, Sherlock/John, A/B/C, A/B", "", ""), ["Johnlock", "Johnlock, Triad", "Johnlock"]),
    (("J. Edgar Hoover/Clyde Tolson (RPF), X/Y", "", ""), ["Edgar+Clyde, Say \"hi\"", "Edgar+Clyde, Say \"hi\"", "Edgar+Clyde, Say \"hi\""]),
    (("Nick O'Malley/Kit, Unknown One/Unknown Two", "", ""), ["Nick's, Unknown One/Unknown Two", "Nick's, Unknown One/Unknown Two", "Nick's, Unknown One/Unknown Two"]),
    (("Rando/Person, Other/Thing, Third/Pair", "", ""), ["Rando/Person, Other/Thing", "Rando/Person, Other/Thing, Third/Pair", "Rando/Person, Other/Thing"]),
    (("", "Rando/Person", ""), ["Rando/Person", "Rando/Person", "Rando/Person"]),
    (("", "A/B, C/D", ""), ["Pair", "Pair", "Pair"]),
    (("", "Johnlock, Hello", ""), ["Gen", "Gen", "Gen"]),
    (("Frodo & Sam, Gandalf", "", ""), ["Frodo & Sam, Gandalf", "Frodo & Sam, Gandalf", "Frodo & Sam, Gandalf"]),
    (("", "", ""), ["Gen", "Gen", "Gen"]),
    (("", "", "M/M, Gen"), ["Gen", "Gen", "Gen, M/M"]),
    (("Frodo & Sam", "", "F/F"), ["Frodo & Sam", "Frodo & Sam", "Frodo & Sam"]),
]


def generate(rows, limit, category=False):
    script = (
        "global.window={};global.document={getElementById:()=>null};"
        "require(process.argv[1]);"
        "const o=JSON.parse(require('fs').readFileSync(0,'utf8'));"
        "process.stdout.write(window.FFFShipGeneratorCore.generateTemplate(o.rows,o.limit,o.options));"
    )
    options = {"categoryFallback": True, "categoryColumn": "#ao3_category"} if category else {}
    result = subprocess.run(
        [NODE, "-e", script, str(GENERATOR)],
        input=json.dumps({"rows": rows, "limit": limit, "options": options}),
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print("FAILED: Node could not generate a template:\n" + result.stderr)
        sys.exit(1)
    return result.stdout


def book(all_slashes, ship, category):
    metadata = Metadata("Template test")
    values = (("all_slashes", all_slashes), ("ship", ship), ("ao3_category", category))
    for number, (name, value) in enumerate(values, 1):
        metadata.set_user_metadata(
            "#" + name,
            {
                "datatype": "text", "#value#": value, "#extra#": None, "label": name, "name": name,
                "kind": "field", "is_custom": True, "is_category": False, "is_csp": False,
                "is_editable": True, "is_multiple": {}, "is_multiple2": {}, "display": {},
                "rec_index": 20 + number, "colnum": number, "table": "custom_column_%d" % number,
                "column": "value", "link_column": "value", "category_sort": "value",
                "search_terms": ["#" + name],
            },
        )
    return metadata


def render(template, all_slashes="", ship="", category=""):
    metadata = book(all_slashes, ship, category)
    return SafeFormat().safe_format(template, metadata, "TEMPLATE ERROR", metadata)


problems = []


def check(label, actual, expected):
    if actual != expected:
        problems.append("%s\n    expected: %r\n    got:      %r" % (label, expected, actual))


# 1. Small awkward list: 2 ships, 3 ships, and with the category fallback.
templates = [generate(ROWS, 2), generate(ROWS, 3), generate(ROWS, 2, category=True)]
names = ["2 ships", "3 ships", "category fallback"]
for template, name in zip(templates, names):
    if len(template) > LIMIT:
        problems.append("%s template is %d characters, over Calibre's limit" % (name, len(template)))
for inputs, expected in CASES:
    for template, name, want in zip(templates, names, expected):
        check("%s, input %r" % (name, inputs), render(template, *inputs), want)

# 2. A large list: 200 ships with 2 alternative names each must fit and still match correctly.
big_rows = [
    {
        "pairing": "Firstname%d Lastname%d/Othername%d Surname%d" % (i, i, i, i),
        "shortName": "Ship%d" % i,
        "aliases": ["Othername%d/Firstname%d" % (i, i), "Othername%d Surname%d/Firstname%d Lastname%d" % (i, i, i, i)],
    }
    for i in range(200)
]
big = generate(big_rows, 2)
if len(big) > LIMIT:
    problems.append("200-ship template is %d characters, over Calibre's limit of %d" % (len(big), LIMIT))
check("big list, full name", render(big, "Firstname5 Lastname5/Othername5 Surname5"), "Ship5")
check("big list, short alias", render(big, "Othername7/Firstname7"), "Ship7")
check("big list, reversed alias", render(big, "Othername199 Surname199/Firstname199 Lastname199"), "Ship199")
check("big list, two ships", render(big, "Firstname0 Lastname0/Othername0 Surname0, Othername1/Firstname1, Firstname2 Lastname2/Othername2 Surname2"), "Ship0, Ship1")
check("big list, unknown ship passes through", render(big, "Nobody/Known"), "Nobody/Known")

if problems:
    print("FAILED: %d problem(s)" % len(problems))
    for problem in problems:
        print("  - " + problem)
    sys.exit(1)

print("ALL PASSED: %d inputs x 3 templates, plus a 200-ship list (%d characters)." % (len(CASES), len(big)))
