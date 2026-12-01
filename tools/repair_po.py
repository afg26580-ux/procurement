"""Repair the English catalog: valid header, only reference comments kept."""

PO = "locale/en/LC_MESSAGES/django.po"

HEADER = '''msgid ""
msgstr ""
"Project-Id-Version: PMS Procurement\\n"
"Report-Msgid-Bugs-To: \\n"
"POT-Creation-Date: 2026-12-01 00:00+0000\\n"
"PO-Revision-Date: 2026-12-01 00:00+0000\\n"
"Last-Translator: PMS IT <it@pms.eg>\\n"
"Language-Team: English\\n"
"Language: en\\n"
"MIME-Version: 1.0\\n"
"Content-Type: text/plain; charset=UTF-8\\n"
"Content-Transfer-Encoding: 8bit\\n"
"Plural-Forms: nplurals=2; plural=(n != 1);\\n"'''

text = open(PO, encoding="utf-8").read()
blocks = [block for block in text.split("\n\n") if block.strip()]

out = [HEADER]
for block in blocks:
    if block.strip().startswith('msgid ""'):
        continue
    lines = block.split("\n")
    refs = [line for line in lines if line.startswith("#:")]
    body = [line for line in lines if not line.startswith("#")]
    if not body:
        continue
    out.append("\n".join(refs + body))

open(PO, "w", encoding="utf-8").write("\n\n".join(out) + "\n")
print("repaired:", len(out) - 1, "entries")
