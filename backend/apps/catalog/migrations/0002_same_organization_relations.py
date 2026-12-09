from django.db import migrations

REFERENCES = [
    ("location", "parent", "location"),
    ("category", "parent", "category"),
    ("itemtype", "category", "category"),
    ("itemmodel", "item_type", "itemtype"),
    ("itemmodel", "manufacturer", "manufacturer"),
]


class Migration(migrations.Migration):
    dependencies = [("catalog", "0001_initial")]
    operations = [
        migrations.RunSQL(
            sql=[
                f"ALTER TABLE catalog_{table} ADD CONSTRAINT {table}_{field}_same_org "
                f"FOREIGN KEY (organization_id, {field}_id) "
                f"REFERENCES catalog_{target} (organization_id, id)"
                for table, field, target in REFERENCES
            ],
            reverse_sql=[
                f"ALTER TABLE catalog_{table} DROP CONSTRAINT {table}_{field}_same_org"
                for table, field, _ in reversed(REFERENCES)
            ],
        ),
    ]
