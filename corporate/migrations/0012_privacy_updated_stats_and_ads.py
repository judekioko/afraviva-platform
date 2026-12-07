import datetime

from django.db import migrations


def bump_policy_date(apps, schema_editor):
    # The policy text changed on this date (cookieless visitor stats, optional
    # advertising cookies with consent).
    apps.get_model("corporate", "SiteSettings").objects.update(privacy_policy_updated=datetime.date(2026, 12, 7))


class Migration(migrations.Migration):

    dependencies = [
        ("corporate", "0011_privacy_updated_date"),
    ]

    operations = [
        migrations.RunPython(bump_policy_date, migrations.RunPython.noop),
    ]
