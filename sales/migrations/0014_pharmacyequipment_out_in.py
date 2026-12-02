"""
sales — PharmacyEquipment'e Размещение (out_in / out_in2) alanlari eklenir.

Olga: имидж 'работает на улицу' (1) / 'работает на помещение' (2) secimi.
SADECE solgar_cor.presence_image.outside_inside=1 olan promo'larda gosterilir.
2 имидж olabilen promo'larda her имидж kendi yerlesimini tasir:
  out_in  -> 1. имидж yerlesimi (corner_history.out_in)
  out_in2 -> 2. имидж yerlesimi (corner_history.out_in2)
"""

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("sales", "0013_pharmacyequipment_imidzh"),
    ]

    operations = [
        migrations.AddField(
            model_name="pharmacyequipment",
            name="out_in",
            field=models.CharField(blank=True, max_length=10,
                                   verbose_name="Размещение 1"),
        ),
        migrations.AddField(
            model_name="pharmacyequipment",
            name="out_in2",
            field=models.CharField(blank=True, max_length=10,
                                   verbose_name="Размещение 2"),
        ),
    ]
