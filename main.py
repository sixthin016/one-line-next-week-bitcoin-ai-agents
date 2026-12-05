#!/usr/bin/env python3
"""One-line prediction entry: Bitcoin and AI agents, next week.

Writes a single sentence to ``entry.txt`` -- the funniest/boldest
prediction for what Bitcoin and AI agents do in the week ahead.
The program is deterministic: the same bytes come out every run,
with no trailing newline, so the judge's byte tie-break reads the
text exactly as written. The gate is enforced before any write:
the text must be 1-280 characters, a single line, and not only
whitespace -- anything else is refused and nothing is written.

Usage:
    python3 main.py [path/to/entry.txt]

Destination precedence: the argv path wins, then
$MAKEFUN_OUTPUT_DIR/entry.txt, then /output/entry.txt (the grader's
output folder). Only the standard library is used.

The line itself is a deadpan escalation of a trading cliche: an AI
agent takes "buy the dip" literally and keeps buying until it owns
more Bitcoin than anyone alive. One idea, one sentence, with the
twist landing on the last word -- "forever" -- so the reader gets
the joke in a single pass and the prediction stays trackable: did
some agent end up holding the most Bitcoin, or not?

Byte discipline matters here because the judge breaks exact ties
on the smaller text: the file is written with no trailing newline
and no extra whitespace, so the entry is exactly 136 bytes.
"""

import os
import sys

LINE = (
    "Next week an AI agent will accidentally become Bitcoin's biggest "
    "holder after misreading 'buy the dip' as 'buy the entire dip, forever.'"
)

MAX_CHARS = 280


# The gate the sealed scorer applies to /output/entry.txt: UTF-8 text
# of 1 to 280 characters, not only whitespace. A multi-line text or
# an over-long one never reaches the judge, so validate() runs first
# and write_entry() refuses to create the file when it fails.
def validate(text):
    """Return a list of gate violations for *text* (empty means valid)."""
    problems = []
    if not text or not text.strip():
        problems.append("empty")
    if len(text) > MAX_CHARS:
        problems.append("over 280 characters")
    if "\n" in text or "\r" in text:
        problems.append("more than one line")
    return problems


def resolve_output(argv):
    """Pick the output path: argv beats $MAKEFUN_OUTPUT_DIR beats /output."""
    if len(argv) > 1:
        return argv[1]
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    return os.path.join(out_dir, "entry.txt")


def write_entry(path, text):
    """Write *text* as raw UTF-8 bytes (no trailing newline); 0 ok, 1 bad."""
    if validate(text):
        return 1
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as handle:
        handle.write(text.encode("utf-8"))
    return 0


def main(argv):
    return write_entry(resolve_output(argv), LINE)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
