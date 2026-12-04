"""
accounts — SocPanel PROXY modeli migration'i.

SocPanel, LoginLog'un proxy'sidir (kendi DB tablosu YOKTUR); yalniz admin
menusunde 'SOC Панель' girisini acip changelist'i ozel guvenlik dashboard'una
yonlendirmek icin var. Proxy oldugu icin bu migration DB SEMASINA DOKUNMAZ;
sadece Django'nun migration-state'ini model ile tutarli yapar (aksi halde
'makemigrations --check' surekli bekleyen degisiklik raporlar).
"""

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0010_activitylog_status_code"),
    ]

    operations = [
        migrations.CreateModel(
            name="SocPanel",
            fields=[],
            options={
                "verbose_name": "SOC Панель",
                "verbose_name_plural": "SOC Панель (безопасность)",
                "proxy": True,
                "indexes": [],
                "constraints": [],
            },
            bases=("accounts.loginlog",),
        ),
    ]
