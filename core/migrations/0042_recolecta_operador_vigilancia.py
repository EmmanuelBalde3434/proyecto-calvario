from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0041_canalwhatsappia_mensajewhatsappia'),
    ]

    operations = [
        migrations.AlterField(
            model_name='avisoviajeoperador',
            name='programacion_unidad',
            field=models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='aviso_operador', to='core.programacionunidad'),
        ),
        migrations.AlterField(
            model_name='checklistpreoperativo',
            name='programacion_unidad',
            field=models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='checklist_preoperativo', to='core.programacionunidad'),
        ),
        migrations.AlterField(
            model_name='registrovigilancia',
            name='programacion_unidad',
            field=models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='registro_vigilancia', to='core.programacionunidad'),
        ),
        migrations.AddField(
            model_name='avisoviajeoperador',
            name='programacion_recolecta',
            field=models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='aviso_operador', to='core.programacionrecolecta'),
        ),
        migrations.AddField(
            model_name='programacionrecolecta',
            name='dolly',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='core.dolly'),
        ),
        migrations.AddField(
            model_name='checklistpreoperativo',
            name='programacion_recolecta',
            field=models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='checklist_preoperativo', to='core.programacionrecolecta'),
        ),
        migrations.AddField(
            model_name='registrovigilancia',
            name='programacion_recolecta',
            field=models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='registro_vigilancia', to='core.programacionrecolecta'),
        ),
    ]
