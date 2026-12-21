import uuid
from django.db import migrations, models


def populate_rsvp_tokens(apps, schema_editor):
    Guest = apps.get_model("guests", "Guest")
    for guest in Guest.objects.all():
        guest.rsvp_token = uuid.uuid4()
        guest.save(update_fields=["rsvp_token"])


class Migration(migrations.Migration):

    dependencies = [
        ("guests", "0001_initial"),  # apni latest migration rakho
    ]

    operations = [
        migrations.AddField(
            model_name="guest",
            name="rsvp_token",
            field=models.UUIDField(db_index=True, default=uuid.uuid4, editable=False, null=True),
        ),
        migrations.RunPython(populate_rsvp_tokens, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="guest",
            name="rsvp_token",
            field=models.UUIDField(db_index=True, default=uuid.uuid4, editable=False, unique=True),
        ),
    ]
