# Generated migration for improved models

import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("api", "0001_initial"),
    ]

    operations = [
        # Add timestamps to Table model
        migrations.AddField(
            model_name="table",
            name="created_at",
            field=models.DateTimeField(
                auto_now_add=True,
                default=django.utils.timezone.now,
            ),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="table",
            name="updated_at",
            field=models.DateTimeField(auto_now=True),
        ),
        # Add timestamps to Field model
        migrations.AddField(
            model_name="field",
            name="created_at",
            field=models.DateTimeField(
                auto_now_add=True,
                default=django.utils.timezone.now,
            ),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="field",
            name="updated_at",
            field=models.DateTimeField(auto_now=True),
        ),
        # Add index to internal_name
        migrations.AlterField(
            model_name="table",
            name="internal_name",
            field=models.CharField(db_index=True, max_length=255, unique=True),
        ),
        # Update Field choices to use new enum values
        migrations.AlterField(
            model_name="field",
            name="type",
            field=models.CharField(
                choices=[
                    ("str", "STRING"),
                    ("int", "INTEGER"),
                    ("float", "FLOAT"),
                    ("bool", "BOOLEAN"),
                ],
                default="str",
                max_length=32,
            ),
        ),
        # Add ordering to Table
        migrations.AlterModelOptions(
            name="table",
            options={"ordering": ["-created_at"]},
        ),
        # Add ordering to Field
        migrations.AlterModelOptions(
            name="field",
            options={"ordering": ["id"]},
        ),
        # Replace unique_together with UniqueConstraint
        migrations.AlterUniqueTogether(
            name="field",
            unique_together=set(),
        ),
        migrations.AddConstraint(
            model_name="field",
            constraint=models.UniqueConstraint(
                fields=["name", "table"],
                name="unique_field_name_per_table",
            ),
        ),
    ]
