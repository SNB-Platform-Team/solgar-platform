from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("sales", "0016_geocodesettings_twogis_key"),
    ]

    operations = [
        migrations.CreateModel(
            name="PharmacyPromoCleared",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "pharmacy_id",
                    models.IntegerField(
                        db_index=True, verbose_name="Pharmacy ID (legacy)"
                    ),
                ),
                (
                    "brand",
                    models.CharField(
                        default="SOLGAR", max_length=20, verbose_name="Brand"
                    ),
                ),
                (
                    "old_promo",
                    models.CharField(
                        blank=True, max_length=120, verbose_name="Silinen eski промо"
                    ),
                ),
                (
                    "cleared_by",
                    models.CharField(
                        blank=True, max_length=255, verbose_name="Temizleyen"
                    ),
                ),
                (
                    "cleared_at",
                    models.DateTimeField(
                        auto_now_add=True, verbose_name="Temizlendi"
                    ),
                ),
            ],
            options={
                "verbose_name": "Очищенное старое промо",
                "verbose_name_plural": "Очищенные старые промо",
                "db_table": "intern_pharmacy_promo_cleared",
                "ordering": ["-cleared_at"],
            },
        ),
        migrations.AddConstraint(
            model_name="pharmacypromocleared",
            constraint=models.UniqueConstraint(
                fields=["pharmacy_id", "brand"],
                name="uniq_promo_cleared_pid_brand",
            ),
        ),
    ]
