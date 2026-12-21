"""
authorization — Executive (demo) ekrani: EXECUTIVE_DIRECTOR (Директор по маркетингу).

Имидж kontrol demo ekrani: tum POS имидж'lerini marka'ya gore (Solgar/Bounty)
gosterir; yonetici bir имидж'i ACTUAL/OUTDATED isaretleyebilir (demo, sadece
oturum — kaydedilmez). Admin panelde AccessLevel'in "Accessible screens"
listesinde secilebilsin diye bir Screen kaydi eklenir. Frontend menu/route bu
ekran koduyla gate'lenir; superuser hepsini gorur.

'IT' adli AccessLevel VARSA ekran ona otomatik baglanir (Olga + IT gorsun;
deploy sonrasi elle atama gerekmez). Yoksa sessizce atlar. Idempotent.
"""

from django.db import migrations


EXEC_SCREENS = [
    ("EXECUTIVE_DIRECTOR", "Executive — Директор по маркетингу",
     "Имидж контроль: ACTUAL/OUTDATED (демо)", 72),
]


def seed_exec(apps, schema_editor):
    Screen = apps.get_model("authorization", "Screen")
    AccessLevel = apps.get_model("authorization", "AccessLevel")

    created = []
    for code, name, desc, order in EXEC_SCREENS:
        screen, _ = Screen.objects.update_or_create(
            code=code,
            defaults={
                "name": name,
                "description": desc,
                "order": order,
                "is_active": True,
            },
        )
        created.append(screen)

    for lvl in AccessLevel.objects.all():
        if (lvl.name or "").strip().lower() == "it":
            for screen in created:
                lvl.screens.add(screen)


def unseed_exec(apps, schema_editor):
    Screen = apps.get_model("authorization", "Screen")
    Screen.objects.filter(
        code__in=[c for c, _, _, _ in EXEC_SCREENS]
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("authorization", "0007_seed_executive_screens"),
    ]

    operations = [
        migrations.RunPython(seed_exec, unseed_exec),
    ]
