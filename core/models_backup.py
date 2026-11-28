from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class Remolque(models.Model):
    class TipoRemolque(models.TextChoices):
        CHICO = 'Chico', 'Chico'
        RECORTADO = 'Recortado', 'Recortado'
        GRANDE = 'Grande', 'Grande'

    numero_economico = models.CharField(max_length=50, unique=True)
    tipo_remolque = models.CharField(max_length=20, choices=TipoRemolque.choices)
    placa = models.CharField(max_length=20, blank=True)
    permiso_federal = models.BooleanField(default=False)
    permiso_full = models.BooleanField(default=False)
    disponible = models.BooleanField(default=True)
    ubicacion_actual = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering = ['numero_economico']
        verbose_name = 'Remolque'
        verbose_name_plural = 'Remolques'

    def __str__(self):
        return f'{self.numero_economico} - {self.tipo_remolque}'


class Unidad(models.Model):
    class TipoUnidad(models.TextChoices):
        TRAILER = 'Trailer', 'Trailer'
        TORTON = 'Torton', 'Torton'
        YIYO = 'Yiyo', 'Yiyo'

    numero_economico = models.CharField(max_length=50, unique=True)
    tipo_unidad = models.CharField(max_length=20, choices=TipoUnidad.choices)
    placa = models.CharField(max_length=20, blank=True)
    permiso_federal = models.BooleanField(default=False)
    permiso_full = models.BooleanField(default=False)
    disponible = models.BooleanField(default=True)

    class Meta:
        ordering = ['numero_economico']
        verbose_name = 'Unidad'
        verbose_name_plural = 'Unidades'

    def save(self, *args, **kwargs):
        if not self.placa.strip():
            self.disponible = False
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.numero_economico} - {self.tipo_unidad}'


class Dolly(models.Model):
    numero_economico = models.CharField(max_length=50, unique=True)
    placa = models.CharField(max_length=20, blank=True)
    disponible = models.BooleanField(default=True)

    class Meta:
        ordering = ['numero_economico']
        verbose_name = 'Dolly'
        verbose_name_plural = 'Dollies'

    def __str__(self):
        return self.numero_economico


class Operador(models.Model):
    nombre = models.CharField(max_length=120)
    licencia_federal = models.BooleanField(default=False)
    medico_actualizado = models.BooleanField(default=False)
    licencia_estatal = models.BooleanField(default=False)
    disponible = models.BooleanField(default=True)
    bloqueado = models.BooleanField(default=False)
    faltas_consecutivas = models.PositiveIntegerField(default=0)
    fecha_ultimo_descanso = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ['nombre']
        verbose_name = 'Operador'
        verbose_name_plural = 'Operadores'

    def save(self, *args, **kwargs):
        documentos_incompletos = (
            not self.licencia_federal
            or not self.medico_actualizado
            or not self.licencia_estatal
        )
        if documentos_incompletos:
            self.bloqueado = True
            self.disponible = False
        super().save(*args, **kwargs)

    def __str__(self):
        return self.nombre


class Destino(models.Model):
    class TipoViaje(models.TextChoices):
        CHICO = 'Chico', 'Chico'
        MEDIANO = 'Mediano', 'Mediano'
        GRANDE = 'Grande', 'Grande'

    destino = models.CharField(max_length=120)
    kilometros = models.PositiveIntegerField()
    tipo_viaje = models.CharField(max_length=20, choices=TipoViaje.choices)

    class Meta:
        ordering = ['destino']
        verbose_name = 'Destino'
        verbose_name_plural = 'Destinos'

    def __str__(self):
        return self.destino


