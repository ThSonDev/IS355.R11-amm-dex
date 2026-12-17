"""Tiny LaTeX-subset -> OMML (native Word equation) converter for the report's formulas.

Supported: \\frac{}{}, \\sqrt{}, \\hat{}, \\text{}, \\left( \\right), ^ and _ (braced or one token),
Greek/operator macros in SYM, function names in FUNC. Nothing else: unknown macros raise.
"""
import re
from xml.sax.saxutils import escape

SYM = {"Delta": "Δ", "sigma": "σ", "eta": "η", "gamma": "γ", "mu": "μ", "ell": "ℓ", "cdot": "·", "times": "×",
       "geq": "≥", "leq": "≤", "approx": "≈", ",": "\u2009", ";": "\u2005", "qquad": "\u2003\u2003", " ": " ", "infty": "∞", "lt": "<", "gt": ">"}
FUNC = {"min", "max", "clamp"}
FONT = '<w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math"/><w:sz w:val="28"/><w:szCs w:val="28"/></w:rPr>'
TOK = re.compile(r"\\[A-Za-z]+|\\.|[{}^_]|\d+(?:\.\d+)?|\s+|.", re.S)   # a number is one token -> one run


def mr(text, plain=False, normal=False):
    # normal: ordinary upright text (\text{}); plain: upright math (numbers, operators, function names)
    sty = "<m:rPr><m:nor/></m:rPr>" if normal else '<m:rPr><m:sty m:val="p"/></m:rPr>' if plain else ""
    return f'<m:r>{sty}{FONT}<m:t xml:space="preserve">{escape(text)}</m:t></m:r>'


class _P:
    def __init__(self, tex):
        self.t = TOK.findall(tex)   # spaces kept: they matter inside \text{}, skipped everywhere else
        self.i = 0

    def skip(self):
        while self.i < len(self.t) and self.t[self.i].isspace():
            self.i += 1

    def peek(self):
        self.skip()
        return self.t[self.i] if self.i < len(self.t) else None

    def take(self, raw=False):
        if not raw:
            self.skip()
        self.i += 1
        return self.t[self.i - 1]

    def raw_group(self):            # text inside {...} kept literally (for \text)
        assert self.take() == "{"
        depth, out = 1, []
        while True:
            tk = self.take(raw=True)
            depth += (tk == "{") - (tk == "}")
            if depth == 0:
                return "".join(out)
            out.append(tk)

    def group(self):                # {...} or a single atom
        if self.peek() == "{":
            self.take()
            return self.seq("}")
        return self.atom()

    def atom(self):
        tk = self.take()
        if tk == "\\frac":
            return f"<m:f><m:num>{self.group()}</m:num><m:den>{self.group()}</m:den></m:f>"
        if tk == "\\sqrt":
            return f'<m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:deg/><m:e>{self.group()}</m:e></m:rad>'
        if tk == "\\hat":
            return f'<m:acc><m:accPr><m:chr m:val="\u0302"/></m:accPr><m:e>{self.group()}</m:e></m:acc>'
        if tk == "\\text":
            return mr(self.raw_group(), plain=True, normal=True)
        if tk == "\\left":
            op = self.take()
            inner = self.seq("\\right")
            cl = self.take()
            return f'<m:d><m:dPr><m:begChr m:val="{escape(op)}"/><m:endChr m:val="{escape(cl)}"/></m:dPr><m:e>{inner}</m:e></m:d>'
        if tk.startswith("\\"):
            name = tk[1:]
            if name in FUNC:    # Word renders m:func names upright; the next atom is the argument
                return f"<m:func><m:fName>{mr(name, normal=True)}</m:fName><m:e>{self.atom()}</m:e></m:func>"
            if name == "Delta" and self.peek() and len(self.peek()) == 1 and self.peek().isalpha():
                return mr("Δ" + self.take())   # Δx as one run: no gap between Δ and its variable
            if name in SYM:
                return mr(SYM[name], plain=not name.isalpha() or name in ("qquad", "cdot", "times", "geq", "leq", "approx", "infty", "lt", "gt"))
            raise ValueError(f"unsupported macro {tk}")
        if tk == "{":
            return self.seq("}")
        if tk in ("-", "*"):    # true minus and asterisk operator (LibreOffice garbles a plain "*")
            return mr({"-": "−", "*": "∗"}[tk], plain=True)
        return mr(tk, plain=not tk.isalpha())

    def seq(self, end=None):
        out = []
        while self.peek() is not None and self.peek() != end:
            base = self.atom()
            sub = sup = None
            while self.peek() in ("^", "_"):
                if self.take() == "^":
                    sup = self.group()
                else:
                    sub = self.group()
            if sub and sup:
                base = f"<m:sSubSup><m:e>{base}</m:e><m:sub>{sub}</m:sub><m:sup>{sup}</m:sup></m:sSubSup>"
            elif sup:
                base = f"<m:sSup><m:e>{base}</m:e><m:sup>{sup}</m:sup></m:sSup>"
            elif sub:
                base = f"<m:sSub><m:e>{base}</m:e><m:sub>{sub}</m:sub></m:sSub>"
            out.append(base)
        if end is not None:
            assert self.take() == end, f"missing {end}"
        return "".join(out)


def omath(tex):
    p = _P(tex)
    body = p.seq()
    assert p.peek() is None, "trailing input"
    return f"<m:oMath>{body}</m:oMath>"


if __name__ == "__main__":   # self-check
    x = omath(r"P_{\text{trade}} = \frac{1}{1+\eta}, \quad".replace(r", \quad", ""))
    assert "<m:f>" in x and "<m:sSub>" in x and ">trade<" in x
    assert "<m:rad>" in omath(r"\sqrt{x \cdot y} - 1000")
    assert "<m:d>" in omath(r"\left( a \right)")
    assert "> bp<" in omath(r"5\text{ bp}") and "∗" in omath(r"\eta^{*}")
    assert ">Δx<" in omath(r"\Delta x")
    assert ">1000<" in omath("1000") and ">0.25<" in omath("0.25")
    f = omath(r"\min\left( a, b \right)")
    assert f.startswith("<m:oMath><m:func><m:fName>") and "<m:d>" in f
    try:
        omath(r"\foo")
        raise SystemExit("unknown macro not rejected")
    except ValueError:
        pass
    print("omml ok")
