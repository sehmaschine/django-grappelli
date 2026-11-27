import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('grappelli', '0002_entry_tags'),
    ]

    operations = [
        migrations.AddField(
            model_name='entry',
            name='category_hidden',
            field=models.ForeignKey(blank=True, limit_choices_to={'name__startswith': 'Category No 7'}, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to='grappelli.category'),
        ),
    ]