class Venta(models.Model):
    class Prioridad(models.TextChoices):
        ALTA = 'Alta', 'Alta'
        MEDIA = 'Media', 'Media'
        BAJA = 'Baja', 'Baja'

    prioridad = models.CharField(max_length=20, choices=Prioridad.choices)
    destino = models.ForeignKey(Destino, on_delete=models.PROTECT)
    cliente = models.CharField(max_length=120)
    numero_cajas = models.PositiveIntegerField()
    descripcion_producto = models.TextField()
    comentarios = models.TextField(blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Venta'
        verbose_name_plural = 'Ventas'

    def __str__(self):
        return f'{self.cliente} - {self.destino}'


class ProgramacionRemolque(models.Model):
    venta = models.ForeignKey(Venta, on_delete=models.PROTECT)
    remolque = models.ForeignKey(Remolque, on_delete=models.PROTECT)
    numero_remision = models.CharField(max_length=50, blank=True)
    numero_guia = models.CharField(max_length=50, blank=True)
    numero_pedido = models.CharField(max_length=50, blank=True)
    numero_vale_salida = models.CharField(max_length=50, blank=True)
    fecha_programacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha_programacion']
        verbose_name = 'Programacion Remolque'
        verbose_name_plural = 'Programacion Remolques'

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.remolque.disponible:
            self.remolque.disponible = False
            self.remolque.save(update_fields=['disponible'])

    def __str__(self):
        return f'{self.venta} - {self.remolque}'


class ProgramacionUnidad(models.Model):
    class TipoViaje(models.TextChoices):
        SENCILLO = 'Sencillo', 'Sencillo'
        FULL = 'Full', 'Full'
        TORTON = 'Torton', 'Torton'

    tipo_viaje = models.CharField(max_length=20, choices=TipoViaje.choices)
    unidad = models.ForeignKey(Unidad, on_delete=models.PROTECT)
    programacion_remolque_1 = models.ForeignKey(
        ProgramacionRemolque,
        on_delete=models.PROTECT,
        related_name='programaciones_unidad_como_remolque_1',
        null=True,
        blank=True,
    )
    programacion_remolque_2 = models.ForeignKey(
        ProgramacionRemolque,
        on_delete=models.PROTECT,
        related_name='programaciones_unidad_como_remolque_2',
        null=True,
        blank=True,
    )
    dolly = models.ForeignKey(Dolly, on_delete=models.PROTECT, null=True, blank=True)
    numero_vale_cena = models.CharField(max_length=50, blank=True)
    numero_vale_combustible = models.CharField(max_length=50, blank=True)
    fecha_programacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha_programacion']
        verbose_name = 'Programacion Unidad'
        verbose_name_plural = 'Programacion Unidades'

    def clean(self):
        if self.tipo_viaje == self.TipoViaje.SENCILLO:
            if not self.programacion_remolque_1 or self.programacion_remolque_2 or self.dolly:
                raise ValidationError('Viaje sencillo requiere 1 remolque, sin segundo remolque ni dolly.')
            if not self.unidad.permiso_federal:
                raise ValidationError('Viaje sencillo requiere unidad con permiso federal.')

        if self.tipo_viaje == self.TipoViaje.FULL:
            if not self.programacion_remolque_1 or not self.programacion_remolque_2 or not self.dolly:
                raise ValidationError('Viaje full requiere 2 remolques y 1 dolly.')
            if not self.unidad.permiso_full:
                raise ValidationError('Viaje full requiere unidad con permiso full.')

        if self.tipo_viaje == self.TipoViaje.TORTON:
            if self.unidad.tipo_unidad != Unidad.TipoUnidad.TORTON:
                raise ValidationError('Viaje torton requiere unidad tipo Torton.')
            if self.programacion_remolque_1 or self.programacion_remolque_2 or self.dolly:
                raise ValidationError('Viaje torton no debe llevar remolques ni dolly.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

        if self.unidad.disponible:
            self.unidad.disponible = False
            self.unidad.save(update_fields=['disponible'])

        for programacion_remolque in (
            self.programacion_remolque_1,
            self.programacion_remolque_2,
        ):
            if programacion_remolque and programacion_remolque.remolque.disponible:
                programacion_remolque.remolque.disponible = False
                programacion_remolque.remolque.save(update_fields=['disponible'])

        if self.dolly and self.dolly.disponible:
            self.dolly.disponible = False
            self.dolly.save(update_fields=['disponible'])

    def __str__(self):
        return f'{self.tipo_viaje} - {self.unidad}'


class ProgramacionOperador(models.Model):
    class TipoViaje(models.TextChoices):
        FULL = 'Full', 'Full'
        SENCILLO = 'Sencillo', 'Sencillo'
        TORTON = 'Torton', 'Torton'

    class Estado(models.TextChoices):
        PROGRAMADO = 'Programado', 'Programado'
        EN_VIAJE = 'En viaje', 'En viaje'
        CERRADO = 'Cerrado', 'Cerrado'
        CANCELADO = 'Cancelado', 'Cancelado'

    fecha_programacion = models.DateTimeField(default=timezone.now)
    venta = models.ForeignKey(Venta, on_delete=models.PROTECT, null=True, blank=True)
    viaje = models.ForeignKey('Viaje', on_delete=models.PROTECT, null=True, blank=True)
    operador = models.ForeignKey(Operador, on_delete=models.PROTECT)
    tipo_viaje = models.CharField(max_length=20, choices=TipoViaje.choices)
    destino = models.ForeignKey(Destino, on_delete=models.PROTECT)
    cliente = models.CharField(max_length=120)
    remolque_1 = models.ForeignKey(
        Remolque,
        on_delete=models.PROTECT,
        related_name='programaciones_operador_como_remolque_1',
        null=True,
        blank=True,
    )
    remolque_2 = models.ForeignKey(
        Remolque,
        on_delete=models.PROTECT,
        related_name='programaciones_operador_como_remolque_2',
        null=True,
        blank=True,
    )
    unidad = models.ForeignKey(Unidad, on_delete=models.PROTECT)
    dolly = models.ForeignKey(Dolly, on_delete=models.PROTECT, null=True, blank=True)
    observaciones = models.TextField(blank=True)
    estado = models.CharField(
        max_length=20,
        choices=Estado.choices,
        default=Estado.PROGRAMADO,
    )

    class Meta:
        ordering = ['-fecha_programacion']
        verbose_name = 'Programación Operador'
        verbose_name_plural = 'Programación Operadores'

    def clean(self):
        if not self.operador_id:
            return

        if not self.operador.disponible:
            raise ValidationError('Solo se pueden programar operadores disponibles.')

        if self.operador.bloqueado:
            raise ValidationError('No se puede programar un operador bloqueado.')

        documentos_incompletos = (
            not self.operador.licencia_federal
            or not self.operador.medico_actualizado
            or not self.operador.licencia_estatal
        )
        if documentos_incompletos:
            raise ValidationError('El operador no tiene documentos completos.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
        if self.operador.disponible:
            self.operador.disponible = False
            self.operador.save(update_fields=['disponible'])

    def __str__(self):
        return f'{self.operador} - {self.tipo_viaje} - {self.destino}'


class Viaje(models.Model):
    class TipoViaje(models.TextChoices):
        FULL = 'Full', 'Full'
        SENCILLO = 'Sencillo', 'Sencillo'
        TORTON = 'Torton', 'Torton'

    class Prioridad(models.TextChoices):
        ALTA = 'Alta', 'Alta'
        MEDIA = 'Media', 'Media'
        BAJA = 'Baja', 'Baja'

    class TipoUnidadProgramada(models.TextChoices):
        TORTON = 'Torton', 'Torton'
        TRAILER = 'Trailer', 'Tráiler'
        YIYO = 'Yiyo', 'Yiyo'

    class Estatus(models.TextChoices):
        PROGRAMADO = 'Programado', 'Programado'
        EN_VIAJE = 'En viaje', 'En viaje'
        CERRADO = 'Cerrado', 'Cerrado'
        CANCELADO = 'Cancelado', 'Cancelado'

    fecha = models.DateField()
    venta = models.ForeignKey(Venta, on_delete=models.PROTECT, null=True, blank=True)
    programacion_remolque = models.ForeignKey(
        ProgramacionRemolque,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    programacion_unidad = models.ForeignKey(
        ProgramacionUnidad,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    prioridad = models.CharField(max_length=20, choices=Prioridad.choices, blank=True)
    destino = models.ForeignKey(Destino, on_delete=models.PROTECT)
    cliente = models.CharField(max_length=120, blank=True)
    cajas = models.PositiveIntegerField(null=True, blank=True)
    descripcion_producto = models.TextField(blank=True)
    comentarios_adicionales = models.TextField(blank=True)
    destino_remolque_1 = models.ForeignKey(
        Destino,
        on_delete=models.PROTECT,
        related_name='viajes_como_destino_remolque_1',
        null=True,
        blank=True,
    )
    cliente_remolque_1 = models.CharField(max_length=120, blank=True)
    destino_remolque_2 = models.ForeignKey(
        Destino,
        on_delete=models.PROTECT,
        related_name='viajes_como_destino_remolque_2',
        null=True,
        blank=True,
    )
    cliente_remolque_2 = models.CharField(max_length=120, blank=True)
    operador = models.ForeignKey(Operador, on_delete=models.PROTECT)
    unidad = models.ForeignKey(Unidad, on_delete=models.PROTECT)
    tipo_unidad_programada = models.CharField(
        max_length=20,
        choices=TipoUnidadProgramada.choices,
        blank=True,
    )
    remolque_1 = models.ForeignKey(
        Remolque,
        on_delete=models.PROTECT,
        related_name='viajes_como_remolque_1',
        null=True,
        blank=True,
    )
    remolque_2 = models.ForeignKey(
        Remolque,
        on_delete=models.PROTECT,
        related_name='viajes_como_remolque_2',
        null=True,
        blank=True,
    )
    dolly = models.ForeignKey(Dolly, on_delete=models.PROTECT, null=True, blank=True)
    tipo_viaje = models.CharField(max_length=20, choices=TipoViaje.choices)
    estatus = models.CharField(
        max_length=20,
        choices=Estatus.choices,
        default=Estatus.PROGRAMADO,
    )
    numero_vale_cena = models.CharField(max_length=50, blank=True)
    numero_vale_salida = models.CharField(max_length=50, blank=True)
    numero_remision = models.CharField(max_length=50, blank=True)
    numero_pedido = models.CharField(max_length=50, blank=True)
    numero_guia = models.CharField(max_length=50, blank=True)

    class Meta:
        ordering = ['-fecha', 'destino']
        verbose_name = 'Histórico Programación'
        verbose_name_plural = 'Histórico Programación'

    def __str__(self):
        return f'{self.fecha} - {self.destino}'
