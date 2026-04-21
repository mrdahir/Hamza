# Post lifecycle: status, draft UUID, nullable published_at; backfill existing rows.

import uuid

from django.db import migrations, models


def fill_draft_uuids(apps, schema_editor):
    Post = apps.get_model("journal", "Post")
    for row in Post.objects.all():
        if row.draft_uuid is None:
            row.draft_uuid = uuid.uuid4()
            row.save(update_fields=["draft_uuid"])


def set_existing_posts_published(apps, schema_editor):
    Post = apps.get_model("journal", "Post")
    Post.objects.all().update(status="published")


class Migration(migrations.Migration):

    dependencies = [
        ("journal", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="post",
            name="draft_uuid",
            field=models.UUIDField(db_index=True, editable=False, null=True),
        ),
        migrations.RunPython(fill_draft_uuids, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="post",
            name="draft_uuid",
            field=models.UUIDField(db_index=True, default=uuid.uuid4, editable=False, unique=True),
        ),
        migrations.AddField(
            model_name="post",
            name="status",
            field=models.CharField(
                choices=[("draft", "Draft"), ("published", "Published"), ("archived", "Archived")],
                db_index=True,
                default="draft",
                max_length=20,
            ),
        ),
        migrations.AlterField(
            model_name="post",
            name="published_at",
            field=models.DateTimeField(blank=True, db_index=True, null=True),
        ),
        migrations.RunPython(set_existing_posts_published, migrations.RunPython.noop),
    ]
