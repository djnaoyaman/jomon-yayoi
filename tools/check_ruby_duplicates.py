#!/usr/bin/env python3
"""Report an immediately repeated kana reading after an HTML ruby."""
import re
import sys
import unicodedata
from html.parser import HTMLParser
from pathlib import Path


PAREN_READING = re.compile(r"\s*[（(]([ぁ-ゖゝゞァ-ヺヽヾー・ 　]+)[）)]")


def normalized(value):
    value = unicodedata.normalize("NFKC", value)
    return "".join(chr(ord(c) - 96) if "ァ" <= c <= "ヶ" else c
                   for c in value if not c.isspace())


class RubyAudit(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.source = source
        self.lines = [0] + [m.end() for m in re.finditer("\n", source)]
        self.ruby = None
        self.in_rt = False
        self.matches = []
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag == "ruby":
            self.ruby = []
            self.in_rt = False
        elif tag == "rt" and self.ruby is not None:
            self.in_rt = True

    def handle_data(self, data):
        if self.in_rt:
            self.ruby.append(data)

    def handle_endtag(self, tag):
        if tag == "rt":
            self.in_rt = False
        if tag != "ruby" or self.ruby is None:
            return
        line, col = self.getpos()
        end = self.source.index(">", self.lines[line - 1] + col) + 1
        parenthesis = PAREN_READING.match(self.source, end)
        if (parenthesis and self.ruby
                and normalized("".join(self.ruby)) == normalized(parenthesis[1])):
            self.matches.append((line, col + 1, parenthesis.start(1) - 1,
                                 parenthesis.end(), parenthesis[1]))
        self.ruby = None
        self.in_rt = False


def main():
    root = Path(sys.argv[1]) if len(sys.argv) == 2 else Path(__file__).resolve().parents[1]
    count = files = 0
    for path in sorted(root.rglob("*.html")):
        if any(part.startswith(".") for part in path.relative_to(root).parts):
            continue
        files += 1
        for line, column, _, _, reading in RubyAudit(path.read_text(encoding="utf-8")).matches:
            count += 1
            print(f"{path.relative_to(root)}:{line}:{column}: repeated reading: {reading}")
    if files == 0:
        print("No HTML found.", file=sys.stderr)
        return 2
    print(f"{files} HTML pages checked; {count} repeated ruby readings.")
    return int(bool(count))


if __name__ == "__main__":
    raise SystemExit(main())
