"""Fill empty English translations for the tender-cycle vocabulary."""

PO = "locale/en/LC_MESSAGES/django.po"

TRANSLATIONS = {
    "الاسم": "Name",
    "عضو فريق": "Team member",
    "أعضاء الفريق": "Team members",
    "مغلق": "Closed",
    "منشئ السجل": "Record creator",
    "تابع الطلبات والاعتمادات والالتزامات المالية مع كل مورد في مكان واحد.": (
        "Follow requests, approvals and committed value with every vendor in one place."
    ),
    "إسم المنفذ": "Executor name",
    "إسم المتابع": "Follow-up officer",
    "نوع لجنة البت": "Tender committee type",
    "مدة الطرح بالأيام": "Tender period (days)",
    "الموازنة": "Budget",
    "موقف أمر التوريد": "Purchase order status",
    "توريدات عمومية": "General supplies",
    "المواصفات الفنية": "Technical specifications",
    "صورة من طلب المهمات": "Task request scan",
    "ملاحظات تنفيذ": "Execution notes",
    "ملاحظات متابعة": "Follow-up notes",
    "ملاحظات طلبات": "Request notes",
    "تاريخ الطرح": "Tender issue date",
    "تاريخ الفض الفنى": "Technical opening date",
    "تاريخ إرسال العروض للجهة الطالبة": "Offers sent to requesting entity date",
    "تاريخ التقرير الفنى النهائى": "Final technical report date",
    "تاريخ الفض المالى": "Financial opening date",
    "تاريخ العرض على لجنة البت": "Committee review date",
    "تاريخ إعتماد لجنة البت": "Committee approval date",
    "تاريخ التسليم للتنفيذ": "Execution delivery date",
    "تاريخ اعداد القائمة": "Vendor list prepared date",
    "تاريخ إرسال القائمة للجهة الطالبة": "List sent to requesting entity date",
    "تاريخ إرسال القائمة للتنمية الاعمال": "List sent to business development date",
    "تاريخ إعتماد القائمة من الجهة الطالبة": "List approved by requesting entity date",
    "تاريخ إعتماد القائمة من تنمية الاعمال": "List approved by business development date",
    "تاريخ تسليم المتابعة": "Follow-up delivery date",
    "دورة المناقصة": "Tender cycle",
    "تعديل البيانات": "Edit data",
    "اعتماد المورد A": "Certify vendor A",
    "إلغاء اعتماد A": "Revoke A certification",
    "كل الأنواع": "All types",
    "كل المواقف": "All statuses",
    "المعتمدون A فقط": "A-certified only",
    "النتائج: ": "Results: ",
    "أنشطة المورد": "Vendor activities",
    "إضافة نشاط": "Add activity",
    "إضافة النشاط": "Add activity",
    "بطاقة المورد": "Vendor card",
    "الحالة والملاحظات": "Status and notes",
    "أدخل بيانات المورد ثم سجّل أنشطته من الشاشة نفسها.": (
        "Enter the vendor data, then register its activities on the same screen."
    ),
    "ابحث بكود المورد أو الاسم أو الهاتف أو البريد أو النشاط": (
        "Search by vendor code, name, phone, e-mail or activity"
    ),
    "تعذر إضافة النشاط، راجع البيانات المدخلة.": (
        "The activity could not be added; check the entered data."
    ),
    "تم حفظ بيانات المورد {}.": "Vendor {} was saved.",
    "تم اعتماد المورد {}.": "Vendor {} was certified.",
    "تم إلغاء اعتماد المورد {}.": "The certification of vendor {} was revoked.",
    "تمت إضافة النشاط للمورد {}.": "The activity was added to vendor {}.",
    "تم حذف النشاط من المورد {}.": "The activity was removed from vendor {}.",
    "إزالة": "Remove",
    "A": "A",
    "تعديل بيانات المورد": "Edit vendor data",
    "بيانات المورد": "Vendor data",
    "النتائج: %(paginator.count)s": "Results: %(paginator.count)s",
    "صفحة %(page)s من %(pages)s": "Page %(page)s of %(pages)s",
    "النتائج: %(count)s": "Results: %(count)s",
    "%(start)s–%(end)s من %(count)s": "%(start)s–%(end)s of %(count)s",
    "قائمة الموردين %(number)s": "Vendor list %(number)s",
    "قائمة موردي العملية %(number)s": "Vendor list of operation %(number)s",
    "المورد %(supplier_id)s": "Vendor %(supplier_id)s",
}


def unquote(value):
    return value.replace('\\"', '"').replace("\\\\", "\\")


def quote(value):
    return value.replace("\\", "\\\\").replace('"', '\\"')


blocks = [block for block in open(PO, encoding="utf-8").read().split("\n\n") if block.strip()]
out = []
filled = 0
missing = []

for block in blocks:
    lines = block.split("\n")
    msgid = ""
    in_id = False
    has_translation = False
    for line in lines:
        if line.startswith("msgid "):
            msgid = unquote(line[6:].strip())[1:-1]
            in_id = True
            continue
        if line.startswith('"') and in_id:
            msgid += unquote(line.strip())[1:-1]
            continue
        if line.startswith("msgstr"):
            in_id = False
            value = line[len("msgstr"):].strip()
            has_translation = bool(value and value != '""')
            continue
        if line.startswith('"'):
            has_translation = True

    if not msgid or has_translation:
        out.append(block)
        continue

    english = TRANSLATIONS.get(msgid)
    if english is None:
        missing.append(msgid)
        out.append(block)
        continue

    refs = [line for line in lines if line.startswith("#:")]
    out.append("\n".join(refs + ['msgid "' + quote(msgid) + '"', 'msgstr "' + quote(english) + '"']))
    filled += 1

open(PO, "w", encoding="utf-8").write("\n\n".join(out) + "\n")
print("filled:", filled)
for item in missing:
    print("  missing:", item)
