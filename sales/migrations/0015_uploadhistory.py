"""
sales — KALICI yukleme gecmisi tablosu (UploadHistory) + UploadLog proxy.

Onizleme tablolari (SalesRecord/DistributorRecord) onay sonrasi silindigi
icin 'Загрузки (история)' paneli basarili yuklemeleri goremiyordu. Bu tablo
her basarili onayda 1 satir tutar (silinmez) -> panel eksiksiz gosterir.
UploadLog, bu tablonun admin-menu proxy'si (eskiden SalesRecord proxy'siydi).
"""

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("sales", "0014_pharmacyequipment_out_in"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="UploadHistory",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True,
                                           serialize=False, verbose_name="ID")),
                ("kind", models.CharField(
                    choices=[("SALES", "Продажи"), ("STOCK", "Сток"),
                             ("DISTR", "Дистрибьютор")],
                    db_index=True, max_length=6, verbose_name="Тип")),
                ("set_name", models.CharField(blank=True, max_length=150,
                                              verbose_name="Сеть/Дистрибьютор")),
                ("country", models.CharField(blank=True, max_length=45,
                                             verbose_name="Страна")),
                ("report_from", models.DateField(blank=True, null=True,
                                                 verbose_name="Отчёт с")),
                ("report_to", models.DateField(blank=True, null=True,
                                               verbose_name="Отчёт по")),
                ("row_count", models.PositiveIntegerField(default=0,
                                                          verbose_name="Строк записано")),
                ("batch_id", models.CharField(blank=True, db_index=True,
                                              max_length=40, verbose_name="Batch ID")),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True,
                                                    verbose_name="Время")),
                ("uploaded_by", models.ForeignKey(
                    blank=True, null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name="upload_history",
                    to=settings.AUTH_USER_MODEL,
                    verbose_name="Пользователь")),
            ],
            options={
                "verbose_name": "Запись загрузки",
                "verbose_name_plural": "Загрузки (история)",
                "ordering": ["-created_at"],
            },
        ),
        migrations.AddIndex(
            model_name="uploadhistory",
            index=models.Index(fields=["-created_at"],
                               name="sales_uploa_created_e5e261_idx"),
        ),
        migrations.AddIndex(
            model_name="uploadhistory",
            index=models.Index(fields=["kind", "-created_at"],
                               name="sales_uploa_kind_f8890c_idx"),
        ),
        migrations.CreateModel(
            name="UploadLog",
            fields=[],
            options={
                "verbose_name": "Загрузки (история)",
                "verbose_name_plural": "Загрузки (история)",
                "proxy": True,
                "indexes": [],
                "constraints": [],
            },
            bases=("sales.uploadhistory",),
        ),
    ]
