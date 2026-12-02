"""Runs the tutorial's Calibre templates through Calibre's real template engine.

Run it with Calibre's own Python:

    /Applications/calibre.app/Contents/MacOS/calibre-debug tests/calibre-template-smoke.py

It prints "ALL PASSED" and exits 0 when everything matches, or lists each
problem and exits 1.

Two things that matter if you edit this file:
- calibre-debug switches Python's `assert` statement off, so an assert here would
  never fail. Use check() instead.
- Templates must be run with SafeFormat and a book whose custom columns are fully
  described (see book() below). A plainer formatter cannot see custom columns and
  quietly answers "No such variable #name".
"""
import sys
from datetime import datetime
from pathlib import Path

from calibre.ebooks.metadata.book.base import Metadata
from calibre.ebooks.metadata.book.formatter import SafeFormat
from calibre.utils.date import utc_tz

ROOT = Path(__file__).resolve().parents[1]
ERROR_TEXT = "TEMPLATE ERROR"
DATATYPES = {"chapters": "int", "updated": "datetime", "words": "int", "kudos": "int", "hits": "int"}

problems = []
checks_run = 0


def check(label, actual, expected):
    global checks_run
    checks_run += 1
    if actual != expected:
        problems.append("%s\n    expected: %r\n    got:      %r" % (label, expected, actual))


def template(name):
    text = (ROOT / "code" / "calibre-column-templates" / name).read_text()
    return text[text.index("program:") :]


def book(tags=None, **values):
    """A book with the given Calibre tags and custom columns, e.g. book(status="Completed", chapters=9)."""
    metadata = Metadata("Template test")
    if tags is not None:
        metadata.tags = tags
    for number, (name, value) in enumerate(values.items(), 1):
        metadata.set_user_metadata(
            "#" + name,
            {
                "datatype": DATATYPES.get(name, "text"), "#value#": value, "#extra#": None,
                "label": name, "name": name, "kind": "field", "is_custom": True,
                "is_category": False, "is_csp": False, "is_editable": True,
                "is_multiple": {}, "is_multiple2": {}, "display": {},
                "rec_index": 20 + number, "colnum": number,
                "table": "custom_column_%d" % number, "column": "value",
                "link_column": "value", "category_sort": "value",
                "search_terms": ["#" + name],
            },
        )
    return metadata


def run(source, tags=None, **values):
    metadata = book(tags=tags, **values)
    return SafeFormat().safe_format(source, metadata, ERROR_TEXT, metadata)


def render(name, tags=None, **values):
    return run(template(name), tags=tags, **values)


# Chapter counts
check("one chapter", render("short_chapters.txt", chapters=1), "1 chapter")
check("several chapters", render("short_chapters.txt", chapters=12), "12 chapters")

# Status
# The template lists #status, #chapters and #updated as required, so every book here has all three.
# A column that exists but is empty is passed as None.
check("complete, one chapter", render("short_status_advanced.txt", status="Completed", chapters=1, updated=None), "✅")
check("complete, many chapters", render("short_status_advanced.txt", status="Completed", chapters=9, updated=None), "✅ 9ch")
check("in progress", render("short_status_advanced.txt", status="In-Progress", chapters=8, updated=None), "8ch")
check(
    "in progress and dormant",
    render(
        "short_status_advanced.txt",
        status="In-Progress",
        chapters=8,
        updated=datetime(2000, 1, 1, tzinfo=utc_tz),
    ),
    "😴 8ch",
)

# Column display formats used in Generate Cover's Custom text (it runs them through this same engine).
# Calibre's syntax is {#column:|prefix|suffix}: two pipes, and NO closing pipe after a suffix.
# Calibre trims spaces from the very start and end of the whole result, so the separator
# examples are checked inside a longer line, as on the tutorial pages.
filled = dict(short_words="34k", short_status="WIP", genre="Fluff")
empty = dict(short_words="", short_status="", genre="")
line = "{#short_words}{#short_status:| · |}{#genre:| · |}"
check("combined line, all filled", run(line, **filled), "34k · WIP · Fluff")
check("combined line, status and genre empty", run(line, short_words="34k", short_status="", genre=""), "34k")
check("suffix only", run("{#short_words:|| words}", **filled), "34k words")
check("suffix only, empty value", run("{#short_words:|| words}", **empty), "")
check("prefix and suffix", run("{#short_words:|Length: | words}", **filled), "Length: 34k words")
check("prefix and suffix, empty value", run("{#short_words:|Length: | words}", **empty), "")
# Calibre leaves a typed \n as two characters; Generate Cover later turns them into a line break.
check("new line marker kept for Generate Cover", run("{#genre:|Tags: \\n|}", **filled), "Tags: \\nFluff")
check("new line marker, empty value", run("{#genre:|Tags: \\n|}", **empty), "")

