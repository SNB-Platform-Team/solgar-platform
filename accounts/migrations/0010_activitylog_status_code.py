from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0009_user_tm_territory_scope"),
    ]

    operations = [
        migrations.AddField(
            model_name="activitylog",
            name="status_code",
            field=models.PositiveSmallIntegerField(
                blank=True, null=True, db_index=True, verbose_name="HTTP-код"
            ),
        ),
    ]
