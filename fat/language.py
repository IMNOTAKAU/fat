"""Compile declarative .fat text to the study schemas accepted by the engine."""

import json
import math
import re
from typing import NoReturn

_TOKEN = re.compile(
    r"(?P<skip>\s+|#[^\r\n]*)"
    r'|(?P<string>"(?:[^"\\\r\n]|\\[^\r\n])*")'
    r"|(?P<word>[a-zA-Z_][a-zA-Z0-9_-]*(?:\.[a-zA-Z0-9_-]+)*)"
    r"|(?P<number>-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?)"
    r"|(?P<symbol>>=|[=>%,()/])"
    r"|(?P<invalid>.)"
)


class _Parser:
    def __init__(self, text, filename):
        self.filename = filename
        self.text = text
        self.tokens = (m for m in _TOKEN.finditer(text) if m.lastgroup != "skip")
        self.advance()

    def advance(self):
        token = next(self.tokens, None)
        if token is None:
            self.kind, self.value, self.pos = "end", "", len(self.text)
        else:
            self.kind, self.value, self.pos = token.lastgroup, token[0], token.start()
            if self.kind == "invalid":
                self.fail(f"unexpected character {self.value!r}")

    def fail(self, message) -> NoReturn:
        line = self.text.count("\n", 0, self.pos) + 1
        column = self.pos - self.text.rfind("\n", 0, self.pos)
        raise ValueError(f"{self.filename}:{line}:{column}: {message}")

    def accept(self, token):
        if self.value != token:
            return False
        self.advance()
        return True

    def expect(self, token):
        if not self.accept(token):
            self.fail(
                f"expected {token!r}, got {self.value!r}"
                if self.value
                else f"expected {token!r} at end of file"
            )

    def identifier(self):
        name = self.value
        if not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", name):
            self.fail("expected a lowercase identifier")
        self.advance()
        return name

    def string(self):
        if self.kind != "string":
            self.fail("expected a double-quoted string")
        try:
            value = json.loads(self.value)
            value.encode("utf-8")
        except ValueError:
            self.fail("invalid string or escape sequence")
        self.advance()
        return value

    def name(self):
        if self.kind != "word":
            return self.string()
        value = self.value
        self.advance()
        return value

    def integer(self):
        if self.kind != "number" or not self.value.isdigit():
            self.fail("expected an unsigned integer")
        try:
            n = int(self.value)
        except ValueError:
            self.fail("integer too large")
        self.advance()
        return n

    def operand(self):
        if self.kind != "number":
            return self.name()
        try:
            n = json.loads(self.value)
        except ValueError:
            self.fail("invalid number")
        if isinstance(n, float) and not math.isfinite(n):
            self.fail("expected a finite number")
        self.advance()
        return n

    def assumptions(self):
        items = []
        while self.accept("assume"):
            items.append(self.string())
        if not items:
            self.fail('expected assume "..."')
        return items

    def source(self, library):
        source = {"id": self.identifier()}
        if library:
            self.expect("using")
            source["kind"] = self.identifier()
        self.expect("url")
        source["url"] = self.string()
        files = {}
        while True:
            self.expect("file")
            filename = self.string()
            if filename in files:
                self.fail(f"duplicate file {filename!r}")
            self.expect("sha256")
            files[filename] = self.string()
            if not library:
                return {**source, "file": filename, "sha256": files[filename]}
            if self.value != "file":
                break
        return {**source, "files": files, "assumptions": self.assumptions()}

    def proportion(self):
        filters = {}
        if self.accept("where"):
            while True:
                column = self.name()
                if column in filters:
                    self.fail(f"duplicate filter {column!r}")
                self.expect("=")
                filters[column] = self.string()
                if not self.accept("and"):
                    break
        self.expect("share")
        self.expect("(")
        column = self.name()
        self.expect(">=")
        cutoff = self.value
        if not re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,6})?", cutoff):
            self.fail("expected an unsigned decimal cutoff")
        self.advance()
        self.expect(")")
        self.expect(">")
        percent = self.integer()
        self.expect("%")
        self.expect("minimum")
        return {
            "where": filters,
            "column": column,
            "at_least": cutoff,
            "above_pct": percent,
            "min_n": self.integer(),
        }

    def metric(self):
        if self.accept("share"):
            count = self.name()
            self.expect("/")
            total = self.name()
            self.expect(">")
            percent = self.integer()
            self.expect("%")
            return {"share_above_pct": [count, total, percent]}
        if self.accept("interval"):
            path = self.name()
            self.expect("above")
            self.expect("0")
            return {"interval_above_zero": path}
        if self.accept("survival"):
            return {"survival": self.name()}
        left = self.operand()
        self.expect(">")
        return {"greater": [left, self.operand()]}

    def claim(self, library):
        rule = {"id": self.identifier()}
        if library:
            rule["statement"] = self.string()
        if self.accept("all"):
            self.expect("(")
            children = [self.identifier()]
            while self.accept(","):
                children.append(self.identifier())
            self.expect(")")
            return {**rule, "all_of": children}
        self.expect("from")
        rule["source"] = self.identifier()
        return {**rule, **(self.metric() if library else self.proportion())}

    def parse(self):
        imports = set()
        while self.accept("import"):
            module = self.value
            if module not in ("Fatlib.Statistics", "Fatlib.Survival"):
                self.fail("expected Fatlib.Statistics or Fatlib.Survival")
            if module in imports:
                self.fail("duplicate import")
            imports.add(module)
            self.advance()
        library = self.accept("fatlib")
        if imports and not library:
            self.fail("imports require a fatlib collection")
        if library:
            spec = {"version": 2, "release": self.string()}
        else:
            self.expect("study")
            spec = {"version": 1, "assumptions": self.assumptions()}
        self.expect("source")
        sources = [self.source(library)]
        while self.accept("source"):
            sources.append(self.source(library))
        for source in sources:
            kind = source.get("kind")
            if (
                kind in ("statistics", "survival")
                and f"Fatlib.{kind.title()}" not in imports
            ):
                self.fail(f"missing import Fatlib.{kind.title()}")
        self.expect("claim")
        claims = [self.claim(library)]
        while self.accept("claim"):
            claims.append(self.claim(library))
        if self.kind != "end":
            self.fail(f"expected another claim or end of file, got {self.value!r}")
        return {**spec, "sources": sources, "claims": claims}


def compile_fat(text: str, filename: str = "<input>") -> dict:
    """Parse source text without reading data. evaluate() validates and runs the rules."""
    return _Parser(text, filename).parse()
