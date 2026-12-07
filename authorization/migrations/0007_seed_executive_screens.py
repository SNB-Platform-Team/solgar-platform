"""
authorization — Executive (demo) ekranlari: EXECUTIVE_MEDREP + EXECUTIVE_MANAGER.

Оборудование onay-akisi (lifecycle) demo ekranlari admin panelde AccessLevel'in
"Accessible screens" listesinde secilebilsin diye iki Screen kaydi eklenir.
Frontend menu/route bu ekran kodlariyla gate'lenir; superuser hepsini gorur.

Ek olarak: 'IT' adli AccessLevel VARSA iki ekran da ona otomatik baglanir
(Olga ve IT ekibi gorsun; deploy sonrasi elle atama gerekmez). Yoksa sessizce
atlar — ekranlar yine admin'den istenen level'a atanabilir. Superuser (Caner)
zaten tum ekranlari gordugu icin ona atama gerekmez.

Idempotent: tekrar calisirsa duplicate olusturmaz / ad gunceller.
"""

from django.db import migrations


EXEC_SCREENS = [
    ("EXECUTIVE_MEDREP",  "Executive — Медреп",   "Оборудование: запросы медпреда (демо)", 70),
    ("EXECUTIVE_MANAGER", "Executive — Менеджер", "Оборудование: одобрение запросов (демо)", 71),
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

    # 'IT' level'i varsa iki ekrani da ona bagla (buyuk/kucuk duyarsiz).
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
        ("authorization", "0006_seed_tm_dashboard_screen"),
    ]

    operations = [
        migrations.RunPython(seed_exec, unseed_exec),
    ]
