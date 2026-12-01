from django.db import migrations

# القيم الظاهرة في نموذج طلب المهمات (Requests Form)
LOOKUPS = {
    "MainSector": ["القاهرة الرئيسي"],
    "GeneralAdministration": ["الإدارة العامة للمشروعات"],
    "Administration": ["بدون"],
    "Section": ["بدون"],
    "Currency": ["جنيه مصري", "دولار أمريكي", "يورو"],
    "RequestingEntity": ["المشروعات"],
    "FileAdministration": ["المشتريات المحلية", "أمر مباشر"],
    "Region": ["القاهرة"],
    "TaskReceiver": ["صابر سعد"],
}

CODES = {
    "CostCenter": ["5700"],
    "Project": ["999"],
}


def seed(apps, schema_editor):
    for model_name, names in LOOKUPS.items():
        model = apps.get_model("purchasing", model_name)
        for name in names:
            model.objects.get_or_create(name=name)
    for model_name, codes in CODES.items():
        model = apps.get_model("purchasing", model_name)
        for code in codes:
            model.objects.get_or_create(code=code)


def unseed(apps, schema_editor):
    for model_name, names in LOOKUPS.items():
        apps.get_model("purchasing", model_name).objects.filter(name__in=names).delete()
    for model_name, codes in CODES.items():
        apps.get_model("purchasing", model_name).objects.filter(code__in=codes).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("purchasing", "0006_administration_costcenter_currency_and_more"),
    ]

    operations = [
        migrations.RunPython(seed, unseed),
    ]
