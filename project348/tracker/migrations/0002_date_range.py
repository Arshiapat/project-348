from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("tracker", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddIndex(
            model_name="symptomentry",
            index=models.Index(
                fields=["user", "entry_date"], name="date_range_idx"
            ),
        ),
    ]