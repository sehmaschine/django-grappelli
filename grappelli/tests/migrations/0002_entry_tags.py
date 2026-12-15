from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('grappelli', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='entry',
            name='tags',
            field=models.ManyToManyField(blank=True, limit_choices_to={'name__startswith': 'Category No 4'}, related_name='entriestags', to='grappelli.category'),
        ),
    ]
