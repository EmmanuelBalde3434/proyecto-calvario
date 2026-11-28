from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0044_programacion_huamantla'),
    ]

    operations = [
        migrations.AddField(
            model_name='cargadiesel',
            name='golpes_dolly',
            field=models.BooleanField(default=False, verbose_name='Golpes en dolly'),
        ),
    ]
