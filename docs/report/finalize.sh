#!/usr/bin/env bash
# Update TOC/indexes/fields with LibreOffice headless and export bao-cao.pdf (Word is not available on Ubuntu).
# The .docx from build.py is left untouched; open it in Word and press Ctrl+A, F9 for Word-native field values.
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
DOCX="$DIR/${1:-bao-cao.docx}"
PROFILE="$(mktemp -d)"
trap 'rm -rf "$PROFILE"' EXIT
soffice -env:UserInstallation="file://$PROFILE" --headless --terminate_after_init
# Word equations become LibreOffice Math objects, which use Math's own defaults (Liberation Serif 12 pt):
# make them Cambria Math 14 pt, matching the docx
font() { echo "<node oor:name=\"$1\" oor:op=\"replace\"><prop oor:name=\"Name\"><value>Cambria Math</value></prop><prop oor:name=\"CharSet\"><value>0</value></prop><prop oor:name=\"Family\"><value>3</value></prop><prop oor:name=\"Pitch\"><value>2</value></prop><prop oor:name=\"Weight\"><value>5</value></prop><prop oor:name=\"Italic\"><value>$2</value></prop></node>"; }
MATH="<item oor:path=\"/org.openoffice.Office.Math/FontFormatList\">$(font Id1 2)$(font Id2 0)</item>"
for k in BaseSize:14 VariableFont:Id1 FunctionFont:Id2 NumberFont:Id2 TextFont:Id2 SerifFont:Id2; do
  MATH+="<item oor:path=\"/org.openoffice.Office.Math/StandardFormat\"><prop oor:name=\"${k%%:*}\" oor:op=\"fuse\"><value>${k#*:}</value></prop></item>"
done
sed -i "s|</oor:items>|$MATH</oor:items>|" "$PROFILE/user/registrymodifications.xcu"
cat > "$PROFILE/user/basic/Standard/Module1.xba" <<'XBA'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE script:module PUBLIC "-//OpenOffice.org//DTD OfficeDocument 1.0//EN" "module.dtd">
<script:module xmlns:script="http://openoffice.org/2000/script" script:name="Module1" script:language="StarBasic">
Sub Finalize(path As String, pdf As String)
  Dim a(0) As New com.sun.star.beans.PropertyValue
  a(0).Name = "Hidden" : a(0).Value = True
  doc = StarDesktop.loadComponentFromURL(ConvertToURL(path), "_blank", 0, a())
  For pass = 1 To 2
    idx = doc.getDocumentIndexes()
    For i = 0 To idx.getCount() - 1
      idx.getByIndex(i).update()
    Next i
  Next pass
  Dim p(0) As New com.sun.star.beans.PropertyValue
  p(0).Name = "FilterName" : p(0).Value = "writer_pdf_Export"
  doc.storeToURL(ConvertToURL(pdf), p())
  doc.close(True)
End Sub
</script:module>
XBA
# LibreOffice renders STYLEREF \s as the chapter title instead of its number: export from a copy where
# those fields are replaced by the number kltn.py already cached (Word handles the original fine).
python3 - "$DOCX" "$PROFILE/pdf.docx" <<'PY'
import re, sys, zipfile
src, dst = sys.argv[1:]
zin = zipfile.ZipFile(src)
with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
    for n in zin.namelist():
        data = zin.read(n)
        if n == "word/document.xml":
            data = re.sub(r'<w:r>(?:<w:rPr>(?:(?!</w:r>).)*?</w:rPr>)?<w:fldChar w:fldCharType="begin"/></w:r>'
                          r'<w:r>(?:(?!</w:r>).)*?<w:instrText[^>]*> STYLEREF 1 \\s </w:instrText></w:r>'
                          r'<w:r>(?:(?!</w:r>).)*?<w:fldChar w:fldCharType="separate"/></w:r>'
                          r'(<w:r>(?:(?!</w:r>).)*?</w:r>)'
                          r'<w:r>(?:(?!</w:r>).)*?<w:fldChar w:fldCharType="end"/></w:r>',
                          r'\1', data.decode("utf-8"))
            # LibreOffice also ignores the per-chapter reset (\s 1) of SEQ: pin each caption to its cached number
            data = re.sub(r'(<w:instrText[^>]*> SEQ (?:Hình|Bảng)) \\\* ARABIC \\s 1 (</w:instrText></w:r>'
                          r'<w:r>(?:(?!</w:r>).)*?<w:fldChar w:fldCharType="separate"/></w:r>'
                          r'<w:r>(?:(?!</w:r>).)*?<w:t[^>]*>)(\d+)(</w:t>)',
                          lambda m: f"{m.group(1)} \\r {m.group(3)} {m.group(2)}{m.group(3)}{m.group(4)}", data).encode("utf-8")
        if n == "word/numbering.xml":   # LibreOffice TOC breaks "Chương n.<tab>TITLE"; a space suffix renders cleanly
            data = data.replace(b'<w:lvlText w:val="Ch\xc6\xb0\xc6\xa1ng %1."/>', b'<w:suff w:val="space"/><w:lvlText w:val="Ch\xc6\xb0\xc6\xa1ng %1."/>')
        zout.writestr(n, data)
PY
soffice -env:UserInstallation="file://$PROFILE" --headless "macro:///Standard.Module1.Finalize(\"$PROFILE/pdf.docx\",\"${DOCX%.docx}.pdf\")"
ls -l "${DOCX%.docx}.pdf"
