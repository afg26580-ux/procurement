"""Remove msgmerge fuzzy guesses (wrong copied translations) from the catalog."""

import re

PO = "locale/en/LC_MESSAGES/django.po"

blocks = [block for block in open(PO, encoding="utf-8").read().split("\n\n") if block.strip()]
out = []
untouched = 0
cleared = []

for block in blocks:
    lines = block.split("\n")
    frozen = any(line.startswith("#, fuzzy") for line in lines)
    lines = [line for line in lines if not line.startswith("#, fuzzy")]
    lines = [line for line in lines if not line.startswith("#|")]
    if not frozen:
        out.append("\n".join(lines))
        untouched += 1
        continue

    msgid = ""
    new_lines = []
    in_id = False
    for line in lines:
        if line.startswith("msgid "):
            msgid = line[6:].strip().strip('"')
            new_lines.append(line)
            in_id = True
            continue
        if line.startswith('"') and in_id:
            msgid += line.strip().strip('"')
            new_lines.append(line)
            continue
        if line.startswith("msgstr"):
            in_id = False
            new_lines.append('msgstr ""')
            continue
        if line.startswith('"'):
            continue
        new_lines.append(line)
    out.append("\n".join(new_lines))
    cleared.append(msgid)

open(PO, "w", encoding="utf-8").write("\n\n".join(out) + "\n")
print("cleared:", len(cleared))
for item in cleared:
    print(item)