# AO3 category fallback
category_fallback = """program:
category = list_intersection(
    'Gen, F/F, F/M, M/M, Multi, Other',
    field('#ao3_category'),
    ','
);
if category then return category else return 'Gen' fi
"""
check("category fallback", run(category_fallback, ao3_category="M/M, Gen"), "Gen, M/M")

# Short word count. Expected answers follow the table in the template's own header:
# under 1000 -> "750w", 1000-9999 -> "6.5k", 10000 and up -> "34k".
# 9999 shows as "10k" because it rounds to one decimal place; that is the template's current behaviour.
for words, expected in [(None, ""), (750, "750w"), (999, "999w"), (1000, "1k"), (6500, "6.5k"),
                        (9999, "10k"), (10000, "10k"), (34000, "34k"), (120000, "120k")]:
    check("short_words, %r words" % (words,), render("short_words.txt", words=words), expected)

# Genre labels. Matching ignores case, and several genres can apply to one fic.
# "Hurt/Comfort" is Whump only. (Decided 2026-12-02: "comfort" was removed from the Fluff keywords,
# so a bare "Comfort" tag no longer counts as Fluff either.)
for tags, expected in [(["Fluff"], "Fluff"), (["FLUFF"], "Fluff"), (["whump"], "Whump"),
                       (["Hurt/Comfort"], "Whump"), (["hurt/comfort", "fluff"], "Fluff, Whump"),
                       (["Major Character Death"], "Angst"), (["Omegaverse"], "ABO"),
                       (["Fluff", "Angst"], "Fluff, Angst"), (["Something else"], ""), ([], "")]:
    check("genre, tags %r" % (tags,), render("genre.txt", tags=tags), expected)

# Likeability. The expected numbers are worked out by hand from the formula in the template:
# score = round((kudos squared x chapter factor x word factor / hits) x 100 / 1000)
#   100 kudos, 1000 hits, 30000 words, 5 chapters: 10000 x 2.2 x 1.15 / 1000 = 25.3 -> x100/1000 = 2.53 -> 3
#   1000 kudos, 5000 hits, 100000 words, 20 chapters: 1000000 x 3.5 x 1.3 / 5000 = 910 -> 91
check("likeability, small", render("likeability.txt", kudos=100, hits=1000, words=30000, chapters=5), "3")
check("likeability, large", render("likeability.txt", kudos=1000, hits=5000, words=100000, chapters=20), "91")
check("likeability, no kudos", render("likeability.txt", kudos=None, hits=1000, words=30000, chapters=5), "")
check("likeability, no hits", render("likeability.txt", kudos=100, hits=None, words=30000, chapters=5), "")
check("likeability, zero hits", render("likeability.txt", kudos=100, hits=0, words=30000, chapters=5), "")

# Basic short ship (reads #ship, picks the first slash relationship).
for ship, expected in [
    ("Sherlock Holmes/John Watson", "Johnlock"),
    ("John/Sherlock", "Johnlock"),
    ("Shane Hollander/Ilya Rozanov", "Hollanov"),
    ("Frodo & Sam, Sherlock Holmes/John Watson", "Johnlock"),
    ("X/Y, Sherlock Holmes/John Watson", "X/Y"),
    ("Unknown A/Unknown B", "Unknown A/Unknown B"),
    ("Frodo & Sam", "Gen"),
    ("", "Gen"),
]:
    check("short_ship_basic, #ship %r" % ship, render("short_ship_basic.txt", ship=ship), expected)

# Advanced short ship (the real file, reads #all_slashes first and #ship for older fics).
advanced = [
    (dict(all_slashes="Sherlock Holmes/John Watson, Shane Hollander/Ilya Rozanov", ship=""), "Johnlock, Hollanov"),
    (dict(all_slashes="Sherlock Holmes/John Watson, Sherlock Holmes/John Watson", ship=""), "Johnlock"),
    (dict(all_slashes="John/Sherlock, Sherlock/John", ship=""), "Johnlock"),
    (dict(all_slashes="A/B, C/D, E/F", ship=""), "A/B, C/D"),
    (dict(all_slashes="Sherlock Holmes/John Watson, Unknown One/Unknown Two, Shane Hollander/Ilya Rozanov", ship=""),
     "Johnlock, Unknown One/Unknown Two"),
    (dict(all_slashes="", ship="Sherlock Holmes/John Watson"), "Johnlock"),
    (dict(all_slashes="", ship=""), "Gen"),
]
for values, expected in advanced:
    check("short_ship_advanced, %r" % (values,), render("short_ship_advanced.txt", **values), expected)

if problems:
    print("FAILED: %d problem(s)" % len(problems))
    for problem in problems:
        print("  - " + problem)
    sys.exit(1)

print("ALL PASSED: %d checks" % checks_run)
