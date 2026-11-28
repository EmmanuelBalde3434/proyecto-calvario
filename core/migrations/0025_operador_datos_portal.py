from django.db import migrations, models
import django.core.validators


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0024_normalizar_avisos_operador'),
    ]

    operations = [
        migrations.AddField(
            model_name='operador',
            name='apodo_1028',
            field=models.CharField(blank=True, max_length=80, verbose_name='Apodo / 10-28'),
        ),
        migrations.AddField(
            model_name='operador',
            name='contacto_emergencia',
            field=models.CharField(blank=True, max_length=120, verbose_name='Contacto de emergencia'),
        ),
        migrations.AddField(
            model_name='operador',
            name='correo',
            field=models.EmailField(blank=True, max_length=254, verbose_name='Correo'),
        ),
        migrations.AddField(
            model_name='operador',
            name='datos_actualizados_por_operador',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='operador',
            name='documentos_pendientes_revision',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='operador',
            name='fecha_actualizacion_operador',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='operador',
            name='fecha_nacimiento',
            field=models.DateField(blank=True, null=True, verbose_name='Fecha de nacimiento'),
        ),
        migrations.AddField(
            model_name='operador',
            name='fecha_revision_admin',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='operador',
            name='fecha_vigencia_licencia',
            field=models.DateField(blank=True, null=True, verbose_name='Fecha vigencia licencia'),
        ),
        migrations.AddField(
            model_name='operador',
            name='foto_licencia',
            field=models.ImageField(blank=True, null=True, upload_to='operadores/licencias/', validators=[django.core.validators.FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png'])], verbose_name='Foto de licencia'),
        ),
        migrations.AddField(
            model_name='operador',
            name='foto_reconocimiento',
            field=models.ImageField(blank=True, null=True, upload_to='operadores/reconocimiento/', validators=[django.core.validators.FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png'])], verbose_name='Foto de reconocimiento'),
        ),
        migrations.AddField(
            model_name='operador',
            name='observaciones_operador',
            field=models.TextField(blank=True, verbose_name='Observaciones permitidas'),
        ),
        migrations.AddField(
            model_name='operador',
            name='observaciones_revision_admin',
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name='operador',
            name='revisado_por_admin',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='operador',
            name='telefono_emergencia',
            field=models.CharField(blank=True, max_length=20, verbose_name='Teléfono de emergencia'),
        ),
        migrations.AddField(
            model_name='operador',
            name='tipo_licencia',
            field=models.CharField(blank=True, max_length=80, verbose_name='Tipo de licencia'),
        ),
    ]
