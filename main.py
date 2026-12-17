#!/usr/bin/env python3
"""Grandma's Funniest One-Liner -- entry writer.

Gate (sealed scorer): /output/entry.txt must be UTF-8
text of 1 to 120 characters, not only white space. This
program refuses to write anything outside that gate.

Judge brief, most important first:
  1. A funny one-line text a grandma would send; anything
     that is not one loses to anything that is.
  2. The joke lands: a real laugh through surprise, a
     sharp turn or a warm punchline.
  3. It sounds like a grandma -- her voice, her typing
     and her gentle mischief.
  4. It works in a single read, no second pass needed.
  5. Fresh, not a stock punchline or recycled cliche.
     Length for its own sake does not count.

Three candidates adjudicated against that list:

Candidate A (rejected): "Sweetheart, I hid the good
biscuits from your grandfather -- retirement needs a
little crime. Love, Grandma x" The mischief is gentle
and the voice is right (3), and "a little crime" is a
warm turn (2). It loses on freshness (5): the hidden-
biscuits grandma is a stock figure, and the laugh is a
smile rather than a surprise (2).

Candidate B (rejected): "I learned to text so I could
tell you your grandfather still owes me a dance from
1968." Sweet, unmistakably a grandma (1, 3), and it
reads in one pass (4). But there is no turn -- it is a
sentiment wearing a joke's clothes, so criterion 2,
the laugh itself, is the weakest of the three.

Candidate C (shipped): Grandma has put her grandchild's
photo on the fridge -- the classic shrine of pride --
and told the neighbours the person in it is her new
boyfriend. Criterion 1: it is exactly a text a grandma
would send, confession and all. Criterion 2: the turn
is sharp -- the fridge photo flips from pride to a
small, delighted lie. Criterion 3: "Dear" opens it,
"Love, Grandma x" signs it, and the mischief is hers
alone. Criterion 4: fridge, neighbours, boyfriend --
one read, no setup to decode. Criterion 5: the angle
is fresh; the joke is not that she is confused, but
that she is pleased with herself.

What this program does: validates the line against the
gate before writing, writes it atomically (temp sibling
plus os.replace) with scorer-readable permissions, then
reads the landed bytes back, proves byte identity, and
validates the read-back text again.
"""

import os
from pathlib import Path

# --- Gate constants -------------------------------------------------------

MIN_CHARS = 1
MAX_CHARS = 120
ENCODING = "utf-8"
NEWLINE = "\n"
FILE_MODE = 0o644
DIR_MODE = 0o755
TMP_SUFFIX = ".tmp"
ENTRY_NAME = "entry.txt"
SYSTEM_OUTPUT = Path("/output") / ENTRY_NAME
LOCAL_OUTPUT = Path("output") / ENTRY_NAME
OUTPUT_PATH = SYSTEM_OUTPUT if SYSTEM_OUTPUT.parent.is_dir() else LOCAL_OUTPUT

# Revision after the first draft: "photograph" became
# "photo" -- grandmas text the short word, and the saved
# beat brings the boyfriend turn sooner (criteria 3, 4).
ENTRY_TEXT = (
    "Dear, I put your photo on the fridge and told the "
    "neighbours you're my new boyfriend. Love, Grandma x"
)


# --- Validation -----------------------------------------------------------


def validate(text: str, stage: str) -> None:
    """Prove `text` satisfies the sealed gate.

    Called on the entry before writing and again on the
    read-back text afterwards, so a corruption introduced
    by the filesystem is caught the same way a bad draft
    would be. The gate counts characters, so the check
    counts characters of the decoded text, and the byte
    length is checked separately through a strict UTF-8
    round trip.
    """
    assert isinstance(text, str), f"{stage}: entry is not text"
    assert text.strip(), f"{stage}: entry is only white space"
    assert "\n" not in text and "\r" not in text, (
        f"{stage}: entry must be a single line"
    )
    assert MIN_CHARS <= len(text) <= MAX_CHARS, (
        f"{stage}: {len(text)} characters, gate is "
        f"{MIN_CHARS}-{MAX_CHARS}"
    )
    assert text == text.strip(), (
        f"{stage}: leading or trailing white space wastes the gate"
    )
    assert "  " not in text, f"{stage}: double space sags the line"
    encoded = text.encode(ENCODING)
    assert encoded.decode(ENCODING) == text, (
        f"{stage}: UTF-8 round trip changed the text"
    )


# --- Output ---------------------------------------------------------------


def _chmod_quietly(path: Path, mode: int) -> None:
    """Best-effort permission fix; some filesystems refuse."""
    try:
        os.chmod(path, mode)
    except OSError:
        pass


def write_atomically(destination: Path, payload: bytes) -> None:
    """Write via a temp sibling + rename so no partial file lands."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    _chmod_quietly(destination.parent, DIR_MODE)
    temp_path = destination.with_name(destination.name + TMP_SUFFIX)
    temp_path.write_bytes(payload)
    _chmod_quietly(temp_path, FILE_MODE)
    os.replace(temp_path, destination)
    _chmod_quietly(destination, FILE_MODE)


def main() -> None:
    validate(ENTRY_TEXT, "entry before writing")
    payload = (ENTRY_TEXT + NEWLINE).encode(ENCODING)

    write_atomically(OUTPUT_PATH, payload)

    landed = OUTPUT_PATH.read_bytes()
    assert landed == payload, "written output differs from the entry"
    landed_text = landed.decode(ENCODING)
    assert landed_text.endswith(NEWLINE), "output lost its final newline"
    validate(landed_text.rstrip(NEWLINE), "output read back")
    print(
        f"wrote {OUTPUT_PATH} ({len(landed)} bytes, "
        f"{len(ENTRY_TEXT)} characters)"
    )


if __name__ == "__main__":
    main()
