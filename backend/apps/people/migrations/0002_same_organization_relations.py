from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("people", "0001_initial")]
    operations = [
        migrations.RunSQL(
            sql=[
                "ALTER TABLE people_department ADD CONSTRAINT department_parent_same_org "
                "FOREIGN KEY (organization_id, parent_id) "
                "REFERENCES people_department (organization_id, id)",
                "ALTER TABLE people_employee ADD CONSTRAINT employee_department_same_org "
                "FOREIGN KEY (organization_id, department_id) "
                "REFERENCES people_department (organization_id, id)",
            ],
            reverse_sql=[
                "ALTER TABLE people_employee DROP CONSTRAINT employee_department_same_org",
                "ALTER TABLE people_department DROP CONSTRAINT department_parent_same_org",
            ],
        ),
    ]
