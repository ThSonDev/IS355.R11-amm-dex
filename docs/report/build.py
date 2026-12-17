"""Build bao-cao.docx from bao-cao.md with the kltn-docx skill, without modifying the skill.

Adds on top of the skill: UIT logo on both covers, place/date pinned to the page bottom, 14 pt body text,
Times New Roman everywhere (code included), boxed code blocks, native Word equations from $...$ / $$...$$.
Usage: python3 build.py [skill_dir]   (default skill dir: /mnt/Kioxia/Code/kltn-docx)
"""
import os, re, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = sys.argv[1] if len(sys.argv) > 1 else "/mnt/Kioxia/Code/kltn-docx"
sys.path.insert(0, SKILL)
sys.path.insert(0, HERE)
import kltn  # noqa: E402
import omml  # noqa: E402

LOGO = os.path.join(HERE, "..", "report-assets", "slides", "assets", "uit.png")
LOGO_CM = 4.5
FACULTY_MARK = "KHOA HỆ THỐNG THÔNG TIN"
# style id -> size in half-points; Normal is the body text
SIZES = {"Normal": 28, "Heading1": 32, "Heading2": 28, "Title": 32, "Caption": 26}
TNR = '<w:rFonts w:ascii="Times New Roman" w:eastAsia="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>'
CONSOLAS = '<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/>'
BOX = "<w:pBdr>" + "".join(f'<w:{s} w:val="single" w:sz="4" w:space="4" w:color="A6A6A6"/>'
                           for s in ("top", "left", "bottom", "right")) + "</w:pBdr>"
# frame anchored to the bottom margin of the cover page
BOTTOM = '<w:framePr w:w="8787" w:wrap="around" w:hAnchor="margin" w:vAnchor="margin" w:xAlign="center" w:yAlign="bottom"/>'
INLINE_MATH = re.compile(r"\$([^$]+)\$")


class Doc(kltn.Doc):
    def cover(self, second):
        start = len(self.body)
        super().cover(second)
        # logo after the faculty line of both covers: reuse figure(), drop its caption
        idx = next(i for i in range(start, len(self.body)) if FACULTY_MARK in self.body[i])
        tail = self.body[idx + 1:]
        del self.body[idx + 1:]
        saved = dict(self.cnt)
        self.figure("Logo UIT", LOGO, {"width": str(LOGO_CM), "border": "0"})
        self.body.pop()             # caption paragraph
        self.cnt = saved
        self.body.extend(tail)
        place = self.m("place_date")
        i = next(i for i in range(start, len(self.body)) if kltn.esc(place) in self.body[i])
        assert self.body[i].startswith("<w:p><w:pPr>"), self.body[i][:40]
        self.body[i] = self.body[i].replace("<w:pPr>", "<w:pPr>" + BOTTOM, 1)

    def para(self, text):
        t = text.strip()
        if t.startswith("$$") and t.endswith("$$"):
            self.p(f"<m:oMathPara>{omml.omath(t[2:-2])}</m:oMathPara>", '<w:jc w:val="center"/>')
        else:
            super().para(text)

    def runs(self, text, rpr=""):
        parts = INLINE_MATH.split(text)
        return "".join(omml.omath(x) if k % 2 else super(Doc, self).runs(x, rpr) for k, x in enumerate(parts))


def set_size(styles, sid, hp):
    m = re.search(r'<w:style [^>]*w:styleId="%s".*?</w:style>' % sid, styles, re.S)
    st = m.group(0)
    sz = f'<w:sz w:val="{hp}"/><w:szCs w:val="{hp}"/>'
    new = re.sub(r'<w:sz(?:Cs)? w:val="\d+"/>', "", st)
    if "<w:rPr>" not in new:
        return styles.replace(st, new.replace("</w:style>", f"<w:rPr>{sz}</w:rPr></w:style>"))
    # schema order inside rPr: sz/szCs come before highlight, u, effect, ..., lang
    rpr = re.search(r"<w:rPr>.*?</w:rPr>", new, re.S).group(0)
    after = re.search(r"<w:(?:highlight|u|effect|bdr|shd|fitText|vertAlign|rtl|cs|em|lang|eastAsianLayout|specVanish|oMath)\b", rpr)
    at = after.start() if after else len(rpr) - len("</w:rPr>")
    return styles.replace(st, new.replace(rpr, rpr[:at] + sz + rpr[at:]))


def postprocess(path):
    z = zipfile.ZipFile(path)
    files = {n: z.read(n) for n in z.namelist()}
    z.close()
    st = files["word/styles.xml"].decode("utf-8")
    for sid, hp in SIZES.items():
        st = set_size(st, sid, hp)
    # Times New Roman everywhere (no Tahoma, theme or monospace fonts) except the boxed code blocks
    st = re.sub(r"<w:rFonts [^>]*/>", TNR, st)
    st = re.sub(r'(w:styleId="Code".*?)' + re.escape(TNR), r"\1" + CONSOLAS, st, count=1, flags=re.S)
    # inline identifiers: plain Times text at the surrounding size
    st = re.sub(r'(w:styleId="InlineCode".*?)<w:sz w:val="\d+"/><w:szCs w:val="\d+"/>', r"\1", st, count=1, flags=re.S)
    st = re.sub(r'(w:styleId="Code".*?<w:pPr><w:keepLines/>)', r"\1" + BOX, st, count=1, flags=re.S)
    files["word/styles.xml"] = st.encode("utf-8")
    files["word/footer1.xml"] = re.sub(rb"<w:rFonts [^>]*/>", TNR.encode(), files["word/footer1.xml"])
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as out:
        for n, data in files.items():
            out.writestr(n, data)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    out = os.path.join(HERE, "bao-cao.docx")
    Doc(os.path.join(HERE, "bao-cao.md")).save(out)
    postprocess(out)
    st = zipfile.ZipFile(out).read("word/styles.xml").decode("utf-8")
    normal = re.search(r'w:styleId="Normal".*?</w:style>', st, re.S).group(0)
    assert '<w:sz w:val="28"/>' in normal, "Normal is not 14 pt"
    print("Normal = 14 pt OK")
