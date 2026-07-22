import uuid

from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name="ResearchSession",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("question", models.TextField(max_length=2000)),
                ("requirements", models.JSONField(default=dict)),
                ("recommendations", models.JSONField(default=list)),
                ("transparency", models.JSONField(default=dict)),
                ("status", models.CharField(default="complete", max_length=24)),
                ("error_message", models.TextField(blank=True)),
                ("datahub_document_urn", models.CharField(blank=True, max_length=512)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["-created_at"]},
        )
    ]
