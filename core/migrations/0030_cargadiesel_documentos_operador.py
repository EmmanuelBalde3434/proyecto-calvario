from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0029_cargadiesel_unidad_kilometraje'),
    ]

    operations = [
        migrations.AddField(
            model_name='cargadiesel',
            name='documentos_unidad',
            field=models.BooleanField(default=False, verbose_name='Documentos de unidad / torton'),
        ),
        migrations.AddField(
            model_name='cargadiesel',
            name='documentos_remolque_1',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='cargas_diesel_documento_remolque_1', to='core.remolque', verbose_name='Documentos remolque 1'),
        ),
        migrations.AddField(
            model_name='cargadiesel',
            name='documentos_remolque_2',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='cargas_diesel_documento_remolque_2', to='core.remolque', verbose_name='Documentos remolque 2'),
        ),
        migrations.AddField(
            model_name='cargadiesel',
            name='documentos_dolly',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='cargas_diesel_documento_dolly', to='core.dolly', verbose_name='Documentos dolly'),
        ),
        migrations.AddField(
            model_name='cargadiesel',
            name='estado_documentos_operador',
            field=models.CharField(choices=[('Pendiente', 'Pendiente'), ('Aceptado', 'Aceptado por operador'), ('Rechazado', 'No entregados / no firmo')], default='Pendiente', max_length=20, verbose_name='Respuesta operador documentos'),
        ),
        migrations.AddField(
            model_name='cargadiesel',
            name='fecha_respuesta_documentos',
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
