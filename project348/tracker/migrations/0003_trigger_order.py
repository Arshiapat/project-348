from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("tracker", "0002_date_range"),
    ]

    operations = [
        migrations.AddIndex(
            model_name="trigger",
            index=models.Index(
                fields=["category", "name"], name="trigger_order_idx"
            ),
        ),
    ]