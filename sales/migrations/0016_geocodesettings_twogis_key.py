from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("sales", "0015_uploadhistory"),
    ]

    operations = [
        migrations.AddField(
            model_name="geocodesettings",
            name="twogis_key",
            field=models.CharField(
                blank=True, max_length=255, verbose_name="2GIS Key"
            ),
        ),
        migrations.AlterField(
            model_name="geocodesettings",
            name="provider",
            field=models.CharField(
                choices=[
                    ("dadata", "DaData"),
                    ("yandex", "Yandex"),
                    ("2gis", "2GIS"),
                ],
                default="dadata",
                max_length=20,
                verbose_name="Провайдер",
            ),
        ),
    ]
