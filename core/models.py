from decimal import Decimal
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.crypto import get_random_string


class Remolque(models.Model):
    class TipoRemolque(models.TextChoices):
        CHICO = 'Chico', 'Chico'
        RECORTADO = 'Recortado', 'Recortado'
        GRANDE = 'Grande', 'Grande'

    class TipoCaja(models.TextChoices):
        THERMO = 'Thermo', 'Thermo'
        CAJA_SECA = 'Caja seca', 'Caja seca'
        PLATAFORMA = 'Plataforma', 'Plataforma'
        TOLVA = 'Tolva', 'Tolva'

    numero_economico = models.CharField(max_length=50, unique=True)
    tipo_remolque = models.CharField(max_length=20, choices=TipoRemolque.choices)
    tipo_caja = models.CharField('Tipo de caja', max_length=20, choices=TipoCaja.choices, blank=True)
    placa = models.CharField(max_length=20, blank=True)
    permiso_federal = models.BooleanField(default=False)
    permiso_full = models.BooleanField(default=False)
    permiso_sct = models.CharField('Permiso SCT', max_length=80, blank=True)
    numero_permiso_sct = models.CharField('Numero permiso SCT', max_length=80, blank=True)
    disponible = models.BooleanField(default=True)
    ubicacion_actual = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering = ['numero_economico']
        verbose_name = 'Remolque'
        verbose_name_plural = 'Remolques'
        permissions = [
            ('can_cancelar_remolque', 'Puede cancelar remolque'),
            ('can_bloquear_remolque', 'Puede bloquear remolque'),
        ]

    def __str__(self):
        return f'{self.numero_economico} - {self.tipo_remolque}'


class MovimientoAlmacenRemolque(models.Model):
    class Area(models.TextChoices):
        ANDENES = 'Andenes', 'Andenes'
        LAVADORA = 'Lavadora', 'Lavadora'
        SELECCIONADORA = 'Seleccionadora', 'Seleccionadora'
        ALMACEN_HUEVO = 'Almacén de huevo', 'Almacén de huevo'
        ALMACEN_EMPAQUE = 'Almacén de empaque', 'Almacén de empaque'
        DESECHO = 'Desecho', 'Desecho'
        PLANTA_MOLDEADORA = 'Planta moldeadora', 'Planta moldeadora'
        TALLER_MECANICO = 'Taller mecánico', 'Taller mecánico'
        CONO = 'Cono', 'Cono'
        SIN_ASIGNAR = 'Sin asignar', 'Sin asignar'

    class Estatus(models.TextChoices):
        VACIO = 'Vacío', 'Vacío'
        PROCESO_CARGA = 'Proceso de carga', 'Proceso de carga'
        PROCESO_DESCARGA = 'Proceso de descarga', 'Proceso de descarga'
        CARGADO = 'Cargado', 'Cargado'
        PRONTO_LIBERARSE = 'Pronto a liberarse', 'Pronto a liberarse'
        PREVENTIVO_A = 'Preventivo A', 'Preventivo A'
        PREVENTIVO_B = 'Preventivo B', 'Preventivo B'
        PREVENTIVO_C = 'Preventivo C', 'Preventivo C'
        PREVENTIVO_D = 'Preventivo D', 'Preventivo D'
        PREVENTIVO_E = 'Preventivo E', 'Preventivo E'
        PREVENTIVO_F = 'Preventivo F', 'Preventivo F'
        CORRECTIVO = 'Correctivo', 'Correctivo'
        LIBERADO_TALLER = 'Liberado de taller', 'Liberado de taller'

    remolque = models.ForeignKey(Remolque, on_delete=models.PROTECT)
    area = models.CharField(max_length=40, choices=Area.choices)
    estatus = models.CharField(max_length=30, choices=Estatus.choices)
    supervisor_asigno = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='movimientos_almacen_asignados',
    )
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='movimientos_almacen_actualizados',
    )
    fecha_asignacion = models.DateTimeField(default=timezone.now)
    fecha_hora = models.DateTimeField(default=timezone.now)
    hora_estimada_liberacion = models.TimeField(null=True, blank=True)
    observaciones = models.TextField(blank=True)

    class Meta:
        ordering = ['-fecha_hora']
        verbose_name = 'Movimiento de almacén de remolque'
        verbose_name_plural = 'Movimientos de almacén de remolques'
        permissions = [
            ('can_access_andenes', 'Puede acceder a Andenes'),
            ('can_access_lavadora', 'Puede acceder a Lavadora'),
            ('can_access_seleccionadora', 'Puede acceder a Seleccionadora'),
            ('can_access_almacen_huevo', 'Puede acceder a Almacén de huevo'),
            ('can_access_almacen_empaque', 'Puede acceder a Almacén de empaque'),
            ('can_access_desecho', 'Puede acceder a Desecho'),
            ('can_access_planta_moldeadora', 'Puede acceder a Planta moldeadora'),
            ('can_access_taller_mecanico', 'Puede acceder a Taller mecánico'),
            ('can_access_cono', 'Puede acceder a Cono'),
        ]

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.remolque.ubicacion_actual = f'{self.area} - {self.estatus}'
        disponible_por_almacen = self.estatus in (
            self.Estatus.VACIO,
            self.Estatus.LIBERADO_TALLER,
        )
        ocupado_en_viaje = ProgramacionUnidad.objects.filter(
            models.Q(programacion_remolque__remolque=self.remolque)
            | models.Q(programacion_remolque__remolque_1=self.remolque)
            | models.Q(programacion_remolque__remolque_2=self.remolque)
            | models.Q(programacion_remolque_1__remolque=self.remolque)
            | models.Q(programacion_remolque_1__remolque_1=self.remolque)
            | models.Q(programacion_remolque_1__remolque_2=self.remolque)
            | models.Q(programacion_remolque_2__remolque=self.remolque)
            | models.Q(programacion_remolque_2__remolque_1=self.remolque)
            | models.Q(programacion_remolque_2__remolque_2=self.remolque),
            estado__in=ProgramacionUnidad.estados_activos(),
        ).exists()
        ocupado_en_recolecta = ProgramacionRecolecta.objects.filter(
            remolque=self.remolque,
            estado_operativo__in=ProgramacionRecolecta.estados_activos(),
        ).exists()
        ocupado_en_huamantla = ProgramacionHuamantla.objects.filter(
            models.Q(remolque_1=self.remolque) | models.Q(remolque_2=self.remolque),
            estado_operativo__in=ProgramacionHuamantla.estados_activos(),
        ).exists()
        self.remolque.disponible = disponible_por_almacen and not ocupado_en_viaje and not ocupado_en_recolecta and not ocupado_en_huamantla
        self.remolque.save(update_fields=['ubicacion_actual', 'disponible'])

    def __str__(self):
        return f'{self.remolque} - {self.area} - {self.estatus}'


class AlertaIA(models.Model):
    class Prioridad(models.TextChoices):
        ALTA = 'Alta', 'Alta'
        MEDIA = 'Media', 'Media'
        BAJA = 'Baja', 'Baja'

    modulo = models.CharField('Modulo', max_length=80)
    responsable = models.CharField('Responsable', max_length=120, blank=True)
    prioridad = models.CharField(max_length=20, choices=Prioridad.choices, default=Prioridad.MEDIA)
    mensaje = models.TextField()
    atendida = models.BooleanField(default=False)
    usuario_creo = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='alertas_ia_creadas',
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['atendida', '-fecha_creacion']
        verbose_name = 'Alerta IA'
        verbose_name_plural = 'Alertas IA'

    def __str__(self):
        return f'{self.modulo} - {self.prioridad}'


class ConsultaAdminIA(models.Model):
    class TipoConsulta(models.TextChoices):
        CONFIGURACION = 'Configuracion', 'Configuracion'
        USUARIOS = 'Usuarios y permisos', 'Usuarios y permisos'
        PROGRAMACION = 'Programacion', 'Programacion'
        OPERADORES = 'Operadores', 'Operadores'
        COSTOS = 'Costo beneficio', 'Costo beneficio'
        SISTEMA = 'Uso del sistema', 'Uso del sistema'
        OTRO = 'Otro', 'Otro'

    tipo_consulta = models.CharField(
        'Tipo de consulta',
        max_length=40,
        choices=TipoConsulta.choices,
        default=TipoConsulta.SISTEMA,
    )
    pregunta = models.TextField('Pregunta')
    respuesta = models.TextField('Respuesta', blank=True)
    destinatario_usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='consultas_admin_ia_recibidas',
    )
    destinatario_operador = models.ForeignKey(
        'Operador',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='consultas_admin_ia_recibidas',
    )
    mensaje_para_destinatario = models.TextField('Mensaje para usuario u operador', blank=True)
    usuario_creo = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='consultas_admin_ia_creadas',
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Asistente IA Admin'
        verbose_name_plural = 'Asistente IA Admin'

    def __str__(self):
        return f'{self.tipo_consulta} - {self.fecha_creacion:%Y-%m-%d %H:%M}'


class Empresa(models.Model):
    nombre = models.CharField(max_length=150, unique=True)
    nombre_comercial = models.CharField(max_length=150, blank=True)
    rfc = models.CharField(max_length=20, blank=True)
    registro_patronal = models.CharField(max_length=40, blank=True)
    regimen_fiscal = models.CharField(max_length=160, blank=True)
    retencion_iva = models.CharField(max_length=80, blank=True)
    pais = models.CharField(max_length=80, default='MEXICO', blank=True)
    codigo_postal = models.CharField(max_length=10, blank=True)
    estado = models.CharField(max_length=120, blank=True)
    municipio = models.CharField(max_length=120, blank=True)
    localidad = models.CharField(max_length=120, blank=True)
    colonia = models.CharField(max_length=160, blank=True)
    calle = models.CharField(max_length=180, blank=True)
    numero_exterior = models.CharField(max_length=30, blank=True)
    numero_interior = models.CharField(max_length=30, blank=True)
    telefonos = models.CharField(max_length=120, blank=True)
    usuario_timbrado = models.CharField(max_length=120, blank=True)
    password_timbrado = models.CharField(max_length=120, blank=True)
    api_key_timbrado = models.CharField(max_length=180, blank=True)
    timbrar_pruebas = models.BooleanField(default=True)
    varios_centros_imss = models.BooleanField(default=False)
    solicitar_cambio_password = models.BooleanField(default=False)
    dias_cambio_password = models.PositiveIntegerField(default=30)
    usuarios_inactivos = models.BooleanField(default=False)
    logo = models.ImageField(
        upload_to='logos_empresas/',
        validators=[FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png'])],
        null=True,
        blank=True,
    )
    color_encabezado = models.CharField(max_length=20, default='0d6efd', blank=True)
    color_pie_pagina = models.CharField(max_length=20, default='0d6efd', blank=True)
    activa = models.BooleanField(default=True)
    administrador_maestro = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='empresas_administradas_maestro',
    )
    usuarios = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name='empresas_erp',
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['nombre']
        verbose_name = 'Empresa'
        verbose_name_plural = 'Empresas'

    def __str__(self):
        return self.nombre_comercial or self.nombre

    @property
    def domicilio_fiscal_texto(self):
        partes = [
            self.calle,
            self.numero_exterior,
            self.numero_interior,
            self.colonia,
            self.localidad,
            self.municipio,
            self.estado,
            self.codigo_postal,
            self.pais,
        ]
        return ', '.join(parte for parte in partes if parte)


class PaisERP(models.Model):
    codigo = models.CharField(max_length=8, unique=True)
    nombre = models.CharField(max_length=120)
    moneda = models.CharField(max_length=40, default='PESOS')
    origen_mercancia = models.BooleanField(default=False)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ['codigo']
        verbose_name = 'Pais / moneda'
        verbose_name_plural = 'Paises / monedas'

    def __str__(self):
        return f'{self.codigo} - {self.nombre}'


class EstadoERP(models.Model):
    pais = models.ForeignKey(PaisERP, on_delete=models.PROTECT, related_name='estados')
    codigo = models.CharField(max_length=8)
    nombre = models.CharField(max_length=120)
    abreviacion = models.CharField(max_length=12, blank=True)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ['pais__codigo', 'codigo']
        unique_together = ('pais', 'codigo')
        verbose_name = 'Estado / entidad'
        verbose_name_plural = 'Estados / entidades'

    def __str__(self):
        return f'{self.codigo} - {self.nombre}'


class CuentaCorreoERP(models.Model):
    class TipoCuenta(models.TextChoices):
        FACTURAS = 'facturas', 'Para enviar facturas'
        VIAJES = 'viajes', 'Para enviar viajes'
        CARTAS_PORTE = 'cartas_porte', 'Para enviar cartas porte'
        ORDENES_COMPRA = 'ordenes_compra', 'Para enviar ordenes de compra'
        LIQUIDACIONES = 'liquidaciones', 'Para enviar liquidaciones'
        NOMINAS = 'nominas', 'Para enviar recibos de nominas'
        ESTADO_CUENTA = 'estado_cuenta', 'Para enviar estado de cuenta'
        COMPLEMENTO_PAGO = 'complemento_pago', 'Para enviar complemento de pago'
        COTIZACION = 'cotizacion', 'Para enviar cotizacion'
        REPORTES = 'reportes', 'Para enviar reportes'
        RETENCIONES = 'retenciones', 'Para retenciones'
        SOPORTE = 'soporte', 'Soporte / avisos'

    class Seguridad(models.TextChoices):
        NINGUNA = 'ninguna', 'Ninguna'
        SSL = 'ssl', 'SSL'
        TLS = 'tls', 'TLS'

    empresa = models.ForeignKey(Empresa, on_delete=models.PROTECT, related_name='cuentas_correo')
    tipo_cuenta = models.CharField(max_length=40, choices=TipoCuenta.choices)
    plantilla = models.CharField(max_length=120, blank=True)
    servidor = models.CharField(max_length=160, blank=True)
    puerto = models.PositiveIntegerField(null=True, blank=True)
    usuario = models.CharField(max_length=160, blank=True)
    password = models.CharField(max_length=160, blank=True)
    seguridad = models.CharField(max_length=20, choices=Seguridad.choices, default=Seguridad.NINGUNA)
    remitente_nombre = models.CharField(max_length=160, blank=True)
    correo_respuesta = models.EmailField(blank=True)
    activo = models.BooleanField(default=True)
    actualizado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cuentas_correo_actualizadas',
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['empresa__nombre', 'tipo_cuenta']
        unique_together = ('empresa', 'tipo_cuenta')
        verbose_name = 'Cuenta de correo ERP'
        verbose_name_plural = 'Cuentas de correo ERP'

    def __str__(self):
        return f'{self.empresa} - {self.get_tipo_cuenta_display()}'


class PlantillaCorreoERP(models.Model):
    class TipoPlantilla(models.TextChoices):
        FACTURAS = 'facturas', 'Facturas'
        VIAJES = 'viajes', 'Viajes'
        CARTAS_PORTE = 'cartas_porte', 'Cartas Porte'
        LIQUIDACIONES = 'liquidaciones', 'Liquidaciones'
        NOMINAS = 'nominas', 'Nominas'
        COBRANZA = 'cobranza', 'Cobranza'
        SOPORTE = 'soporte', 'Soporte'
        GENERAL = 'general', 'General'

    empresa = models.ForeignKey(Empresa, on_delete=models.PROTECT, related_name='plantillas_correo')
    codigo = models.CharField(max_length=30)
    descripcion = models.CharField(max_length=180)
    tipo = models.CharField(max_length=40, choices=TipoPlantilla.choices, default=TipoPlantilla.GENERAL)
    asunto = models.CharField(max_length=180, blank=True)
    contenido_html = models.TextField(blank=True)
    activa = models.BooleanField(default=True)
    actualizado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='plantillas_correo_actualizadas',
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['empresa__nombre', 'codigo']
        unique_together = ('empresa', 'codigo')
        verbose_name = 'Plantilla de correo ERP'
        verbose_name_plural = 'Plantillas de correo ERP'

    def __str__(self):
        return f'{self.codigo} - {self.descripcion}'


class MemoERP(models.Model):
    solicitante = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='memos_solicitados',
    )
    usuarios_destino = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name='memos_recibidos',
    )
    descripcion = models.TextField()
    fecha_inicio = models.DateField(default=timezone.localdate)
    hora_inicio = models.TimeField(null=True, blank=True)
    archivo = models.FileField(upload_to='memos/', null=True, blank=True)
    activa = models.BooleanField(default=True)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='memos_creados',
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha_inicio', '-fecha_creacion']
        verbose_name = 'Memo / aviso ERP'
        verbose_name_plural = 'Memos / avisos ERP'

    def __str__(self):
        return f'Memo {self.fecha_inicio} - {self.descripcion[:60]}'


class MemoERPAtencion(models.Model):
    memo = models.ForeignKey(MemoERP, on_delete=models.CASCADE, related_name='atenciones')
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='memos_atendidos')
    comentarios = models.TextField(blank=True)
    fecha_atencion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha_atencion']
        unique_together = ('memo', 'usuario')
        verbose_name = 'Atencion memo ERP'
        verbose_name_plural = 'Atenciones memos ERP'

    def __str__(self):
        return f'{self.usuario} - {self.memo}'


class ConfiguracionPortalOperador(models.Model):
    empresa = models.OneToOneField(
        Empresa,
        on_delete=models.PROTECT,
        related_name='configuracion_portal_operador',
    )
    activo = models.BooleanField(default=True)
    aceptar_viaje = models.BooleanField(default=True)
    validar_codigo = models.BooleanField(default=True)
    checklist_preoperativo = models.BooleanField(default=True)
    bitacora_viaje = models.BooleanField(default=True)
    gastos_viaje = models.BooleanField(default=True)
    evidencias_fotos = models.BooleanField(default=True)
    documentos = models.BooleanField(default=True)
    confirmar_salida = models.BooleanField(default=True)
    confirmar_llegada_cliente = models.BooleanField(default=True)
    confirmar_regreso = models.BooleanField(default=True)
    permitir_rechazo_viaje = models.BooleanField(default=True)
    requiere_foto_unidad = models.BooleanField(default=False)
    requiere_foto_remolque = models.BooleanField(default=False)
    requiere_foto_dolly = models.BooleanField(default=False)
    requiere_evidencia_entrega = models.BooleanField(default=False)
    checklist_config = models.JSONField(default=dict, blank=True)
    evidencias_config = models.JSONField(default=dict, blank=True)
    flujo_config = models.JSONField(default=dict, blank=True)
    reglas_validacion = models.JSONField(default=dict, blank=True)
    observaciones = models.TextField(blank=True)
    actualizado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='configuraciones_portal_operador_actualizadas',
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['empresa__nombre']
        verbose_name = 'Configuracion Portal Operador'
        verbose_name_plural = 'Configuraciones Portal Operador'

    def __str__(self):
        return f'Portal Operador - {self.empresa}'


class ConfiguracionModuloEmpresa(models.Model):
    class Modulo(models.TextChoices):
        VENTAS = 'ventas', 'Ventas'
        PROGRAMACION_REMOLQUES = 'programacion_remolques', 'Programacion remolques'
        PROGRAMACION_UNIDADES = 'programacion_unidades', 'Programacion unidades y operadores'
        RECOLECTA = 'recolecta', 'Recolecta'
        HUAMANTLA = 'huamantla', 'Huamantla'
        ALMACENES = 'almacenes', 'Almacenes'
        DISPONIBILIDAD = 'disponibilidad', 'Disponibilidad'
        VIGILANCIA = 'vigilancia', 'Vigilancia'
        PORTAL_OPERADORES = 'portal_operadores', 'Portal operadores'
        MONITOREO = 'monitoreo', 'Monitoreo'
        CARTA_PORTE = 'carta_porte', 'Carta Porte'
        FACTURACION = 'facturacion', 'Facturacion'
        COBRANZA = 'cobranza', 'Cobranza'
        GASTOS_LIQUIDACIONES = 'gastos_liquidaciones', 'Gastos y liquidaciones'
        NOMINAS = 'nominas', 'Nominas'
        DIESEL = 'diesel', 'Diesel'
        ECM = 'ecm', 'ECM'
        IA_ADMIN = 'ia_admin', 'IA Admin'
        HISTORICO = 'historico', 'Historico viajes'
        NIVEL_SERVICIO = 'nivel_servicio', 'Nivel de servicio'
        PRONOSTICOS = 'pronosticos', 'Pronosticos'

    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.PROTECT,
        related_name='modulos_configurados',
    )
    modulo = models.CharField(max_length=60, choices=Modulo.choices)
    nombre_visible = models.CharField(max_length=120, blank=True)
    activo = models.BooleanField(default=True)
    orden = models.PositiveIntegerField(default=100)
    usa_portal_operador = models.BooleanField(default=False)
    usa_gps = models.BooleanField(default=False)
    requiere_carta_porte = models.BooleanField(default=False)
    requiere_factura = models.BooleanField(default=False)
    obligatorio_para_salida = models.BooleanField(default=False)
    bloquea_salida = models.BooleanField(default=False)
    permite_excepcion = models.BooleanField(default=True)
    configuracion_json = models.JSONField(default=dict, blank=True)
    observaciones = models.TextField(blank=True)
    actualizado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='configuraciones_modulos_empresa_actualizadas',
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['empresa__nombre', 'orden', 'modulo']
        unique_together = ('empresa', 'modulo')
        verbose_name = 'Configuracion modulo por empresa'
        verbose_name_plural = 'Configuraciones modulos por empresa'

    def __str__(self):
        nombre = self.nombre_visible or self.get_modulo_display()
        estado = 'Activo' if self.activo else 'Inactivo'
        return f'{self.empresa} - {nombre} ({estado})'


class PropuestaModuloIA(models.Model):
    class Estado(models.TextChoices):
        PROPUESTA = 'Propuesta', 'Propuesta'
        APROBADA = 'Aprobada', 'Aprobada'
        RECHAZADA = 'Rechazada', 'Rechazada'
        EJECUTADA = 'Ejecutada', 'Ejecutada'

    solicitud_original = models.TextField('Solicitud original')
    nombre_modulo = models.CharField('Nombre del modulo', max_length=150)
    descripcion = models.TextField(blank=True)
    objetivo = models.TextField(blank=True)
    usuarios_destino = models.TextField('Usuarios que lo usaran', blank=True)
    campos_requeridos = models.TextField(blank=True)
    campos_opcionales = models.TextField(blank=True)
    pestanas = models.TextField('Pestanas', blank=True)
    acciones = models.TextField(blank=True)
    permisos = models.TextField(blank=True)
    conexiones = models.TextField(blank=True)
    reportes = models.TextField(blank=True)
    reglas_validacion = models.TextField(blank=True)
    semaforos = models.TextField(blank=True)
    exportacion_excel = models.BooleanField(default=True)
    requiere_archivos = models.BooleanField(default=False)
    requiere_migracion = models.BooleanField(default=True)
    archivos_estimados = models.TextField(blank=True)
    riesgos = models.TextField(blank=True)
    vista_previa = models.TextField(blank=True)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.PROPUESTA)
    consulta = models.ForeignKey(
        ConsultaAdminIA,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='propuestas_modulos',
    )
    usuario_solicito = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='propuestas_modulos_solicitadas',
    )
    usuario_aprobo = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='propuestas_modulos_aprobadas',
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_decision = models.DateTimeField(null=True, blank=True)
    bitacora = models.TextField(blank=True)

    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Propuesta IA de modulo'
        verbose_name_plural = 'Propuestas IA de modulos'

    def aprobar(self, usuario):
        self.estado = self.Estado.APROBADA
        self.usuario_aprobo = usuario
        self.fecha_decision = timezone.now()
        entrada = f'{timezone.now():%Y-%m-%d %H:%M} - Aprobada por {usuario}. Pendiente de ejecucion controlada.'
        self.bitacora = f'{self.bitacora}\n{entrada}'.strip()
        self.save(update_fields=['estado', 'usuario_aprobo', 'fecha_decision', 'bitacora'])

    def rechazar(self, usuario):
        self.estado = self.Estado.RECHAZADA
        self.usuario_aprobo = usuario
        self.fecha_decision = timezone.now()
        entrada = f'{timezone.now():%Y-%m-%d %H:%M} - Rechazada por {usuario}.'
        self.bitacora = f'{self.bitacora}\n{entrada}'.strip()
        self.save(update_fields=['estado', 'usuario_aprobo', 'fecha_decision', 'bitacora'])

    def __str__(self):
        return f'{self.nombre_modulo} - {self.estado}'


class NotificacionERP(models.Model):
    modulo_destino = models.CharField('Modulo destino', max_length=120, blank=True)
    operador_destino = models.ForeignKey(
        'Operador',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='notificaciones_erp',
    )
    titulo = models.CharField(max_length=120, default='Notificacion ERP')
    mensaje = models.TextField()
    tipo = models.CharField(max_length=30, default='Sirena')
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notificaciones_erp_creadas',
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_expiracion = models.DateTimeField(null=True, blank=True)
    activa = models.BooleanField(default=True)

    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Notificacion ERP'
        verbose_name_plural = 'Notificaciones ERP'

    def __str__(self):
        destino = self.operador_destino or self.modulo_destino or 'General'
        return f'{destino} - {self.titulo}'


class TipoCambioDiario(models.Model):
    class Moneda(models.TextChoices):
        USD = 'USD', 'USD'
        EUR = 'EUR', 'EUR'
        MXN = 'MXN', 'MXN'

    fecha = models.DateField(default=timezone.localdate)
    moneda = models.CharField(max_length=10, choices=Moneda.choices, default=Moneda.USD)
    tipo_cambio = models.DecimalField(max_digits=12, decimal_places=6)
    fuente = models.CharField(max_length=120, blank=True)
    observaciones = models.TextField(blank=True)
    capturado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tipos_cambio_capturados',
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha', 'moneda']
        unique_together = ('fecha', 'moneda')
        verbose_name = 'Tipo de cambio diario'
        verbose_name_plural = 'Tipos de cambio diarios'

    def __str__(self):
        return f'{self.fecha} {self.moneda} {self.tipo_cambio}'


class AvisoInicioERP(models.Model):
    class TipoAviso(models.TextChoices):
        CAPACITACION = 'Capacitacion', 'Capacitacion'
        CURSO = 'Curso', 'Curso'
        COMUNICADO = 'Comunicado', 'Comunicado'
        SOPORTE = 'Soporte', 'Soporte'

    titulo = models.CharField(max_length=160)
    tipo = models.CharField(max_length=30, choices=TipoAviso.choices, default=TipoAviso.COMUNICADO)
    mensaje = models.TextField()
    fecha_evento = models.DateTimeField(null=True, blank=True)
    url_accion = models.URLField(blank=True)
    texto_boton = models.CharField(max_length=80, default='OK')
    modulo_destino = models.CharField(max_length=120, blank=True)
    activo = models.BooleanField(default=True)
    mostrar_desde = models.DateField(default=timezone.localdate)
    mostrar_hasta = models.DateField(null=True, blank=True)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='avisos_inicio_creados',
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-mostrar_desde', '-fecha_creacion']
        verbose_name = 'Aviso de inicio ERP'
        verbose_name_plural = 'Avisos de inicio ERP'

    def vigente(self):
        hoy = timezone.localdate()
        return self.activo and self.mostrar_desde <= hoy and (not self.mostrar_hasta or self.mostrar_hasta >= hoy)

    def __str__(self):
        return self.titulo


class AvisoInicioERPLeido(models.Model):
    aviso = models.ForeignKey(AvisoInicioERP, on_delete=models.CASCADE, related_name='lecturas')
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='avisos_inicio_leidos')
    no_volver_mostrar = models.BooleanField(default=False)
    fecha_lectura = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha_lectura']
        unique_together = ('aviso', 'usuario')
        verbose_name = 'Aviso de inicio leido'
        verbose_name_plural = 'Avisos de inicio leidos'

    def __str__(self):
        return f'{self.usuario} - {self.aviso}'


class FlujoModuloIA(models.Model):
    nombre = models.CharField(max_length=160, unique=True)
    descripcion = models.TextField(blank=True)
    modulo_origen = models.CharField(max_length=120)
    evento_disparador = models.CharField(max_length=120)
    modulo_destino = models.CharField(max_length=120)
    accion = models.TextField()
    activo = models.BooleanField(default=True)
    requiere_aprobacion = models.BooleanField(default=False)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='flujos_modulo_ia_creados',
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['modulo_origen', 'evento_disparador']
        verbose_name = 'Flujo entre modulos IA'
        verbose_name_plural = 'Flujos entre modulos IA'

    def __str__(self):
        return f'{self.modulo_origen} -> {self.modulo_destino}'


class BitacoraFlujoModuloIA(models.Model):
    class Estado(models.TextChoices):
        EJECUTADO = 'Ejecutado', 'Ejecutado'
        PENDIENTE = 'Pendiente', 'Pendiente'
        ERROR = 'Error', 'Error'

    flujo = models.ForeignKey(
        FlujoModuloIA,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='bitacora',
    )
    evento = models.CharField(max_length=120)
    modulo_origen = models.CharField(max_length=120)
    modulo_destino = models.CharField(max_length=120)
    objeto_modelo = models.CharField(max_length=120, blank=True)
    objeto_id = models.PositiveIntegerField(null=True, blank=True)
    mensaje = models.TextField()
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.EJECUTADO)
    datos = models.JSONField(default=dict, blank=True)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='bitacoras_flujo_modulo_ia',
    )
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha']
        verbose_name = 'Bitacora flujo modulo IA'
        verbose_name_plural = 'Bitacora flujos modulos IA'

    def __str__(self):
        return f'{self.evento} - {self.estado}'


class ConectorExternoIA(models.Model):
    class TipoConexion(models.TextChoices):
        REST_API = 'REST API', 'REST API'
        WEBHOOK = 'Webhook', 'Webhook'
        ARCHIVO = 'Archivo', 'Archivo / Excel / CSV'
        BASE_DATOS = 'Base de datos', 'Base de datos'
        OTRO = 'Otro', 'Otro'

    class Direccion(models.TextChoices):
        ENTRADA = 'Entrada', 'Entrada al ERP'
        SALIDA = 'Salida', 'Salida del ERP'
        BIDIRECCIONAL = 'Bidireccional', 'Bidireccional'

    nombre = models.CharField(max_length=160, unique=True)
    sistema_externo = models.CharField(max_length=160)
    tipo_conexion = models.CharField(max_length=40, choices=TipoConexion.choices, default=TipoConexion.REST_API)
    direccion = models.CharField(max_length=40, choices=Direccion.choices, default=Direccion.ENTRADA)
    modulo_destino = models.CharField(max_length=120, blank=True)
    evento_disparador = models.CharField(max_length=120, blank=True)
    url_base = models.URLField(blank=True)
    endpoint_principal = models.CharField(max_length=220, blank=True)
    metodo_http = models.CharField(max_length=12, default='GET')
    autenticacion = models.CharField(max_length=120, blank=True)
    requiere_secretos = models.BooleanField(default=True)
    mapeo_datos = models.JSONField(default=dict, blank=True)
    reglas_validacion = models.JSONField(default=dict, blank=True)
    frecuencia = models.CharField(max_length=120, blank=True)
    activo = models.BooleanField(default=False)
    probado = models.BooleanField(default=False)
    observaciones = models.TextField(blank=True)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='conectores_externos_ia_creados',
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['sistema_externo', 'modulo_destino', 'nombre']
        verbose_name = 'Conector externo IA'
        verbose_name_plural = 'Conectores externos IA'

    def __str__(self):
        return f'{self.sistema_externo} -> {self.modulo_destino or "ERP"}'


class BitacoraConectorExternoIA(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = 'Pendiente', 'Pendiente'
        EJECUTADO = 'Ejecutado', 'Ejecutado'
        ERROR = 'Error', 'Error'

    conector = models.ForeignKey(ConectorExternoIA, on_delete=models.CASCADE, related_name='bitacora')
    evento = models.CharField(max_length=120)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.PENDIENTE)
    mensaje = models.TextField()
    payload_entrada = models.JSONField(default=dict, blank=True)
    payload_salida = models.JSONField(default=dict, blank=True)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='bitacoras_conectores_externos_ia',
    )
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha']
        verbose_name = 'Bitacora conector externo IA'
        verbose_name_plural = 'Bitacora conectores externos IA'

    def __str__(self):
        return f'{self.conector} - {self.estado}'


class GrupoOperacionIA(models.Model):
    nombre = models.CharField('Nombre del grupo', max_length=150, unique=True)
    area = models.CharField(max_length=120, blank=True)
    responsable = models.CharField(max_length=120, blank=True)
    instrucciones = models.TextField(
        'Instrucciones para responder',
        blank=True,
        help_text='Criterios, tono, pasos y responsables para este grupo.',
    )
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['nombre']
        verbose_name = 'Grupo de operacion IA'
        verbose_name_plural = 'Grupos de operacion IA'

    def __str__(self):
        return self.nombre


class CasoOperacionIA(models.Model):
    class Estado(models.TextChoices):
        NUEVO = 'Nuevo', 'Nuevo'
        SUGERIDO = 'Sugerido', 'Sugerido'
        APROBADO = 'Aprobado', 'Aprobado'
        APRENDIDO = 'Aprendido', 'Aprendido'

    grupo = models.ForeignKey(
        GrupoOperacionIA,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='casos',
    )
    modulo_relacionado = models.CharField(max_length=120, blank=True)
    remitente = models.CharField(max_length=120, blank=True)
    mensaje_recibido = models.TextField()
    respuesta_sugerida = models.TextField(blank=True)
    accion_recomendada = models.TextField(blank=True)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.NUEVO)
    usuario_registro = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='casos_operacion_ia_registrados',
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Caso de operacion IA'
        verbose_name_plural = 'Casos de operacion IA'

    def __str__(self):
        grupo = self.grupo.nombre if self.grupo else 'Sin grupo'
        return f'{grupo} - {self.fecha_creacion:%Y-%m-%d %H:%M}'


class CanalWhatsAppIA(models.Model):
    nombre = models.CharField(max_length=150)
    telefono_o_id = models.CharField('Telefono o ID externo', max_length=120, blank=True)
    grupo_operacion = models.ForeignKey(
        GrupoOperacionIA,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='canales_whatsapp',
    )
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['nombre']
        verbose_name = 'Canal WhatsApp IA'
        verbose_name_plural = 'Canales WhatsApp IA'

    def __str__(self):
        return self.nombre


class MensajeWhatsAppIA(models.Model):
    canal = models.ForeignKey(
        CanalWhatsAppIA,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='mensajes',
    )
    grupo_operacion = models.ForeignKey(
        GrupoOperacionIA,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='mensajes_whatsapp',
    )
    remitente = models.CharField(max_length=150, blank=True)
    telefono_remitente = models.CharField(max_length=80, blank=True)
    whatsapp_message_id = models.CharField(max_length=180, blank=True, db_index=True)
    tipo_mensaje = models.CharField(max_length=40, blank=True)
    mensaje = models.TextField()
    respuesta_sugerida = models.TextField(blank=True)
    caso_generado = models.ForeignKey(
        CasoOperacionIA,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='mensajes_whatsapp',
    )
    procesado = models.BooleanField(default=False)
    fecha_mensaje = models.DateTimeField(null=True, blank=True)
    fecha_recepcion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha_recepcion']
        verbose_name = 'Mensaje WhatsApp IA'
        verbose_name_plural = 'Mensajes WhatsApp IA'

    def __str__(self):
        return f'{self.remitente or self.telefono_remitente} - {self.fecha_recepcion:%Y-%m-%d %H:%M}'


class Unidad(models.Model):
    class TipoUnidad(models.TextChoices):
        TRAILER = 'Trailer', 'Trailer'
        TORTON = 'Torton', 'Torton'
        YIYO = 'Yiyo', 'Yiyo'
        CAMIONETA_3_TONELADAS = 'Camioneta 3 toneladas', 'Camioneta 3 toneladas'
        CAMIONETA_5_TONELADAS = 'Camioneta 5 toneladas', 'Camioneta 5 toneladas'

    class AreaOperativa(models.TextChoices):
        REPARTO = 'Reparto', 'Reparto'
        RECOLECTA = 'Recolecta', 'Recolecta'
        TOLVAS = 'Tolvas', 'Tolvas'
        COMPARTIDA = 'Compartida', 'Compartida / autorizada para ambos'

    numero_economico = models.CharField(max_length=50, unique=True)
    tipo_unidad = models.CharField(max_length=30, choices=TipoUnidad.choices)
    area_operativa = models.CharField(
        'Area operativa',
        max_length=20,
        choices=AreaOperativa.choices,
        default=AreaOperativa.REPARTO,
    )
    placa = models.CharField(max_length=20, blank=True)
    permiso_federal = models.BooleanField(default=False)
    permiso_full = models.BooleanField(default=False)
    configuracion_vehicular = models.CharField(max_length=80, blank=True)
    permiso_sct = models.CharField('Permiso SCT', max_length=80, blank=True)
    numero_permiso_sct = models.CharField('Numero permiso SCT', max_length=80, blank=True)
    aseguradora = models.CharField(max_length=160, blank=True)
    poliza_responsabilidad_civil = models.CharField(max_length=120, blank=True)
    poliza_medio_ambiente = models.CharField(max_length=120, blank=True)
    disponible = models.BooleanField(default=True)
    kilometraje_actual = models.PositiveIntegerField('Kilometraje actual', null=True, blank=True)

    class Meta:
        ordering = ['numero_economico']
        verbose_name = 'Unidad'
        verbose_name_plural = 'Unidades'
        permissions = [
            ('can_cancelar_unidad', 'Puede cancelar unidad'),
            ('can_bloquear_unidad', 'Puede bloquear unidad'),
        ]

    def save(self, *args, **kwargs):
        if not self.placa.strip():
            self.disponible = False
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.numero_economico} - {self.tipo_unidad}'


class PronosticoUnidad(models.Model):
    class TipoAlerta(models.TextChoices):
        MANTENIMIENTO_A = 'Mantenimiento A', 'Mantenimiento A'
        MANTENIMIENTO_B = 'Mantenimiento B', 'Mantenimiento B'
        MANTENIMIENTO_C = 'Mantenimiento C', 'Mantenimiento C'
        MANTENIMIENTO_D = 'Mantenimiento D', 'Mantenimiento D'
        MANTENIMIENTO_E = 'Mantenimiento E', 'Mantenimiento E'
        MANTENIMIENTO_F = 'Mantenimiento F', 'Mantenimiento F'
        MANTENIMIENTO_G = 'Mantenimiento G', 'Mantenimiento G'
        VERIFICACION = 'Verificacion', 'Verificacion'
        CHECKLIST = 'Detalle checklist', 'Detalle checklist'
        OTRO = 'Otro', 'Otro'

    unidad = models.ForeignKey(Unidad, on_delete=models.PROTECT, related_name='pronosticos')
    tipo_alerta = models.CharField('Tipo de alerta', max_length=40, choices=TipoAlerta.choices)
    mensaje = models.TextField('Mensaje / alarma')
    operador_notificado = models.ForeignKey(
        'Operador',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pronosticos_unidad_notificados',
    )
    fecha_limite = models.DateField('Fecha limite', null=True, blank=True)
    km_reportado = models.PositiveIntegerField('Kilometraje reportado', null=True, blank=True)
    checklist_origen = models.ForeignKey(
        'ChecklistPreoperativo',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pronosticos_generados',
    )
    activo = models.BooleanField(default=True)
    atendido = models.BooleanField(default=False)
    fecha_atendido = models.DateTimeField(null=True, blank=True)
    usuario_creo = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pronosticos_unidad_creados',
    )
    usuario_atendio = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pronosticos_unidad_atendidos',
    )
    observaciones = models.TextField(blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-activo', '-fecha_creacion']
        verbose_name = 'Pronostico'
        verbose_name_plural = 'Pronosticos'

    @property
    def bloquea_unidad(self):
        if not self.activo or self.atendido or not self.fecha_creacion:
            return False
        return timezone.now() - self.fecha_creacion >= timedelta(days=3)

    def marcar_atendido(self, user=None):
        self.atendido = True
        self.activo = False
        self.fecha_atendido = timezone.now()
        if user and user.is_authenticated:
            self.usuario_atendio = user
        self.save(update_fields=['atendido', 'activo', 'fecha_atendido', 'usuario_atendio', 'fecha_actualizacion'])

    def __str__(self):
        return f'{self.unidad} - {self.tipo_alerta}'


class CargaDiesel(models.Model):
    class TipoMovimiento(models.TextChoices):
        SALIDA = 'Salida de viaje', 'Salida de viaje'
        LLEGADA = 'Llegada de viaje', 'Llegada de viaje'

    class Area(models.TextChoices):
        RECOLECTA = 'Recolecta', 'Recolecta'
        PATIOS = 'Patios', 'Patios'
        REPARTO = 'Reparto', 'Reparto'
        HUAMANTLA = 'Huamantla', 'Huamantla'
        ARANDANOS = 'Arandanos', 'Arandanos'
        NUEVOS_PROYECTOS = 'Nuevos proyectos', 'Nuevos proyectos'
        SUPERVISIONES = 'Supervisiones', 'Supervisiones'
        OTRA = 'Otra', 'Otra'

    class EstadoDocumentosOperador(models.TextChoices):
        PENDIENTE = 'Pendiente', 'Pendiente'
        ACEPTADO = 'Aceptado', 'Aceptado por operador'
        DEVUELTO = 'Devuelto', 'Devuelto a Estacion Diesel'
        RECHAZADO = 'Rechazado', 'No entregados / no firmo'

    fecha_hora = models.DateTimeField(default=timezone.now)
    tipo_movimiento = models.CharField('Movimiento', max_length=30, choices=TipoMovimiento.choices)
    area = models.CharField('Area', max_length=30, choices=Area.choices)
    otra_area = models.CharField('Otra area', max_length=120, blank=True)
    programacion_unidad = models.ForeignKey(
        'ProgramacionUnidad',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cargas_diesel',
    )
    unidad = models.ForeignKey(Unidad, on_delete=models.PROTECT, related_name='cargas_diesel')
    operador = models.ForeignKey('Operador', on_delete=models.PROTECT, related_name='cargas_diesel')
    destino = models.ForeignKey('Destino', on_delete=models.PROTECT, related_name='cargas_diesel')
    litros_a_cargar = models.DecimalField('Litros a cargar', max_digits=10, decimal_places=2, null=True, blank=True)
    litros_cargados = models.DecimalField('Litros cargados', max_digits=10, decimal_places=2, null=True, blank=True)
    km_anterior = models.PositiveIntegerField('KM anterior', null=True, blank=True)
    km_actual = models.PositiveIntegerField('KM actual')
    llanta_auxiliar = models.BooleanField('Trae llanta auxiliar', default=False)
    tiene_golpes = models.BooleanField('Tiene golpes', default=False)
    golpes_unidad = models.BooleanField('Golpes en unidad', default=False)
    golpes_remolque = models.BooleanField('Golpes en remolque', default=False)
    golpes_dolly = models.BooleanField('Golpes en dolly', default=False)
    descripcion_golpes = models.TextField('Descripcion de golpes', blank=True)
    tablones_faltantes = models.BooleanField('Tablones faltantes', default=False)
    cantidad_tablones_faltantes = models.PositiveIntegerField('Cantidad tablones faltantes', null=True, blank=True)
    trae_producto_devolucion = models.BooleanField('Trae producto de devolucion', default=False)
    descripcion_producto_devolucion = models.TextField('Producto de devolucion / regreso', blank=True)
    documentos_entregados = models.BooleanField('Documentos entregados al operador', default=False)
    documentos_unidad = models.BooleanField('Documentos de unidad / torton', default=False)
    documentos_remolque_1 = models.ForeignKey(
        Remolque,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cargas_diesel_documento_remolque_1',
        verbose_name='Documentos remolque 1',
    )
    documentos_remolque_2 = models.ForeignKey(
        Remolque,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cargas_diesel_documento_remolque_2',
        verbose_name='Documentos remolque 2',
    )
    documentos_dolly = models.ForeignKey(
        'Dolly',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cargas_diesel_documento_dolly',
        verbose_name='Documentos dolly',
    )
    carpeta_documentos = models.CharField('Carpeta / sobre entregado', max_length=180, blank=True)
    estado_documentos_operador = models.CharField(
        'Respuesta operador documentos',
        max_length=20,
        choices=EstadoDocumentosOperador.choices,
        default=EstadoDocumentosOperador.PENDIENTE,
    )
    fecha_respuesta_documentos = models.DateTimeField(null=True, blank=True)
    firma_recibido_operador = models.CharField('Firma recibido operador', max_length=180, blank=True)
    observaciones = models.TextField(blank=True)
    usuario_registro = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cargas_diesel_registradas',
    )

    class Meta:
        ordering = ['-fecha_hora']
        verbose_name = 'Estacion Diesel'
        verbose_name_plural = 'Estacion Diesel'

    @property
    def km_recorridos(self):
        if self.km_anterior is None or self.km_actual is None:
            return None
        return max(self.km_actual - self.km_anterior, 0)

    def save(self, *args, **kwargs):
        if self.km_anterior is None and self.unidad_id:
            self.km_anterior = self.unidad.kilometraje_actual
        super().save(*args, **kwargs)
        if self.unidad_id and self.km_actual is not None:
            self.unidad.kilometraje_actual = self.km_actual
            self.unidad.save(update_fields=['kilometraje_actual'])

    def __str__(self):
        return f'{self.unidad} - {self.fecha_hora:%Y-%m-%d %H:%M}'


class RegistroECM(models.Model):
    fecha = models.DateField(default=timezone.localdate)
    programacion_unidad = models.ForeignKey(
        'ProgramacionUnidad',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='registros_ecm',
    )
    unidad = models.ForeignKey(Unidad, on_delete=models.PROTECT, related_name='registros_ecm')
    operador = models.ForeignKey('Operador', on_delete=models.PROTECT, null=True, blank=True, related_name='registros_ecm')
    destino = models.ForeignKey('Destino', on_delete=models.PROTECT, null=True, blank=True, related_name='registros_ecm')
    km_recorridos_lectura = models.DecimalField('Kms. recorridos lectura', max_digits=10, decimal_places=2, null=True, blank=True)
    litros_consumidos_lectura = models.DecimalField('Litros consumidos lectura', max_digits=10, decimal_places=2, null=True, blank=True)
    kms_acumulados_odometro = models.DecimalField('Kms acum. odometro', max_digits=12, decimal_places=2, null=True, blank=True)
    max_rpm = models.PositiveIntegerField('MAX RPM', null=True, blank=True)
    cantidad_frenadas = models.PositiveIntegerField('Cantidad de frenadas', null=True, blank=True)
    velocidad_maxima = models.DecimalField('Velocidad maxima', max_digits=8, decimal_places=2, null=True, blank=True)
    frenadas_panico = models.PositiveIntegerField('Frenadas de panico', null=True, blank=True)
    tiempo_exceso_velocidad = models.DurationField('Tiempo de exceso de velocidad', null=True, blank=True)
    porcentaje_tiempo_exceso_velocidad = models.DecimalField('% tiempo exc. vel.', max_digits=5, decimal_places=2, null=True, blank=True)
    observaciones = models.TextField(blank=True)
    usuario_registro = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='registros_ecm_creados',
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha', '-fecha_creacion']
        verbose_name = 'ECM'
        verbose_name_plural = 'ECM'

    @property
    def rendimiento_lectura(self):
        if not self.km_recorridos_lectura or not self.litros_consumidos_lectura:
            return None
        if self.litros_consumidos_lectura == 0:
            return None
        return self.km_recorridos_lectura / self.litros_consumidos_lectura

    def __str__(self):
        return f'{self.unidad} - {self.fecha}'


class RendimientoDiesel(models.Model):
    carga_diesel = models.OneToOneField(CargaDiesel, on_delete=models.CASCADE, related_name='rendimiento')
    registro_ecm = models.ForeignKey(RegistroECM, on_delete=models.SET_NULL, null=True, blank=True, related_name='rendimientos')
    litros_foraneos = models.DecimalField('Litros foraneos', max_digits=10, decimal_places=2, null=True, blank=True)
    ticket_foraneo = models.CharField('Ticket foraneo', max_length=120, blank=True)
    tolerancia_litros = models.DecimalField('Tolerancia litros', max_digits=10, decimal_places=2, default=0)
    tolerancia_porcentaje = models.DecimalField('Tolerancia %', max_digits=5, decimal_places=2, default=0)
    precio_combustible_litro = models.DecimalField('Precio combustible por litro', max_digits=10, decimal_places=2, default=0)
    descuento_nomina = models.DecimalField('Descuento combustible', max_digits=12, decimal_places=2, default=0)
    premio_nomina = models.DecimalField('Bono rendimiento', max_digits=12, decimal_places=2, default=0)
    kms_recorridos_fisico = models.DecimalField('Kms. recorridos fisico', max_digits=10, decimal_places=2, null=True, blank=True)
    litros_consumidos_fisico = models.DecimalField('Litros consumidos fisico', max_digits=10, decimal_places=2, null=True, blank=True)
    observaciones = models.TextField(blank=True)
    usuario_registro = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='rendimientos_diesel_creados',
    )
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-carga_diesel__fecha_hora']
        verbose_name = 'Rendimiento'
        verbose_name_plural = 'Rendimiento'

    @property
    def litros_totales_fisico(self):
        litros = self.litros_consumidos_fisico
        if litros is None and self.carga_diesel_id:
            litros = self.carga_diesel.litros_cargados
        litros = litros or Decimal('0')
        return litros + (self.litros_foraneos or Decimal('0'))

    @property
    def diferencia_kms_lectura_fisico(self):
        if not self.registro_ecm_id or self.registro_ecm.km_recorridos_lectura is None or self.kms_recorridos_fisico is None:
            return None
        return self.registro_ecm.km_recorridos_lectura - self.kms_recorridos_fisico

    @property
    def diferencia_litros_lectura_fisico(self):
        if not self.registro_ecm_id or self.registro_ecm.litros_consumidos_lectura is None:
            return None
        return self.registro_ecm.litros_consumidos_lectura - self.litros_totales_fisico

    @property
    def tolerancia_litros_total(self):
        tolerancia = self.tolerancia_litros or Decimal('0')
        if self.registro_ecm_id and self.registro_ecm.litros_consumidos_lectura is not None:
            tolerancia += self.registro_ecm.litros_consumidos_lectura * (self.tolerancia_porcentaje or Decimal('0')) / Decimal('100')
        return tolerancia

    @property
    def litros_faltantes_cobrables(self):
        if not self.registro_ecm_id or self.registro_ecm.litros_consumidos_lectura is None:
            return Decimal('0')
        faltante = self.litros_totales_fisico - self.registro_ecm.litros_consumidos_lectura - self.tolerancia_litros_total
        return max(faltante, Decimal('0'))

    @property
    def descuento_combustible_calculado(self):
        return self.litros_faltantes_cobrables * (self.precio_combustible_litro or Decimal('0'))

    @property
    def rendimiento_fisico(self):
        kms = self.kms_recorridos_fisico
        if kms is None and self.carga_diesel_id and self.carga_diesel.km_recorridos is not None:
            kms = Decimal(self.carga_diesel.km_recorridos)
        litros = self.litros_totales_fisico
        if not kms or not litros:
            return None
        if litros == 0:
            return None
        return kms / litros

    def save(self, *args, **kwargs):
        self.descuento_nomina = self.descuento_combustible_calculado
        if kwargs.get('update_fields') is not None:
            kwargs['update_fields'] = set(kwargs['update_fields']) | {'descuento_nomina'}
        super().save(*args, **kwargs)

    def __str__(self):
        return f'Rendimiento {self.carga_diesel}'


class NominaOperador(models.Model):
    class MotivoRevision(models.TextChoices):
        SIN_REVISION = 'Sin revision', 'Sin revision'
        FALTA = 'Falta', 'Falta'
        TEMA_PERSONAL = 'Tema personal', 'Tema personal'
        INCAPACIDAD = 'Incapacidad', 'Incapacidad'
        PERMISO = 'Permiso', 'Permiso'
        OTRO = 'Otro', 'Otro'

    operador = models.ForeignKey('Operador', on_delete=models.PROTECT, related_name='nominas')
    numero_empleado = models.CharField('Numero empleado', max_length=30, blank=True)
    semana_inicio = models.DateField('Semana inicio')
    semana_fin = models.DateField('Semana fin')
    viaje_1 = models.CharField('Viaje 1', max_length=30, blank=True)
    viaje_2 = models.CharField('Viaje 2', max_length=30, blank=True)
    viaje_3 = models.CharField('Viaje 3', max_length=30, blank=True)
    viaje_4 = models.CharField('Viaje 4', max_length=30, blank=True)
    viaje_5 = models.CharField('Viaje 5', max_length=30, blank=True)
    viaje_6 = models.CharField('Viaje 6', max_length=30, blank=True)
    viaje_7 = models.CharField('Viaje 7', max_length=30, blank=True)
    viaje_8 = models.CharField('Viaje 8', max_length=30, blank=True)
    viaje_9 = models.CharField('Viaje 9', max_length=30, blank=True)
    viaje_10 = models.CharField('Viaje 10', max_length=30, blank=True)
    cono = models.DecimalField('Cono', max_digits=12, decimal_places=2, default=0)
    premio = models.DecimalField('Premio', max_digits=12, decimal_places=2, default=0)
    estancia = models.DecimalField('Estancia', max_digits=12, decimal_places=2, default=0)
    recoleccion = models.DecimalField('Recoleccion', max_digits=12, decimal_places=2, default=0)
    diesel_casetas = models.DecimalField('Diesel - Casetas', max_digits=12, decimal_places=2, default=0)
    asistencia_martes_1 = models.CharField('Martes 1', max_length=5, blank=True)
    asistencia_miercoles_1 = models.CharField('Miercoles 1', max_length=5, blank=True)
    asistencia_jueves = models.CharField('Jueves', max_length=5, blank=True)
    asistencia_viernes = models.CharField('Viernes', max_length=5, blank=True)
    asistencia_sabado = models.CharField('Sabado', max_length=5, blank=True)
    asistencia_domingo = models.CharField('Domingo', max_length=5, blank=True)
    asistencia_lunes = models.CharField('Lunes', max_length=5, blank=True)
    total_viajes = models.PositiveIntegerField('Viajes realizados', default=0)
    total_asistencias = models.PositiveIntegerField('Asistencias', default=0)
    total_faltas_revision = models.PositiveIntegerField('Dias por revisar', default=0)
    motivo_revision = models.CharField(
        'Motivo asistencia/falta',
        max_length=30,
        choices=MotivoRevision.choices,
        default=MotivoRevision.SIN_REVISION,
    )
    total_costo_viajes = models.DecimalField('Costo viajes semana', max_digits=12, decimal_places=2, default=0)
    pago_dia = models.DecimalField('Pago del dia', max_digits=10, decimal_places=2, default=0)
    pago_viajes = models.DecimalField('Pago por viajes', max_digits=12, decimal_places=2, default=0)
    descuentos_rendimiento = models.DecimalField('Descuentos rendimiento', max_digits=12, decimal_places=2, default=0)
    premio_rendimiento = models.DecimalField('Premio buen rendimiento', max_digits=12, decimal_places=2, default=0)
    otros_descuentos = models.DecimalField('Otros descuentos', max_digits=12, decimal_places=2, default=0)
    bonos = models.DecimalField('Bonos', max_digits=12, decimal_places=2, default=0)
    total_nomina = models.DecimalField('Total nomina', max_digits=12, decimal_places=2, default=0)
    observaciones = models.TextField(blank=True)
    usuario_actualizo = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='nominas_actualizadas',
    )
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-semana_inicio', 'operador__nombre']
        verbose_name = 'Nomina'
        verbose_name_plural = 'Nominas'
        unique_together = ('operador', 'semana_inicio')

    def recalcular_total(self):
        self.total_nomina = (
            (self.pago_dia or Decimal('0')) * Decimal(self.total_asistencias or 0)
            + (self.pago_viajes or Decimal('0'))
            + (self.premio_rendimiento or Decimal('0'))
            + (self.bonos or Decimal('0'))
            + (self.cono or Decimal('0'))
            + (self.premio or Decimal('0'))
            + ((self.estancia or Decimal('0')) * Decimal('167'))
            + ((self.recoleccion or Decimal('0')) * Decimal('167'))
            - (self.descuentos_rendimiento or Decimal('0'))
            - (self.otros_descuentos or Decimal('0'))
            - (self.diesel_casetas or Decimal('0'))
        )

    def save(self, *args, **kwargs):
        self.recalcular_total()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.operador} - {self.semana_inicio} a {self.semana_fin}'


class RegistroAsistenciaOperador(models.Model):
    class TipoChecada(models.TextChoices):
        ENTRADA = 'Entrada', 'Entrada'
        SALIDA = 'Salida', 'Salida'
        ASISTENCIA = 'Asistencia', 'Asistencia'

    class Fuente(models.TextChoices):
        RELOJ_CHECADOR = 'Reloj checador', 'Reloj checador'
        IMPORTACION = 'Importacion', 'Importacion'
        MANUAL_ADMIN = 'Manual Admin', 'Manual Admin'

    operador = models.ForeignKey('Operador', on_delete=models.PROTECT, related_name='checadas_asistencia')
    fecha = models.DateField(default=timezone.localdate)
    hora = models.TimeField(null=True, blank=True)
    tipo_checada = models.CharField(max_length=20, choices=TipoChecada.choices, default=TipoChecada.ASISTENCIA)
    fuente = models.CharField(max_length=30, choices=Fuente.choices, default=Fuente.RELOJ_CHECADOR)
    dispositivo = models.CharField(max_length=120, blank=True)
    valida_nomina = models.BooleanField('Cuenta para nomina', default=True)
    observaciones = models.TextField(blank=True)
    usuario_registro = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='checadas_operadores_registradas',
    )
    fecha_registro = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha', '-hora', 'operador__nombre']
        verbose_name = 'Checada de operador'
        verbose_name_plural = 'Checadas de operadores'
        unique_together = ('operador', 'fecha', 'tipo_checada', 'hora')

    def __str__(self):
        return f'{self.operador} - {self.fecha} - {self.tipo_checada}'


class Dolly(models.Model):
    numero_economico = models.CharField(max_length=50, unique=True)
    placa = models.CharField(max_length=20, blank=True)
    disponible = models.BooleanField(default=True)

    class Meta:
        ordering = ['numero_economico']
        verbose_name = 'Dolly'
        verbose_name_plural = 'Dollys'
        permissions = [
            ('can_cancelar_dolly', 'Puede cancelar dolly'),
            ('can_bloquear_dolly', 'Puede bloquear dolly'),
        ]

    def __str__(self):
        return self.numero_economico


class Operador(models.Model):
    class AreaOperativa(models.TextChoices):
        REPARTO = 'Reparto', 'Reparto'
        RECOLECTA = 'Recolecta', 'Recolecta'
        TOLVAS = 'Tolvas', 'Tolvas'
        COMPARTIDA = 'Compartida', 'Compartida / autorizado para ambos'

    nombre = models.CharField(max_length=120)
    area_operativa = models.CharField(
        'Area operativa',
        max_length=20,
        choices=AreaOperativa.choices,
        default=AreaOperativa.REPARTO,
    )
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='operador',
    )
    telefono = models.CharField('Teléfono', max_length=20, blank=True)
    correo = models.EmailField('Correo', blank=True)
    rfc = models.CharField('RFC', max_length=13, blank=True)
    apodo_1028 = models.CharField('Apodo / 10-28', max_length=80, blank=True)
    fecha_nacimiento = models.DateField('Fecha de nacimiento', null=True, blank=True)
    foto_reconocimiento = models.ImageField(
        'Foto de reconocimiento',
        upload_to='operadores/reconocimiento/',
        null=True,
        blank=True,
        validators=[FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png'])],
    )
    foto_licencia = models.ImageField(
        'Foto de licencia',
        upload_to='operadores/licencias/',
        null=True,
        blank=True,
        validators=[FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png'])],
    )
    tipo_licencia = models.CharField('Tipo de licencia', max_length=80, blank=True)
    numero_licencia = models.CharField('Numero de licencia', max_length=80, blank=True)
    fecha_vigencia_licencia = models.DateField('Fecha vigencia licencia', null=True, blank=True)
    contacto_emergencia = models.CharField('Contacto de emergencia', max_length=120, blank=True)
    telefono_emergencia = models.CharField('Teléfono de emergencia', max_length=20, blank=True)
    pago_dia_nomina = models.DecimalField('Pago diario nomina', max_digits=10, decimal_places=2, default=0)
    observaciones_operador = models.TextField('Observaciones permitidas', blank=True)
    datos_actualizados_por_operador = models.BooleanField(default=False)
    fecha_actualizacion_operador = models.DateTimeField(null=True, blank=True)
    documentos_pendientes_revision = models.BooleanField(default=False)
    revisado_por_admin = models.BooleanField(default=False)
    fecha_revision_admin = models.DateTimeField(null=True, blank=True)
    observaciones_revision_admin = models.TextField(blank=True)
    tuvo_accidente = models.BooleanField('Tuvo accidente', default=False)
    tipo_accidente = models.CharField('Tipo de accidente', max_length=120, blank=True)
    costo_accidente = models.DecimalField(
        'Costo del accidente',
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )
    pendiente_subir_seguridad_vial = models.BooleanField(
        'Pendiente por subir a seguridad vial',
        default=False,
    )
    fecha_bloqueo_seguridad_vial = models.DateTimeField(
        'Fecha bloqueo por seguridad vial',
        null=True,
        blank=True,
    )
    observaciones_accidente = models.TextField('Observaciones accidente', blank=True)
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
        permissions = [
            ('can_bloquear_operador', 'Puede bloquear operador'),
            ('can_desbloquear_operador', 'Puede desbloquear operador'),
            ('can_cancelar_operador', 'Puede cancelar operador'),
        ]

    def save(self, *args, **kwargs):
        documentos_incompletos = (
            not self.licencia_federal
            or not self.medico_actualizado
            or not self.licencia_estatal
        )
        if self.pendiente_subir_seguridad_vial and not self.fecha_bloqueo_seguridad_vial:
            self.fecha_bloqueo_seguridad_vial = timezone.now()
        if documentos_incompletos:
            self.bloqueado = True
            self.disponible = False
        if self.pendiente_subir_seguridad_vial:
            self.bloqueado = True
            self.disponible = False
        super().save(*args, **kwargs)

    def __str__(self):
        return self.nombre

    @property
    def edad(self):
        if not self.fecha_nacimiento:
            return ''
        hoy = timezone.localdate()
        return hoy.year - self.fecha_nacimiento.year - (
            (hoy.month, hoy.day) < (self.fecha_nacimiento.month, self.fecha_nacimiento.day)
        )

    @property
    def estado_licencia(self):
        if not self.fecha_vigencia_licencia:
            return 'Sin fecha'
        hoy = timezone.localdate()
        dias = (self.fecha_vigencia_licencia - hoy).days
        if dias < 0:
            return 'Vencida'
        if dias <= 30:
            return 'Por vencer'
        return 'Vigente'

    @property
    def tiempo_bloqueado_seguridad_vial(self):
        if not self.pendiente_subir_seguridad_vial or not self.fecha_bloqueo_seguridad_vial:
            return ''
        dias = (timezone.now() - self.fecha_bloqueo_seguridad_vial).days
        if dias == 0:
            return 'Menos de 1 día'
        if dias == 1:
            return '1 día'
        return f'{dias} días'


class Destino(models.Model):
    class TipoViaje(models.TextChoices):
        CHICO = 'Chico', 'Chico'
        MEDIANO = 'Mediano', 'Mediano'
        GRANDE = 'Grande', 'Grande'

    destino = models.CharField(max_length=120)
    kilometros = models.PositiveIntegerField()
    tipo_viaje = models.CharField(max_length=20, choices=TipoViaje.choices)
    costo_viaje = models.DecimalField(
        'Costo del viaje',
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )
    domicilio = models.TextField(blank=True)
    municipio = models.CharField(max_length=120, blank=True)
    estado = models.CharField(max_length=120, blank=True)
    codigo_postal = models.CharField(max_length=10, blank=True)
    pais = models.CharField(max_length=80, default='Mexico', blank=True)
    latitud = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitud = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    cliente_relacionado = models.CharField(max_length=160, blank=True)
    horario_salida_convoy = models.TimeField(
        'Horario de salida convoy',
        null=True,
        blank=True,
    )
    horario_llegada_acordada = models.TimeField(
        'Horario de llegada acordada',
        null=True,
        blank=True,
    )
    tiempo_descarga_acordada = models.DurationField(
        'Tiempo de descarga acordada',
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ['destino']
        verbose_name = 'Destino'
        verbose_name_plural = 'Destinos'
        permissions = [
            ('can_cancelar_destino', 'Puede cancelar destino'),
        ]

    def __str__(self):
        return self.destino


class Venta(models.Model):
    class Prioridad(models.TextChoices):
        ALTA = 'Alta', 'Alta'
        MEDIA = 'Media', 'Media'
        BAJA = 'Baja', 'Baja'

    class TipoProducto(models.TextChoices):
        HUEVO = 'Huevo', 'Huevo'
        POLLO_VIVO = 'Pollo vivo', 'Pollo vivo'
        POLLO_PROCESADO = 'Pollo procesado', 'Pollo procesado'
        EMPAQUE = 'Empaque', 'Empaque'
        REJA = 'Reja', 'Reja'
        TOTEM = 'Totem', 'Totem'
        JAULAS = 'Jaulas', 'Jaulas'

    fecha = models.DateField('Fecha', default=timezone.localdate)
    prioridad = models.CharField(max_length=20, choices=Prioridad.choices)
    destino = models.ForeignKey(Destino, on_delete=models.PROTECT)
    cliente = models.CharField(max_length=120)
    numero_cajas = models.PositiveIntegerField('Cajas')
    piezas = models.PositiveIntegerField('Piezas', null=True, blank=True)
    peso = models.DecimalField('Peso', max_digits=10, decimal_places=2, null=True, blank=True)
    tipo_producto = models.CharField('Tipo de producto', max_length=30, choices=TipoProducto.choices, blank=True)
    descripcion_producto = models.TextField()
    comentarios = models.TextField('Observaciones', blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Venta'
        verbose_name_plural = 'Ventas'

    def __str__(self):
        return f'{self.cliente} - {self.destino}'


class ProgramacionRemolque(models.Model):
    venta = models.ForeignKey(Venta, on_delete=models.PROTECT)
    remolque = models.ForeignKey(Remolque, on_delete=models.PROTECT, null=True, blank=True)
    remolque_1 = models.ForeignKey(
        Remolque,
        on_delete=models.PROTECT,
        related_name='programaciones_almacen_como_remolque_1',
        null=True,
        blank=True,
    )
    remolque_2 = models.ForeignKey(
        Remolque,
        on_delete=models.PROTECT,
        related_name='programaciones_almacen_como_remolque_2',
        null=True,
        blank=True,
    )
    numero_remision = models.CharField(max_length=50, blank=True)
    numero_guia = models.CharField(max_length=50, blank=True)
    numero_pedido = models.CharField(max_length=50, blank=True)
    numero_vale_salida = models.CharField(max_length=50, blank=True)
    observaciones_almacen = models.TextField(blank=True)
    fecha_programacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha_programacion']
        verbose_name = 'Programación Remolque'
        verbose_name_plural = 'Programación Remolques'

    def save(self, *args, **kwargs):
        if not self.remolque_id and self.remolque_1_id:
            self.remolque = self.remolque_1
        super().save(*args, **kwargs)
        for remolque in (self.remolque_1, self.remolque_2, self.remolque):
            if remolque and remolque.disponible:
                remolque.disponible = False
                remolque.save(update_fields=['disponible'])

    def __str__(self):
        return f'{self.venta} - {self.remolque}'


class ProgramacionUnidad(models.Model):
    class TipoViaje(models.TextChoices):
        SENCILLO = 'Sencillo', 'Sencillo'
        FULL = 'Full', 'Full'
        TORTON = 'Torton', 'Torton'

    class Estado(models.TextChoices):
        PROGRAMADO = 'Programado', 'Programado'
        EN_VIAJE = 'En viaje', 'En viaje'
        CERRADO = 'Cerrado', 'Cerrado'
        CANCELADO = 'Cancelado', 'Cancelado'

    tipo_viaje = models.CharField(max_length=20, choices=TipoViaje.choices)
    programacion_remolque = models.ForeignKey(
        ProgramacionRemolque,
        on_delete=models.PROTECT,
        related_name='programaciones_unidad_principales',
        null=True,
        blank=True,
    )
    unidad = models.ForeignKey(Unidad, on_delete=models.PROTECT)
    operador = models.ForeignKey(Operador, on_delete=models.PROTECT, null=True, blank=True)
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
    observaciones_programacion = models.TextField(blank=True)
    estado = models.CharField(
        max_length=20,
        choices=Estado.choices,
        default=Estado.PROGRAMADO,
    )
    fecha_programacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha_programacion']
        verbose_name = 'Programación Unidad y Operador'
        verbose_name_plural = 'Programación Unidades y Operadores'

    @classmethod
    def estados_activos(cls):
        return [cls.Estado.PROGRAMADO, cls.Estado.EN_VIAJE]

    def es_activa(self):
        return self.estado in self.estados_activos()

    def _programacion_remolque_principal(self):
        return self.programacion_remolque or self.programacion_remolque_1

    def _programaciones_remolque_asignadas(self):
        return [
            programacion
            for programacion in (
                self.programacion_remolque,
                self.programacion_remolque_1,
                self.programacion_remolque_2,
            )
            if programacion
        ]

    def _remolques_asignados(self):
        remolques = []
        for programacion_remolque in self._programaciones_remolque_asignadas():
            remolques.extend([
                programacion_remolque.remolque,
                programacion_remolque.remolque_1,
                programacion_remolque.remolque_2,
            ])
        return [remolque for remolque in remolques if remolque]

    def _viajes_activos(self):
        viajes = ProgramacionUnidad.objects.filter(estado__in=self.estados_activos())
        if self.pk:
            viajes = viajes.exclude(pk=self.pk)
        return viajes

    def _recurso_asignado_previamente(self, campo, recurso):
        if not self.pk or not recurso:
            return False
        try:
            anterior = ProgramacionUnidad.objects.get(pk=self.pk)
        except ProgramacionUnidad.DoesNotExist:
            return False
        return getattr(anterior, f'{campo}_id') == recurso.pk

    def _recurso_ocupado_por_otro_viaje(self, campo, recurso):
        if not recurso:
            return False
        return self._viajes_activos().filter(**{campo: recurso}).exists()

    def _programacion_remolque_ocupada_por_otro_viaje(self, programacion_remolque):
        if not programacion_remolque:
            return False
        return self._viajes_activos().filter(
            models.Q(programacion_remolque=programacion_remolque)
            | models.Q(programacion_remolque_1=programacion_remolque)
            | models.Q(programacion_remolque_2=programacion_remolque)
        ).exists()

    def _remolque_ocupado_por_otro_viaje(self, remolque):
        if not remolque:
            return False
        return self._viajes_activos().filter(
            models.Q(programacion_remolque__remolque=remolque)
            | models.Q(programacion_remolque__remolque_1=remolque)
            | models.Q(programacion_remolque__remolque_2=remolque)
            | models.Q(programacion_remolque_1__remolque=remolque)
            | models.Q(programacion_remolque_1__remolque_1=remolque)
            | models.Q(programacion_remolque_1__remolque_2=remolque)
            | models.Q(programacion_remolque_2__remolque=remolque)
            | models.Q(programacion_remolque_2__remolque_1=remolque)
            | models.Q(programacion_remolque_2__remolque_2=remolque)
        ).exists()

    def _recurso_ocupado_por_recolecta(self, campo, recurso):
        if not recurso:
            return False
        return ProgramacionRecolecta.objects.filter(
            estado_operativo__in=ProgramacionRecolecta.estados_activos(),
            **{campo: recurso},
        ).exists()

    def _validar_disponibilidad_recurso(self, campo, recurso, mensaje_no_disponible, mensaje_ocupado):
        if not recurso:
            return
        if self._recurso_ocupado_por_otro_viaje(campo, recurso):
            raise ValidationError(mensaje_ocupado)
        if self.es_activa() and not self._recurso_asignado_previamente(campo, recurso):
            from . import disponibilidad

            calculadores = {
                'unidad': disponibilidad.obtener_disponibilidad_unidad,
                'dolly': disponibilidad.obtener_disponibilidad_dolly,
            }
            calculador = calculadores.get(campo)
            if calculador and not calculador(recurso)['disponible']:
                raise ValidationError(mensaje_no_disponible)

    def ocupar_recursos(self):
        recursos = [self.unidad, self.dolly, self.operador] + self._remolques_asignados()
        for recurso in recursos:
            if recurso and hasattr(recurso, 'disponible') and recurso.disponible:
                recurso.disponible = False
                recurso.save(update_fields=['disponible'])

    def liberar_recursos(self):
        recursos = [
            ('unidad', self.unidad),
            ('dolly', self.dolly),
            ('operador', self.operador),
        ]
        for campo, recurso in recursos:
            if (
                recurso
                and not self._recurso_ocupado_por_otro_viaje(campo, recurso)
                and not self._recurso_ocupado_por_recolecta(campo, recurso)
            ):
                recurso.disponible = True
                recurso.save(update_fields=['disponible'])

        for remolque in self._remolques_asignados():
            if (
                not self._remolque_ocupado_por_otro_viaje(remolque)
                and not self._recurso_ocupado_por_recolecta('remolque', remolque)
            ):
                remolque.disponible = True
                remolque.save(update_fields=['disponible'])

    def clean(self):
        programacion_remolque = self._programacion_remolque_principal()

        if (
            self.unidad_id
            and self.unidad.area_operativa == Unidad.AreaOperativa.RECOLECTA
            and not self._recurso_asignado_previamente('unidad', self.unidad)
        ):
            raise ValidationError('Esta unidad es de Recolecta. Para usarla en Reparto marca su area como Compartida.')

        if (
            self.operador_id
            and self.operador.area_operativa == Operador.AreaOperativa.RECOLECTA
            and not self._recurso_asignado_previamente('operador', self.operador)
        ):
            raise ValidationError('Este operador es de Recolecta. Para usarlo en Reparto marca su area como Compartida.')

        if self.es_activa():
            self._validar_disponibilidad_recurso(
                'unidad',
                self.unidad,
                'No se puede programar una unidad no disponible.',
                'Esta unidad ya está ocupada por otro viaje activo.',
            )
            self._validar_disponibilidad_recurso(
                'dolly',
                self.dolly,
                'No se puede programar un dolly no disponible.',
                'Este dolly ya está ocupado por otro viaje activo.',
            )
            for programacion in self._programaciones_remolque_asignadas():
                if self._programacion_remolque_ocupada_por_otro_viaje(programacion):
                    raise ValidationError('Esta programación de remolque ya está ocupada por otro viaje activo.')
            for remolque in self._remolques_asignados():
                if self._remolque_ocupado_por_otro_viaje(remolque):
                    raise ValidationError('Este remolque ya está ocupado por otro viaje activo.')

        if self.operador_id:
            if self._recurso_ocupado_por_otro_viaje('operador', self.operador):
                raise ValidationError('Este operador ya está ocupado por otro viaje activo.')
            if self.es_activa() and not self._recurso_asignado_previamente('operador', self.operador):
                from . import disponibilidad

                if not disponibilidad.obtener_disponibilidad_operador(self.operador)['disponible']:
                    raise ValidationError('No se puede programar un operador no disponible.')
            if self.operador.bloqueado:
                raise ValidationError('No se puede programar un operador bloqueado.')
            documentos_incompletos = (
                not self.operador.licencia_federal
                or not self.operador.medico_actualizado
                or not self.operador.licencia_estatal
            )
            if documentos_incompletos:
                raise ValidationError('El operador no tiene documentos completos.')

        if self.tipo_viaje == self.TipoViaje.SENCILLO:
            tiene_segundo_remolque = (
                self.programacion_remolque_2
                or (programacion_remolque and programacion_remolque.remolque_2_id)
            )
            if not programacion_remolque or tiene_segundo_remolque or self.dolly:
                raise ValidationError('Viaje sencillo requiere 1 remolque, sin segundo remolque ni dolly.')
            if not self.unidad.permiso_federal:
                raise ValidationError('Viaje sencillo requiere unidad con permiso federal.')

        if self.tipo_viaje == self.TipoViaje.FULL:
            tiene_dos_remolques = (
                programacion_remolque
                and (programacion_remolque.remolque_2_id or self.programacion_remolque_2_id)
            )
            if not tiene_dos_remolques or not self.dolly:
                raise ValidationError('Viaje full requiere 2 remolques y 1 dolly.')
            if not self.unidad.permiso_full:
                raise ValidationError('Viaje full requiere unidad con permiso full.')

        if self.tipo_viaje == self.TipoViaje.TORTON:
            if self.unidad.tipo_unidad != Unidad.TipoUnidad.TORTON:
                raise ValidationError('Viaje torton requiere unidad tipo Torton.')
            if self.programacion_remolque or self.programacion_remolque_1 or self.programacion_remolque_2 or self.dolly:
                raise ValidationError('Viaje torton no debe llevar remolques ni dolly.')

    def save(self, *args, **kwargs):
        programacion_anterior = None
        if self.pk:
            try:
                programacion_anterior = ProgramacionUnidad.objects.select_related(
                    'programacion_remolque',
                    'programacion_remolque__remolque',
                    'programacion_remolque__remolque_1',
                    'programacion_remolque__remolque_2',
                    'programacion_remolque_1',
                    'programacion_remolque_1__remolque',
                    'programacion_remolque_1__remolque_1',
                    'programacion_remolque_1__remolque_2',
                    'programacion_remolque_2',
                    'programacion_remolque_2__remolque',
                    'programacion_remolque_2__remolque_1',
                    'programacion_remolque_2__remolque_2',
                    'unidad',
                    'dolly',
                    'operador',
                ).get(pk=self.pk)
            except ProgramacionUnidad.DoesNotExist:
                programacion_anterior = None

        self.full_clean()
        if not self.programacion_remolque_1_id and self.programacion_remolque_id:
            self.programacion_remolque_1 = self.programacion_remolque
        super().save(*args, **kwargs)

        if programacion_anterior:
            programacion_anterior.liberar_recursos()

        if self.es_activa():
            self.ocupar_recursos()
        else:
            self.liberar_recursos()

    def __str__(self):
        return f'{self.tipo_viaje} - {self.unidad}'


class AvisoViajeOperador(models.Model):
    class EstadoAviso(models.TextChoices):
        PENDIENTE = 'Pendiente', 'Pendiente'
        MENSAJE_GENERADO = 'Mensaje generado', 'Mensaje generado'
        ENVIADO = 'Enviado', 'Enviado'
        WHATSAPP_ENVIADO = 'WhatsApp enviado', 'WhatsApp enviado'
        WHATSAPP_ERROR = 'WhatsApp error', 'WhatsApp error'
        SMS_ENVIADO = 'SMS enviado', 'SMS enviado'
        SMS_ERROR = 'SMS error', 'SMS error'
        SIN_TELEFONO = 'Sin teléfono', 'Sin teléfono'
        CODIGO_VERIFICADO = 'Código verificado', 'Código verificado'
        ACEPTADO = 'Aceptado', 'Aceptado'
        RECHAZADO = 'Rechazado', 'Rechazado'
        REASIGNADO = 'Reasignado', 'Reasignado'
        CANCELADO = 'Cancelado', 'Cancelado'

    class MetodoEnvio(models.TextChoices):
        WHATSAPP = 'WhatsApp', 'WhatsApp'
        SMS = 'SMS', 'SMS'
        MANUAL = 'Manual', 'Manual'
        NO_ENVIADO = 'No enviado', 'No enviado'

    class RespuestaOperador(models.TextChoices):
        PENDIENTE = 'Pendiente', 'Pendiente de respuesta'
        ACEPTADO = 'Aceptado', 'Aceptado'
        RECHAZADO = 'Rechazado', 'Rechazado'

    programacion_unidad = models.OneToOneField(
        ProgramacionUnidad,
        on_delete=models.PROTECT,
        related_name='aviso_operador',
        null=True,
        blank=True,
    )
    programacion_recolecta = models.OneToOneField(
        'ProgramacionRecolecta',
        on_delete=models.PROTECT,
        related_name='aviso_operador',
        null=True,
        blank=True,
    )
    programacion_huamantla = models.OneToOneField(
        'ProgramacionHuamantla',
        on_delete=models.PROTECT,
        related_name='aviso_operador',
        null=True,
        blank=True,
    )
    operador = models.ForeignKey(Operador, on_delete=models.PROTECT, related_name='avisos_viaje')
    codigo_verificacion = models.CharField(max_length=12, blank=True)
    codigo_verificado = models.BooleanField(default=False)
    fecha_generacion_codigo = models.DateTimeField(null=True, blank=True)
    codigo_usado = models.BooleanField(default=False)
    fecha_validacion_codigo = models.DateTimeField(null=True, blank=True)
    estado_aviso = models.CharField(
        max_length=20,
        choices=EstadoAviso.choices,
        default=EstadoAviso.PENDIENTE,
    )
    mensaje_generado = models.TextField(blank=True)
    mensaje_sms = models.TextField(blank=True)
    telefono_destino = models.CharField(max_length=20, blank=True)
    metodo_envio = models.CharField(
        max_length=20,
        choices=MetodoEnvio.choices,
        default=MetodoEnvio.NO_ENVIADO,
    )
    respuesta_operador = models.CharField(
        max_length=20,
        choices=RespuestaOperador.choices,
        default=RespuestaOperador.PENDIENTE,
    )
    enviado_automaticamente = models.BooleanField(default=False)
    whatsapp_enviado = models.BooleanField(default=False)
    fecha_envio_whatsapp = models.DateTimeField(null=True, blank=True)
    error_whatsapp = models.TextField(blank=True)
    respuesta_whatsapp = models.TextField(blank=True)
    sms_enviado = models.BooleanField(default=False)
    fecha_envio_sms = models.DateTimeField(null=True, blank=True)
    error_sms = models.TextField(blank=True)
    respuesta_sms = models.TextField(blank=True)
    error_envio = models.TextField(blank=True)
    fecha_envio = models.DateTimeField(null=True, blank=True)
    fecha_respuesta = models.DateTimeField(null=True, blank=True)
    fecha_aceptacion = models.DateTimeField(null=True, blank=True)
    fecha_rechazo = models.DateTimeField(null=True, blank=True)
    motivo_rechazo = models.TextField(blank=True)
    latitud_respuesta = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitud_respuesta = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    autorizado_excepcion = models.BooleanField(default=False)
    autorizado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='avisos_operador_autorizados',
    )
    motivo_autorizacion = models.TextField(blank=True)
    fecha_autorizacion = models.DateTimeField(null=True, blank=True)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='avisos_operador_creados',
    )
    observaciones = models.TextField(blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Aviso de viaje al operador'
        verbose_name_plural = 'Avisos de viaje al operador'

    def generar_codigo(self):
        self.codigo_verificacion = get_random_string(6, allowed_chars='23456789ABCDEFGHJKLMNPQRSTUVWXYZ')
        self.fecha_generacion_codigo = timezone.now()
        self.codigo_usado = False
        self.codigo_verificado = False
        self.fecha_validacion_codigo = None

    def generar_mensaje(self, portal_url=''):
        if self.programacion_huamantla_id:
            programacion = self.programacion_huamantla
            lineas = [
                f'Hola {self.operador}, tienes una programacion Huamantla.',
                '',
                f'Fecha: {programacion.fecha_programacion:%Y-%m-%d %H:%M}',
                f'Operacion: {programacion.tipo_operacion}',
                f'Tipo viaje: {programacion.tipo_viaje}',
                f'Destino: {programacion.destino or "Huamantla"}',
                f'Unidad: {programacion.unidad}',
                f'Remolque/Tolva 1: {programacion.remolque_1}',
                f'Remolque/Tolva 2: {programacion.remolque_2 or ""}',
                f'Dolly: {programacion.dolly or ""}',
                f'Carga salida: {programacion.carga_salida or ""}',
                f'Carga retorno: {programacion.carga_retorno or ""}',
                '',
                f'Codigo de verificacion: {self.codigo_verificacion}',
                '',
                'Debes ingresar al Portal de Operadores para confirmar y hacer checklist.',
                '',
                'Portal:',
            ]
            if portal_url:
                lineas.append(portal_url)
            return '\n'.join(lineas)

        if self.programacion_recolecta_id:
            programacion = self.programacion_recolecta
            lineas = [
                f'Hola {self.operador}, tienes una recolecta programada.',
                '',
                f'Fecha: {programacion.fecha_programacion:%Y-%m-%d %H:%M}',
                f'Seccion: {programacion.seccion}',
                f'Unidad: {programacion.unidad}',
                f'Remolque: {programacion.remolque}',
                f'Que lleva para la granja: {programacion.carga_para_granja}',
                f'Descripcion: {programacion.descripcion_carga_granja or ""}',
                '',
                f'Codigo de verificacion: {self.codigo_verificacion}',
                '',
                'Debes ingresar al Portal de Operadores para confirmar la recolecta y hacer checklist.',
                '',
                'Portal:',
            ]
            if portal_url:
                lineas.append(portal_url)
            return '\n'.join(lineas)

        programacion = self.programacion_unidad
        programacion_remolque = programacion.programacion_remolque or programacion.programacion_remolque_1
        venta = programacion_remolque.venta if programacion_remolque else None
        destino = venta.destino if venta else None
        lineas = [
            f'Hola {self.operador}, tienes un viaje programado.',
            '',
            f'Fecha: {programacion.fecha_programacion:%Y-%m-%d %H:%M}',
            f'Cliente: {venta.cliente if venta else ""}',
            f'Destino: {destino if destino else ""}',
            f'Unidad: {programacion.unidad}',
            f'Remolque 1: {programacion_remolque.remolque_1 or programacion_remolque.remolque if programacion_remolque else ""}',
            f'Remolque 2: {programacion_remolque.remolque_2 if programacion_remolque and programacion_remolque.remolque_2 else ""}',
            f'Dolly: {programacion.dolly if programacion.dolly else ""}',
            f'Tipo de viaje: {programacion.tipo_viaje}',
            f'Producto: {venta.tipo_producto if venta else ""}',
            f'Cajas: {venta.numero_cajas if venta else ""}',
            f'Piezas: {venta.piezas if venta else ""}',
            f'Peso: {venta.peso if venta else ""}',
            '',
            f'Código de verificación: {self.codigo_verificacion}',
            '',
            'Debes ingresar al Portal de Operadores para confirmar tu viaje.',
            'Si no confirmas con el código, no podrás realizar el viaje.',
            '',
            'Portal:',
        ]
        if portal_url:
            lineas.append(portal_url)
        return '\n'.join(lineas)

    def generar_mensaje_sms(self, portal_url=''):
        if self.programacion_huamantla_id:
            programacion = self.programacion_huamantla
            lineas = [
                f'Hola {self.operador}. Tienes Huamantla programado.',
                f'Fecha: {programacion.fecha_programacion:%Y-%m-%d %H:%M}',
                f'Tipo: {programacion.tipo_viaje}',
                f'Unidad: {programacion.unidad}',
                f'Codigo: {self.codigo_verificacion}',
            ]
            if portal_url:
                lineas.append(f'Confirma en el portal: {portal_url}')
            return '\n'.join(lineas)

        if self.programacion_recolecta_id:
            programacion = self.programacion_recolecta
            lineas = [
                f'Hola {self.operador}. Tienes recolecta programada.',
                f'Fecha: {programacion.fecha_programacion:%Y-%m-%d %H:%M}',
                f'Seccion: {programacion.seccion}',
                f'Unidad: {programacion.unidad}',
                f'Remolque: {programacion.remolque}',
                f'Codigo: {self.codigo_verificacion}',
            ]
            if portal_url:
                lineas.append(f'Confirma en el portal: {portal_url}')
            return '\n'.join(lineas)

        programacion = self.programacion_unidad
        programacion_remolque = programacion.programacion_remolque or programacion.programacion_remolque_1
        venta = programacion_remolque.venta if programacion_remolque else None
        destino = venta.destino if venta else ''
        lineas = [
            f'Hola {self.operador}. Tienes viaje programado.',
            f'Fecha: {programacion.fecha_programacion:%Y-%m-%d %H:%M}',
            f'Destino: {destino}',
            f'Unidad: {programacion.unidad}',
            f'Tipo: {programacion.tipo_viaje}',
            f'Código: {self.codigo_verificacion}',
        ]
        if portal_url:
            lineas.append(f'Confirma en el portal: {portal_url}')
        return '\n'.join(lineas)

    def autorizado_para_salida(self):
        return (
            self.autorizado_excepcion
            or (
                self.codigo_verificado
                and self.respuesta_operador == self.RespuestaOperador.ACEPTADO
                and self.estado_aviso == self.EstadoAviso.ACEPTADO
            )
        )

    def save(self, *args, **kwargs):
        if not self.operador_id and self.programacion_unidad_id:
            self.operador = self.programacion_unidad.operador
        if not self.operador_id and self.programacion_recolecta_id:
            self.operador = self.programacion_recolecta.operador
        if not self.operador_id and self.programacion_huamantla_id:
            self.operador = self.programacion_huamantla.operador
        if not self.codigo_verificacion:
            self.generar_codigo()
        if not self.mensaje_generado:
            self.mensaje_generado = self.generar_mensaje()
        if not self.mensaje_sms:
            self.mensaje_sms = self.generar_mensaje_sms()
        super().save(*args, **kwargs)

    def __str__(self):
        programacion = self.programacion_unidad or self.programacion_recolecta or self.programacion_huamantla
        return f'{programacion} - {self.operador} - {self.estado_aviso}'


class ChecklistPreoperativo(models.Model):
    class EstadoChecklist(models.TextChoices):
        PENDIENTE = 'Pendiente', 'Pendiente'
        APROBADO = 'Aprobado', 'Aprobado'
        OBSERVACIONES = 'Con observaciones', 'Con observaciones'
        RECHAZADO = 'Rechazado', 'Rechazado / requiere autorización'

    programacion_unidad = models.OneToOneField(
        ProgramacionUnidad,
        on_delete=models.PROTECT,
        related_name='checklist_preoperativo',
        null=True,
        blank=True,
    )
    programacion_recolecta = models.OneToOneField(
        'ProgramacionRecolecta',
        on_delete=models.PROTECT,
        related_name='checklist_preoperativo',
        null=True,
        blank=True,
    )
    programacion_huamantla = models.OneToOneField(
        'ProgramacionHuamantla',
        on_delete=models.PROTECT,
        related_name='checklist_preoperativo',
        null=True,
        blank=True,
    )
    operador = models.ForeignKey(Operador, on_delete=models.PROTECT, related_name='checklists_preoperativos')
    estado_checklist = models.CharField(
        max_length=30,
        choices=EstadoChecklist.choices,
        default=EstadoChecklist.PENDIENTE,
    )
    fecha_inicio = models.DateTimeField(default=timezone.now)
    fecha_fin = models.DateTimeField(null=True, blank=True)
    latitud = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitud = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    kilometraje_unidad = models.PositiveIntegerField('Kilometraje de la unidad', null=True, blank=True)
    observaciones_generales = models.TextField(blank=True)
    autorizado_excepcion = models.BooleanField(default=False)
    autorizado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='checklists_operador_autorizados',
    )
    motivo_autorizacion = models.TextField(blank=True)

    class Meta:
        ordering = ['-fecha_inicio']
        verbose_name = 'Checklist preoperativo'
        verbose_name_plural = 'Checklists preoperativos'

    def recalcular_estado(self):
        detalles = list(self.detalles.all())
        if not detalles:
            self.estado_checklist = self.EstadoChecklist.PENDIENTE
            return
        if any(detalle.ok is False and detalle.es_critico for detalle in detalles):
            self.estado_checklist = self.EstadoChecklist.RECHAZADO
        elif any(detalle.ok is False or detalle.ok is None or detalle.observaciones.strip() for detalle in detalles):
            self.estado_checklist = self.EstadoChecklist.OBSERVACIONES
        else:
            self.estado_checklist = self.EstadoChecklist.APROBADO

    def __str__(self):
        programacion = self.programacion_unidad or self.programacion_recolecta
        return f'Checklist - {programacion} - {self.estado_checklist}'


class ChecklistPreoperativoDetalle(models.Model):
    checklist = models.ForeignKey(ChecklistPreoperativo, on_delete=models.CASCADE, related_name='detalles')
    categoria = models.CharField(max_length=80)
    concepto = models.CharField(max_length=160)
    ok = models.BooleanField(null=True, blank=True)
    observaciones = models.TextField(blank=True)
    foto = models.ImageField(
        upload_to='portal_operadores/checklist/',
        null=True,
        blank=True,
        validators=[FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png'])],
    )
    es_critico = models.BooleanField(default=False)
    fecha_hora = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['categoria', 'id']
        verbose_name = 'Detalle checklist preoperativo'
        verbose_name_plural = 'Detalles checklist preoperativo'

    def __str__(self):
        estado = 'OK' if self.ok is True else 'NO OK' if self.ok is False else 'Pendiente'
        return f'{self.categoria} - {self.concepto} - {estado}'


class BitacoraViajeOperador(models.Model):
    class TipoEvento(models.TextChoices):
        CHECKLIST_TERMINADO = 'Checklist terminado', 'Checklist terminado'
        SALIDA_CENTRAL = 'Salida de central', 'Salida de central'
        PARADA = 'Parada', 'Parada'
        REANUDACION = 'Reanudación', 'Reanudación'
        LLEGADA_CLIENTE = 'Llegada a cliente', 'Llegada a cliente'
        RETORNO = 'Retorno', 'Retorno'
        LLEGADA_CENTRAL = 'Llegada a central', 'Llegada a central'

    programacion_unidad = models.ForeignKey(ProgramacionUnidad, on_delete=models.PROTECT, related_name='bitacora_operador')
    operador = models.ForeignKey(Operador, on_delete=models.PROTECT, related_name='bitacoras_viaje')
    tipo_evento = models.CharField(max_length=40, choices=TipoEvento.choices)
    fecha_hora = models.DateTimeField(default=timezone.now)
    latitud = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitud = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    motivo = models.CharField(max_length=120, blank=True)
    observaciones = models.TextField(blank=True)
    foto = models.ImageField(
        upload_to='portal_operadores/bitacora/',
        null=True,
        blank=True,
        validators=[FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png'])],
    )

    class Meta:
        ordering = ['-fecha_hora']
        verbose_name = 'Bitácora de viaje operador'
        verbose_name_plural = 'Bitácora de viaje operadores'

    def __str__(self):
        return f'{self.tipo_evento} - {self.programacion_unidad}'


class UbicacionOperador(models.Model):
    operador = models.OneToOneField(Operador, on_delete=models.CASCADE, related_name='ubicacion_actual')
    programacion_unidad = models.ForeignKey(
        ProgramacionUnidad,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ubicaciones_operador',
    )
    latitud = models.DecimalField(max_digits=10, decimal_places=7)
    longitud = models.DecimalField(max_digits=10, decimal_places=7)
    precision_metros = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    fuente = models.CharField(max_length=80, default='Portal Operador')
    url_origen = models.CharField(max_length=220, blank=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-fecha_actualizacion']
        verbose_name = 'Ubicacion operador'
        verbose_name_plural = 'Ubicaciones operadores'

    def __str__(self):
        return f'{self.operador} - {self.fecha_actualizacion:%Y-%m-%d %H:%M}'


class RutaMonitoreo(models.Model):
    programacion_unidad = models.OneToOneField(
        ProgramacionUnidad,
        on_delete=models.CASCADE,
        related_name='ruta_monitoreo',
        null=True,
        blank=True,
    )
    programacion_recolecta = models.OneToOneField(
        'ProgramacionRecolecta',
        on_delete=models.CASCADE,
        related_name='ruta_monitoreo',
        null=True,
        blank=True,
    )
    programacion_huamantla = models.OneToOneField(
        'ProgramacionHuamantla',
        on_delete=models.CASCADE,
        related_name='ruta_monitoreo',
        null=True,
        blank=True,
    )
    nombre = models.CharField(max_length=160, blank=True)
    url_google_maps = models.URLField('Link Google Maps', max_length=600, blank=True)
    instrucciones = models.TextField(blank=True)
    max_detencion_no_autorizada_min = models.PositiveIntegerField('Minutos max. detenido sin autorizacion', default=15)
    mensaje_detencion_no_autorizada = models.TextField(
        default='No tienes autorizada esta detencion. Comunicate con Monitoreo y retoma la ruta si no hay emergencia.'
    )
    activa = models.BooleanField(default=True)
    permitir_avisos_ia = models.BooleanField('Permitir IA de avisos', default=False)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='rutas_monitoreo_creadas',
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-fecha_actualizacion']
        verbose_name = 'Ruta de monitoreo'
        verbose_name_plural = 'Rutas de monitoreo'

    def __str__(self):
        return self.nombre or f'Ruta {self.programacion_operativa}'

    @property
    def programacion_operativa(self):
        return self.programacion_unidad or self.programacion_recolecta or self.programacion_huamantla

    @property
    def operador(self):
        programacion = self.programacion_operativa
        return getattr(programacion, 'operador', None)

    @property
    def unidad(self):
        programacion = self.programacion_operativa
        return getattr(programacion, 'unidad', None)

    def clean(self):
        super().clean()
        asignadas = [
            self.programacion_unidad_id,
            self.programacion_recolecta_id,
            self.programacion_huamantla_id,
        ]
        if sum(1 for valor in asignadas if valor) != 1:
            raise ValidationError('Selecciona exactamente una programacion: reparto, recolecta o Huamantla.')


class ParadaAutorizada(models.Model):
    ruta = models.ForeignKey(RutaMonitoreo, on_delete=models.CASCADE, related_name='paradas')
    nombre = models.CharField(max_length=160)
    latitud = models.DecimalField(max_digits=10, decimal_places=7)
    longitud = models.DecimalField(max_digits=10, decimal_places=7)
    radio_metros = models.PositiveIntegerField(default=300)
    tiempo_autorizado_min = models.PositiveIntegerField(default=30)
    orden = models.PositiveIntegerField(default=1)
    observaciones = models.TextField(blank=True)

    class Meta:
        ordering = ['ruta', 'orden', 'nombre']
        verbose_name = 'Parada autorizada'
        verbose_name_plural = 'Paradas autorizadas'

    def __str__(self):
        return f'{self.ruta} - {self.nombre}'


class EventoMonitoreo(models.Model):
    class TipoEvento(models.TextChoices):
        UBICACION = 'Ubicacion', 'Ubicacion'
        INICIO_VIAJE = 'Inicio de viaje', 'Inicio de viaje'
        PARADA_AUTORIZADA = 'Parada autorizada', 'Parada autorizada'
        DETENCION_NO_AUTORIZADA = 'Detencion no autorizada', 'Detencion no autorizada'
        DETENCION_OPERADOR = 'Detencion operador', 'Detencion operador'
        LLEGADA_CLIENTE = 'Llegada a cliente', 'Llegada a cliente'
        SALIDA_CLIENTE = 'Salida de cliente', 'Salida de cliente'
        MENSAJE_OPERADOR = 'Mensaje operador', 'Mensaje operador'

    ruta = models.ForeignKey(RutaMonitoreo, on_delete=models.SET_NULL, null=True, blank=True, related_name='eventos')
    programacion_unidad = models.ForeignKey(ProgramacionUnidad, on_delete=models.SET_NULL, null=True, blank=True, related_name='eventos_monitoreo')
    operador = models.ForeignKey(Operador, on_delete=models.SET_NULL, null=True, blank=True, related_name='eventos_monitoreo')
    tipo_evento = models.CharField(max_length=40, choices=TipoEvento.choices, default=TipoEvento.UBICACION)
    latitud = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitud = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    mensaje = models.TextField(blank=True)
    atendido = models.BooleanField(default=False)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Evento monitoreo'
        verbose_name_plural = 'Eventos monitoreo'

    def __str__(self):
        return f'{self.tipo_evento} - {self.operador or "Sin operador"}'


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


class HistoricoViaje(ProgramacionUnidad):
    class Meta:
        proxy = True
        verbose_name = 'Histórico de Viaje'
        verbose_name_plural = 'Histórico de Viajes'


class LiquidacionOperador(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = 'Pendiente', 'Pendiente'
        EN_REVISION = 'En revisión', 'En revisión'
        PENDIENTE_ADEUDO = 'Pendiente con adeudo', 'Pendiente con adeudo'
        REABIERTO = 'Reabierto', 'Reabierto'
        RECHAZADO = 'Rechazado', 'Rechazado'
        LIQUIDADO = 'Liquidado', 'Liquidado'
        CERRADO_SIN_ADEUDO = 'Cerrado sin adeudo', 'Cerrado sin adeudo'

    operador = models.ForeignKey(Operador, on_delete=models.PROTECT, related_name='liquidaciones')
    programacion_unidad = models.ForeignKey(
        ProgramacionUnidad,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='liquidaciones_operador',
    )
    estado = models.CharField(max_length=30, choices=Estado.choices, default=Estado.PENDIENTE)
    saldo_pendiente = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    observaciones = models.TextField(blank=True)
    autorizado_excepcion = models.BooleanField(default=False)
    usuario_autorizo = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='liquidaciones_autorizadas',
    )
    fecha_autorizacion = models.DateTimeField(null=True, blank=True)
    motivo_autorizacion = models.TextField(blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Liquidación de operador'
        verbose_name_plural = 'Liquidaciones de operadores'

    @classmethod
    def estados_pendientes(cls):
        return [
            cls.Estado.PENDIENTE,
            cls.Estado.EN_REVISION,
            cls.Estado.PENDIENTE_ADEUDO,
            cls.Estado.REABIERTO,
            cls.Estado.RECHAZADO,
        ]

    def es_pendiente(self):
        return self.estado in self.estados_pendientes()

    def __str__(self):
        return f'{self.operador} - {self.estado}'


class LiquidacionViaje(models.Model):
    class EstadoLiquidacion(models.TextChoices):
        PENDIENTE = 'Pendiente', 'Pendiente'
        EN_REVISION = 'En revisión', 'En revisión'
        PENDIENTE_SALDO = 'Pendiente con saldo', 'Pendiente con saldo'
        SALDO_FAVOR = 'Saldo a favor del operador', 'Saldo a favor del operador'
        LIQUIDADO = 'Liquidado', 'Liquidado'
        REABIERTO = 'Reabierto', 'Reabierto'
        RECHAZADO = 'Rechazado', 'Rechazado'

    class ColorEstado(models.TextChoices):
        VERDE = 'success', 'Verde'
        AMARILLO = 'warning', 'Amarillo'
        ROJO = 'danger', 'Rojo'

    programacion_unidad = models.OneToOneField(
        ProgramacionUnidad,
        on_delete=models.PROTECT,
        related_name='liquidacion_viaje',
    )
    operador = models.ForeignKey(
        Operador,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='liquidaciones_viaje',
    )
    anticipo_entregado = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_gastos = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_descuentos = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_bonos = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_comprobado = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    saldo_pendiente = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    estado_liquidacion = models.CharField(
        max_length=40,
        choices=EstadoLiquidacion.choices,
        default=EstadoLiquidacion.PENDIENTE,
    )
    color_estado = models.CharField(
        max_length=20,
        choices=ColorEstado.choices,
        default=ColorEstado.ROJO,
    )
    cerrado_economico = models.BooleanField(default=False)
    usuario_creo = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='liquidaciones_viaje_creadas',
    )
    usuario_saldo = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='liquidaciones_viaje_saldadas',
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_saldado = models.DateTimeField(null=True, blank=True)
    observaciones = models.TextField(blank=True)

    class Meta:
        ordering = ['-programacion_unidad__fecha_programacion']
        verbose_name = 'Liquidación de viaje'
        verbose_name_plural = 'Liquidaciones de viajes'
        permissions = [
            ('can_saldar_liquidacionviaje', 'Puede saldar liquidación de viaje'),
            ('can_reabrir_liquidacionviaje', 'Puede reabrir liquidación de viaje'),
            ('can_aprobar_gastoviaje', 'Puede aprobar gasto de viaje'),
        ]

    @classmethod
    def estados_pendientes_operador(cls):
        return [
            cls.EstadoLiquidacion.PENDIENTE,
            cls.EstadoLiquidacion.EN_REVISION,
            cls.EstadoLiquidacion.PENDIENTE_SALDO,
            cls.EstadoLiquidacion.SALDO_FAVOR,
            cls.EstadoLiquidacion.REABIERTO,
            cls.EstadoLiquidacion.RECHAZADO,
        ]

    def recalcular(self, usuario=None):
        gastos = list(self.gastos.all())
        descuentos = list(self.descuentos.all())
        bonos = list(self.bonos.all())
        self.total_gastos = sum(
            (gasto.monto for gasto in gastos if gasto.estatus_gasto == GastoViaje.EstatusGasto.APROBADO),
            Decimal('0'),
        )
        self.total_descuentos = sum((descuento.monto for descuento in descuentos), Decimal('0'))
        self.total_bonos = sum((bono.monto for bono in bonos), Decimal('0'))
        self.saldo_pendiente = (
            self.anticipo_entregado
            - self.total_gastos
            - self.total_comprobado
            + self.total_descuentos
            - self.total_bonos
        )

        hay_pendientes = any(gasto.estatus_gasto in [GastoViaje.EstatusGasto.PENDIENTE, GastoViaje.EstatusGasto.REVISADO] for gasto in gastos)
        hay_rechazados = any(gasto.estatus_gasto == GastoViaje.EstatusGasto.RECHAZADO for gasto in gastos)
        faltan_comprobantes = any(gasto.requiere_comprobante and not gasto.comprobante for gasto in gastos)

        self.cerrado_economico = False
        if hay_rechazados:
            self.estado_liquidacion = self.EstadoLiquidacion.RECHAZADO
            self.color_estado = self.ColorEstado.ROJO
        elif hay_pendientes or faltan_comprobantes:
            self.estado_liquidacion = self.EstadoLiquidacion.EN_REVISION
            self.color_estado = self.ColorEstado.AMARILLO
        elif self.saldo_pendiente > 0:
            self.estado_liquidacion = self.EstadoLiquidacion.PENDIENTE_SALDO
            self.color_estado = self.ColorEstado.ROJO
        elif self.saldo_pendiente < 0:
            self.estado_liquidacion = self.EstadoLiquidacion.SALDO_FAVOR
            self.color_estado = self.ColorEstado.AMARILLO
        else:
            self.estado_liquidacion = self.EstadoLiquidacion.LIQUIDADO
            self.color_estado = self.ColorEstado.VERDE
            self.cerrado_economico = True
            if not self.fecha_saldado:
                self.fecha_saldado = timezone.now()
            if usuario and not self.usuario_saldo_id:
                self.usuario_saldo = usuario

    def recalcular_y_guardar(self, usuario=None):
        self.recalcular(usuario=usuario)
        self.save(update_fields=[
            'total_gastos',
            'total_descuentos',
            'total_bonos',
            'total_comprobado',
            'saldo_pendiente',
            'estado_liquidacion',
            'color_estado',
            'cerrado_economico',
            'usuario_saldo',
            'fecha_saldado',
        ])

    def save(self, *args, **kwargs):
        if self.programacion_unidad_id and not self.operador_id:
            self.operador = self.programacion_unidad.operador
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.programacion_unidad} - {self.estado_liquidacion}'


class GastoViaje(models.Model):
    class Concepto(models.TextChoices):
        CASETAS = 'Casetas', 'Casetas'
        TALACHAS = 'Talachas', 'Talachas'
        BLOQUEOS = 'Bloqueos', 'Bloqueos'
        FITOSANITARIAS = 'Fitosanitarias', 'Fitosanitarias'
        SANITARIAS = 'Sanitarias', 'Sanitarias'
        ESTANCIAS = 'Estancias', 'Estancias'
        GUARDIA_NACIONAL = 'Gasto extra para Guardia Nacional', 'Gasto extra para Guardia Nacional'
        VIALIDAD = 'Gasto extra para Vialidad', 'Gasto extra para Vialidad'
        ENTRADAS = 'Gasto extra para pago de entradas', 'Gasto extra para pago de entradas'
        GASTOS = 'Gastos', 'Gastos'
        REPARACIONES = 'Reparaciones en carretera', 'Reparaciones en carretera'
        DIESEL_EXTERNO = 'Diésel de carga externa', 'Diésel de carga externa'
        DESCARGA = 'Gastos de descarga', 'Gastos de descarga'
        HOTEL = 'Pago de hotel', 'Pago de hotel'
        COMIDA = 'Pago de comida', 'Pago de comida'
        DESAYUNO = 'Pago de desayuno', 'Pago de desayuno'
        CENA = 'Pago de cena', 'Pago de cena'
        OTROS = 'Otros gastos', 'Otros gastos'

    class EstatusGasto(models.TextChoices):
        PENDIENTE = 'Pendiente', 'Pendiente'
        REVISADO = 'Revisado', 'Revisado'
        APROBADO = 'Aprobado', 'Aprobado'
        RECHAZADO = 'Rechazado', 'Rechazado'

    liquidacion = models.ForeignKey(LiquidacionViaje, on_delete=models.PROTECT, related_name='gastos')
    concepto = models.CharField(max_length=80, choices=Concepto.choices)
    concepto_otro = models.CharField(max_length=120, blank=True)
    monto = models.DecimalField(max_digits=10, decimal_places=2)
    requiere_comprobante = models.BooleanField(default=False)
    comprobante = models.FileField(upload_to='comprobantes_gastos/', null=True, blank=True)
    estatus_gasto = models.CharField(max_length=20, choices=EstatusGasto.choices, default=EstatusGasto.PENDIENTE)
    observaciones = models.TextField(blank=True)
    usuario_creo = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Gasto de viaje'
        verbose_name_plural = 'Gastos de viaje'

    def clean(self):
        if self.concepto == self.Concepto.OTROS and not self.concepto_otro.strip():
            raise ValidationError('Debes especificar el tipo de gasto cuando el concepto es Otros gastos.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
        self.liquidacion.recalcular_y_guardar(usuario=self.usuario_creo)

    def __str__(self):
        return f'{self.concepto} - {self.monto}'


class DescuentoLiquidacion(models.Model):
    class Concepto(models.TextChoices):
        FALTANTE_EFECTIVO = 'Faltante de efectivo', 'Faltante de efectivo'
        DANO = 'Daño', 'Daño'
        COMPROBANTE_FALTANTE = 'Comprobante faltante', 'Comprobante faltante'
        ANTICIPO_NO_COMPROBADO = 'Anticipo no comprobado', 'Anticipo no comprobado'
        DIFERENCIA_NO_COMPROBADA = 'Diferencia no comprobada', 'Diferencia no comprobada'
        OTRO = 'Otro descuento', 'Otro descuento'

    liquidacion = models.ForeignKey(LiquidacionViaje, on_delete=models.PROTECT, related_name='descuentos')
    concepto = models.CharField(max_length=80, choices=Concepto.choices)
    monto = models.DecimalField(max_digits=10, decimal_places=2)
    observaciones = models.TextField(blank=True)
    usuario_creo = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Descuento de liquidación'
        verbose_name_plural = 'Descuentos de liquidación'

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.liquidacion.recalcular_y_guardar(usuario=self.usuario_creo)

    def __str__(self):
        return f'{self.concepto} - {self.monto}'


class BonoLiquidacion(models.Model):
    class Concepto(models.TextChoices):
        BONO_VIAJE = 'Bono por viaje', 'Bono por viaje'
        BONO_ESPERA = 'Bono por espera', 'Bono por espera'
        BONO_AUTORIZADO = 'Bono autorizado', 'Bono autorizado'
        BONO_ESPECIAL = 'Bono especial', 'Bono especial'
        OTRO = 'Otro bono', 'Otro bono'

    liquidacion = models.ForeignKey(LiquidacionViaje, on_delete=models.PROTECT, related_name='bonos')
    concepto = models.CharField(max_length=80, choices=Concepto.choices)
    monto = models.DecimalField(max_digits=10, decimal_places=2)
    observaciones = models.TextField(blank=True)
    usuario_creo = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Bono de liquidación'
        verbose_name_plural = 'Bonos de liquidación'

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.liquidacion.recalcular_y_guardar(usuario=self.usuario_creo)

    def __str__(self):
        return f'{self.concepto} - {self.monto}'


class RegistroVigilancia(models.Model):
    programacion_unidad = models.OneToOneField(
        ProgramacionUnidad,
        on_delete=models.PROTECT,
        related_name='registro_vigilancia',
        null=True,
        blank=True,
    )
    programacion_recolecta = models.OneToOneField(
        'ProgramacionRecolecta',
        on_delete=models.PROTECT,
        related_name='registro_vigilancia',
        null=True,
        blank=True,
    )
    programacion_huamantla = models.OneToOneField(
        'ProgramacionHuamantla',
        on_delete=models.PROTECT,
        related_name='registro_vigilancia',
        null=True,
        blank=True,
    )
    salida_confirmada = models.BooleanField(default=False)
    fecha_salida = models.DateTimeField(null=True, blank=True)
    confirma_unidad = models.BooleanField(default=False)
    confirma_remolque_1 = models.BooleanField(default=False)
    confirma_remolque_2 = models.BooleanField(default=False)
    confirma_dolly = models.BooleanField(default=False)
    confirma_operador = models.BooleanField(default=False)
    confirma_destino = models.BooleanField(default=False)
    llanta_auxiliar_salida = models.BooleanField(default=False)
    checklist_mecanico = models.BooleanField(default=False)
    observaciones_salida = models.TextField(blank=True)
    regreso_confirmado = models.BooleanField(default=False)
    fecha_regreso = models.DateTimeField(null=True, blank=True)
    regreso_unidad = models.BooleanField(default=False)
    regreso_remolque_1 = models.BooleanField(default=False)
    regreso_remolque_2 = models.BooleanField(default=False)
    regreso_dolly = models.BooleanField(default=False)
    regreso_operador = models.BooleanField(default=False)
    llanta_auxiliar_regreso = models.BooleanField(default=False)
    trae_devolucion = models.BooleanField(default=False)
    descripcion_devolucion = models.TextField(blank=True)
    trae_producto_regreso = models.BooleanField(default=False)
    descripcion_producto_regreso = models.TextField(blank=True)
    observaciones_regreso = models.TextField(blank=True)

    class Meta:
        ordering = ['-programacion_unidad__fecha_programacion']
        verbose_name = 'Registro de Vigilancia'
        verbose_name_plural = 'Registros de Vigilancia'

    def __str__(self):
        programacion = self.programacion_unidad or self.programacion_recolecta or self.programacion_huamantla
        return f'Vigilancia - {programacion}'


class ClienteFiscal(models.Model):
    class TipoCliente(models.TextChoices):
        NACIONAL = 'NACIONAL', 'Nacional'
        EXTRANJERO = 'EXTRANJERO', 'Extranjero'

    class Moneda(models.TextChoices):
        PESOS = 'PESOS', 'Pesos'
        DOLARES = 'DOLARES', 'Dolares'

    class IVA(models.TextChoices):
        IVA_0 = 'IVA 0%', 'IVA 0%'
        IVA_16 = 'IVA 16%', 'IVA 16%'
        EXENTO = 'EXENTO', 'Exento'

    numero_cliente = models.CharField(max_length=20, blank=True)
    razon_social = models.CharField(max_length=180)
    nombre_comercial = models.CharField(max_length=180, blank=True)
    rfc = models.CharField(max_length=13, blank=True)
    curp = models.CharField(max_length=18, blank=True)
    fecha_alta = models.DateField(null=True, blank=True)
    tipo_cliente = models.CharField(max_length=20, choices=TipoCliente.choices, default=TipoCliente.NACIONAL)
    moneda = models.CharField(max_length=20, choices=Moneda.choices, default=Moneda.PESOS)
    iva_cliente = models.CharField(max_length=20, choices=IVA.choices, default=IVA.IVA_0)
    grupo = models.CharField(max_length=120, blank=True)
    sucursal = models.CharField(max_length=80, default='MATRIZ', blank=True)
    operador_logistico = models.BooleanField(default=False)
    aplicar_detalle_viaje_xml = models.BooleanField(default=False)
    regimen_fiscal = models.CharField(max_length=120, blank=True)
    uso_cfdi = models.CharField(max_length=40, blank=True)
    correo_facturacion = models.EmailField(blank=True)
    telefono = models.CharField(max_length=30, blank=True)
    celular = models.CharField(max_length=30, blank=True)
    domicilio_fiscal = models.TextField(blank=True)
    codigo_postal = models.CharField(max_length=10, blank=True)
    municipio = models.CharField(max_length=120, blank=True)
    estado = models.CharField(max_length=120, blank=True)
    pais = models.CharField(max_length=80, default='Mexico', blank=True)
    localidad = models.CharField(max_length=120, blank=True)
    colonia = models.CharField(max_length=120, blank=True)
    calle = models.CharField(max_length=180, blank=True)
    numero_exterior = models.CharField(max_length=40, blank=True)
    numero_interior = models.CharField(max_length=40, blank=True)
    contacto = models.CharField(max_length=160, blank=True)
    forma_pago = models.CharField(max_length=80, blank=True)
    dias_credito = models.PositiveIntegerField(null=True, blank=True)
    limite_credito_pesos = models.DecimalField(max_digits=14, decimal_places=2, default=0, blank=True)
    limite_credito_dolares = models.DecimalField(max_digits=14, decimal_places=2, default=0, blank=True)
    saldo_facturado_pesos = models.DecimalField(max_digits=14, decimal_places=2, default=0, blank=True)
    saldo_facturado_dolares = models.DecimalField(max_digits=14, decimal_places=2, default=0, blank=True)
    viajes_pendientes_facturar_pesos = models.DecimalField(max_digits=14, decimal_places=2, default=0, blank=True)
    viajes_pendientes_facturar_dolares = models.DecimalField(max_digits=14, decimal_places=2, default=0, blank=True)
    limitar_viajes = models.BooleanField(default=False)
    limite_facturas_vencidas = models.PositiveIntegerField(null=True, blank=True)
    banco_ordenante = models.CharField(max_length=180, blank=True)
    banco_ordenante_extranjero = models.BooleanField(default=False)
    banco_rfc = models.CharField(max_length=13, blank=True)
    banco_no_cuenta = models.CharField(max_length=60, blank=True)
    frecuencia_estado_cuenta_dias = models.PositiveIntegerField(null=True, blank=True)
    enviar_estado_cuenta_cada = models.CharField(max_length=40, blank=True)
    enviar_estado_cuenta_a_partir_de = models.DateField(null=True, blank=True)
    activar_envio_seguimiento_viajes = models.BooleanField(default=False)
    importar_ubicaciones = models.BooleanField(default=False)
    importar_folio_manhattan = models.BooleanField(default=False)
    mostrar_solo_id_origen = models.BooleanField(default=False)
    valor_mercancia_moneda_xml = models.BooleanField(default=False)
    no_equivalencia_idubicacion = models.CharField(max_length=80, blank=True)
    calculo_amortizacion = models.BooleanField(default=False)
    excluir_condiciones_pago_xml = models.BooleanField(default=False)
    short_name_sap = models.CharField(max_length=80, blank=True)
    integracion_icl_mazda = models.BooleanField(default=False)
    correo_procesos = models.EmailField(blank=True)
    edi_ups = models.BooleanField(default=False)
    scac = models.CharField(max_length=40, blank=True)
    permitir_agrupar_conceptos_facturar = models.BooleanField(default=False)
    ajustar_decimales_conceptos = models.BooleanField(default=False)
    aplicar_detalle_concepto_xml = models.BooleanField(default=False)
    desglosar_detalle_concepto_xml = models.BooleanField(default=False)
    no_registro_identidad_fiscal = models.CharField(max_length=80, blank=True)
    desglosar_info_viaje_xml = models.BooleanField(default=False)
    desglose_nombre_concepto = models.BooleanField(default=False)
    desglose_descripcion_ruta = models.BooleanField(default=False)
    desglose_fecha_viaje = models.BooleanField(default=False)
    desglose_no_viaje_cliente = models.BooleanField(default=False)
    desglose_observaciones_factura = models.BooleanField(default=False)
    clave_tar = models.CharField(max_length=80, blank=True)
    distancia_distribuidora_cliente = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    no_proveedor = models.CharField(max_length=80, blank=True)
    longitud = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    latitud = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    complemento = models.CharField(max_length=120, blank=True)
    clave_ifs = models.CharField(max_length=80, blank=True)
    descripcion_observacion = models.CharField(max_length=180, blank=True)
    archivo_observacion = models.FileField(upload_to='fiscal/clientes/observaciones/', null=True, blank=True)
    observaciones_cliente = models.TextField(blank=True)
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['razon_social']
        verbose_name = 'Cliente fiscal'
        verbose_name_plural = 'Clientes fiscales'

    def __str__(self):
        return self.razon_social


class CertificadoSelloDigital(models.Model):
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='certificados_sello')
    certificado = models.FileField(upload_to='fiscal/certificados/', null=True, blank=True)
    llave_privada = models.FileField(upload_to='fiscal/llaves/', null=True, blank=True)
    no_serie = models.CharField(max_length=80, blank=True)
    vigente_desde = models.DateField(null=True, blank=True)
    vigente_hasta = models.DateField(null=True, blank=True)
    password_llave = models.CharField(max_length=160, blank=True)
    activo = models.BooleanField(default=True)
    observaciones = models.TextField(blank=True)
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-activo', '-vigente_hasta', 'no_serie']
        verbose_name = 'Certificado de sello digital'
        verbose_name_plural = 'Certificados de sello digital'

    def __str__(self):
        return self.no_serie or f'CSD {self.pk}'


class FolioFiscalERP(models.Model):
    class Documento(models.TextChoices):
        FACTURA_CFDI = 'FACTURA_CFDI', 'Factura CFDI'
        CARTA_PORTE_CFDI = 'CARTA_PORTE_CFDI', 'Carta Porte CFDI'
        COMPLEMENTO_PAGO = 'COMPLEMENTO_PAGO', 'Complemento de pago'
        NOTA_CREDITO = 'NOTA_CREDITO', 'Nota de credito'

    class Estatus(models.TextChoices):
        LIBRE = 'LIBRE', 'Libre'
        USADO = 'USADO', 'Usado'
        CANCELADO = 'CANCELADO', 'Cancelado'
        AGOTADO = 'AGOTADO', 'Agotado'

    class ComplementoTimbrado(models.TextChoices):
        TRASLADO = 'TRASLADO', 'Traslado'
        INGRESO = 'INGRESO', 'Ingreso'
        NINGUNO = 'NINGUNO', 'Ninguno'

    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='folios_fiscales')
    documento = models.CharField(max_length=40, choices=Documento.choices, default=Documento.FACTURA_CFDI)
    sucursal = models.CharField(max_length=80, default='MATRIZ', blank=True)
    serie = models.CharField(max_length=20, blank=True)
    folio_inicial = models.PositiveIntegerField(default=1)
    folio_actual = models.PositiveIntegerField(default=1)
    folio_final = models.PositiveIntegerField(null=True, blank=True)
    aprobacion = models.CharField(max_length=80, blank=True)
    anio_aprobacion = models.PositiveIntegerField(null=True, blank=True)
    fecha_aprobacion = models.DateField(null=True, blank=True)
    estatus = models.CharField(max_length=20, choices=Estatus.choices, default=Estatus.LIBRE)
    complemento_timbrado = models.CharField(max_length=20, choices=ComplementoTimbrado.choices, default=ComplementoTimbrado.NINGUNO)
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['documento', 'serie', 'folio_actual']
        verbose_name = 'Folio fiscal'
        verbose_name_plural = 'Folios fiscales'

    def __str__(self):
        return f'{self.get_documento_display()} {self.serie}{self.folio_actual}'


class ClienteFiscalFormato(models.Model):
    class TipoProceso(models.TextChoices):
        CARTAS_PORTE = 'Cartas porte', 'Cartas porte'
        FACTURA = 'Factura', 'Factura'
        LIQUIDACIONES = 'Liquidaciones', 'Liquidaciones'
        GASTOS_VIAJE = 'Gastos de viaje', 'Gastos de viaje'
        ORDEN_SERVICIO = 'Orden de servicio', 'Orden de servicio'
        COMPLEMENTOS = 'Complementos', 'Complementos'
        OTRO = 'Otro', 'Otro'

    cliente = models.ForeignKey(ClienteFiscal, on_delete=models.CASCADE, related_name='formatos')
    formato = models.CharField(max_length=160)
    tipo_proceso = models.CharField(max_length=80, choices=TipoProceso.choices, default=TipoProceso.FACTURA)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ['formato']
        verbose_name = 'Formato de cliente fiscal'
        verbose_name_plural = 'Formatos de cliente fiscal'

    def __str__(self):
        return f'{self.formato} - {self.cliente}'


class ClienteFiscalContacto(models.Model):
    cliente = models.ForeignKey(ClienteFiscal, on_delete=models.CASCADE, related_name='contactos')
    nombre = models.CharField(max_length=160)
    correo = models.EmailField(blank=True)
    telefonos = models.CharField(max_length=120, blank=True)
    parametros_configurados = models.TextField(blank=True)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ['nombre']
        verbose_name = 'Contacto de cliente fiscal'
        verbose_name_plural = 'Contactos de cliente fiscal'

    def __str__(self):
        return self.nombre


class ProductoMercancia(models.Model):
    nombre = models.CharField(max_length=160)
    descripcion = models.TextField(blank=True)
    clave_sat = models.CharField('Clave producto/servicio SAT', max_length=40, blank=True)
    unidad_sat = models.CharField('Clave unidad SAT', max_length=40, blank=True)
    peso_promedio = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    material_peligroso = models.BooleanField(default=False)
    embalaje = models.CharField(max_length=120, blank=True)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ['nombre']
        verbose_name = 'Producto / mercancia'
        verbose_name_plural = 'Productos / mercancias'

    def __str__(self):
        return self.nombre


class CartaPorte(models.Model):
    class TipoCFDI(models.TextChoices):
        INGRESO = 'Ingreso', 'Ingreso'
        TRASLADO = 'Traslado', 'Traslado'

    class Estado(models.TextChoices):
        BORRADOR = 'Borrador', 'Borrador'
        PENDIENTE_INFORMACION = 'Pendiente de informacion', 'Pendiente de informacion'
        LISTA_VALIDAR = 'Lista para validar', 'Lista para validar'
        VALIDADA = 'Validada internamente', 'Validada internamente'
        PENDIENTE_TIMBRADO = 'Pendiente de timbrado', 'Pendiente de timbrado'
        TIMBRADA = 'Timbrada', 'Timbrada'
        ERROR_TIMBRADO = 'Error de timbrado', 'Error de timbrado'
        CANCELADA = 'Cancelada', 'Cancelada'
        NO_REQUERIDA = 'No requerida', 'No requerida'

    programacion_unidad = models.OneToOneField(
        ProgramacionUnidad,
        on_delete=models.PROTECT,
        related_name='carta_porte',
    )
    cliente_fiscal = models.ForeignKey(ClienteFiscal, on_delete=models.SET_NULL, null=True, blank=True, related_name='cartas_porte')
    destino = models.ForeignKey(Destino, on_delete=models.SET_NULL, null=True, blank=True, related_name='cartas_porte')
    tipo_cfdi = models.CharField(max_length=20, choices=TipoCFDI.choices, default=TipoCFDI.INGRESO)
    tipo_traslado = models.CharField(max_length=80, blank=True)
    estado = models.CharField(max_length=40, choices=Estado.choices, default=Estado.BORRADOR)
    folio = models.CharField(max_length=80, blank=True)
    uuid = models.CharField(max_length=80, blank=True)
    xml = models.FileField(upload_to='fiscal/carta_porte/xml/', null=True, blank=True)
    pdf = models.FileField(upload_to='fiscal/carta_porte/pdf/', null=True, blank=True)
    estatus_sat = models.CharField(max_length=120, blank=True)
    error_timbrado = models.TextField(blank=True)
    fecha_timbrado = models.DateTimeField(null=True, blank=True)
    observaciones = models.TextField(blank=True)
    usuario_genero = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='cartas_porte_generadas')
    usuario_valido = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='cartas_porte_validadas')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Carta Porte'
        verbose_name_plural = 'Cartas Porte'
        permissions = [
            ('can_validar_cartaporte', 'Puede validar Carta Porte'),
            ('can_timbrar_cartaporte', 'Puede timbrar/generar Carta Porte'),
            ('can_cancelar_cartaporte', 'Puede cancelar Carta Porte'),
            ('can_exportar_cartaporte', 'Puede exportar Carta Porte'),
        ]

    def __str__(self):
        return f'Carta Porte {self.folio or self.pk or ""} - {self.programacion_unidad}'

    @property
    def venta(self):
        programacion_remolque = self.programacion_unidad.programacion_remolque or self.programacion_unidad.programacion_remolque_1
        return programacion_remolque.venta if programacion_remolque else None

    @property
    def semaforo(self):
        if self.estado in (self.Estado.TIMBRADA, self.Estado.VALIDADA, self.Estado.NO_REQUERIDA):
            return 'success'
        if self.estado in (self.Estado.CANCELADA, self.Estado.ERROR_TIMBRADO):
            return 'danger'
        faltantes = self.validar_datos_requeridos()
        return 'danger' if faltantes else 'warning'

    def validar_datos_requeridos(self):
        faltantes = []
        venta = self.venta
        programacion = self.programacion_unidad
        destino = self.destino or (venta.destino if venta else None)
        cliente = self.cliente_fiscal
        if not programacion:
            faltantes.append('Falta viaje relacionado')
        if not cliente:
            faltantes.append('Falta cliente fiscal')
        else:
            if not cliente.rfc:
                faltantes.append('Falta RFC del cliente')
            if not cliente.domicilio_fiscal:
                faltantes.append('Falta domicilio fiscal del cliente')
            if not cliente.regimen_fiscal:
                faltantes.append('Falta regimen fiscal del cliente')
        if not destino:
            faltantes.append('Falta destino')
        else:
            if not destino.domicilio:
                faltantes.append('Falta domicilio destino')
            if not destino.codigo_postal:
                faltantes.append('Falta codigo postal destino')
        if not venta:
            faltantes.append('Falta venta relacionada')
        else:
            if not venta.descripcion_producto:
                faltantes.append('Falta descripcion de producto')
            if not venta.peso:
                faltantes.append('Falta peso de mercancia')
        if not programacion.unidad_id:
            faltantes.append('Falta unidad asignada')
        elif not programacion.unidad.placa:
            faltantes.append('Falta placa de unidad')
        if not programacion.operador_id:
            faltantes.append('Falta operador asignado')
        else:
            if not (programacion.operador.numero_licencia or programacion.operador.licencia_federal):
                faltantes.append('Falta licencia del operador')
        if not programacion.tipo_viaje:
            faltantes.append('Falta tipo de viaje')
        remolques = programacion._remolques_asignados()
        if programacion.tipo_viaje == ProgramacionUnidad.TipoViaje.FULL and len(remolques) < 2:
            faltantes.append('Faltan remolques para viaje Full')
        return faltantes

    def marcar_validada(self, user=None):
        self.estado = self.Estado.VALIDADA
        if user and user.is_authenticated:
            self.usuario_valido = user
        self.save(update_fields=['estado', 'usuario_valido', 'fecha_actualizacion'])


class CartaPorteUbicacion(models.Model):
    class TipoUbicacion(models.TextChoices):
        ORIGEN = 'Origen', 'Origen'
        DESTINO = 'Destino', 'Destino'

    carta_porte = models.ForeignKey(CartaPorte, on_delete=models.CASCADE, related_name='ubicaciones')
    tipo = models.CharField(max_length=20, choices=TipoUbicacion.choices)
    nombre = models.CharField(max_length=180, blank=True)
    rfc = models.CharField(max_length=13, blank=True)
    domicilio = models.TextField(blank=True)
    municipio = models.CharField(max_length=120, blank=True)
    estado = models.CharField(max_length=120, blank=True)
    codigo_postal = models.CharField(max_length=10, blank=True)
    latitud = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitud = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    fecha_hora_programada = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['carta_porte', 'tipo']
        verbose_name = 'Ubicacion Carta Porte'
        verbose_name_plural = 'Ubicaciones Carta Porte'

    def __str__(self):
        return f'{self.tipo} - {self.nombre or self.carta_porte}'


class CartaPorteMercancia(models.Model):
    carta_porte = models.ForeignKey(CartaPorte, on_delete=models.CASCADE, related_name='mercancias')
    producto = models.ForeignKey(ProductoMercancia, on_delete=models.SET_NULL, null=True, blank=True, related_name='cartas_porte')
    producto_texto = models.CharField(max_length=160, blank=True)
    descripcion = models.TextField(blank=True)
    cantidad = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    unidad_medida = models.CharField(max_length=60, blank=True)
    peso = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    valor_mercancia = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    clave_producto_sat = models.CharField(max_length=40, blank=True)
    clave_unidad_sat = models.CharField(max_length=40, blank=True)
    material_peligroso = models.BooleanField(default=False)
    embalaje = models.CharField(max_length=120, blank=True)
    observaciones = models.TextField(blank=True)

    class Meta:
        ordering = ['carta_porte', 'id']
        verbose_name = 'Mercancia Carta Porte'
        verbose_name_plural = 'Mercancias Carta Porte'

    def __str__(self):
        return self.producto_texto or str(self.producto or self.carta_porte)


class Factura(models.Model):
    class Estado(models.TextChoices):
        BORRADOR = 'Borrador', 'Borrador'
        PENDIENTE_INFORMACION = 'Pendiente de informacion', 'Pendiente de informacion'
        LISTA_VALIDAR = 'Lista para validar', 'Lista para validar'
        VALIDADA = 'Validada internamente', 'Validada internamente'
        PENDIENTE_TIMBRADO = 'Pendiente de timbrado', 'Pendiente de timbrado'
        TIMBRADA = 'Timbrada', 'Timbrada'
        ERROR_TIMBRADO = 'Error de timbrado', 'Error de timbrado'
        CANCELADA = 'Cancelada', 'Cancelada'
        NO_REQUERIDA = 'No requerida', 'No requerida'

    class ConceptoBase(models.TextChoices):
        SERVICIO_TRANSPORTE = 'Servicio de transporte', 'Servicio de transporte'
        FLETE = 'Flete', 'Flete'
        MANIOBRA = 'Maniobra', 'Maniobra'
        ESTANCIA = 'Estancia', 'Estancia'
        RECOLECCION = 'Recoleccion', 'Recoleccion'
        REPARTO = 'Reparto', 'Reparto'
        OTRO = 'Otro', 'Otro'

    programacion_unidad = models.OneToOneField(ProgramacionUnidad, on_delete=models.PROTECT, related_name='factura')
    carta_porte = models.ForeignKey(CartaPorte, on_delete=models.SET_NULL, null=True, blank=True, related_name='facturas')
    cliente_fiscal = models.ForeignKey(ClienteFiscal, on_delete=models.SET_NULL, null=True, blank=True, related_name='facturas')
    rfc_cliente = models.CharField(max_length=13, blank=True)
    razon_social = models.CharField(max_length=180, blank=True)
    regimen_fiscal = models.CharField(max_length=120, blank=True)
    domicilio_fiscal = models.TextField(blank=True)
    uso_cfdi = models.CharField(max_length=40, blank=True)
    forma_pago = models.CharField(max_length=80, blank=True)
    metodo_pago = models.CharField(max_length=80, blank=True)
    moneda = models.CharField(max_length=10, default='MXN')
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    iva = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    retenciones = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    concepto = models.CharField(max_length=80, choices=ConceptoBase.choices, default=ConceptoBase.SERVICIO_TRANSPORTE)
    descripcion_servicio = models.TextField(blank=True)
    uuid = models.CharField(max_length=80, blank=True)
    folio_interno = models.CharField(max_length=80, blank=True)
    serie = models.CharField(max_length=20, blank=True)
    estado = models.CharField(max_length=40, choices=Estado.choices, default=Estado.BORRADOR)
    xml = models.FileField(upload_to='fiscal/facturas/xml/', null=True, blank=True)
    pdf = models.FileField(upload_to='fiscal/facturas/pdf/', null=True, blank=True)
    fecha_timbrado = models.DateTimeField(null=True, blank=True)
    error_timbrado = models.TextField(blank=True)
    observaciones = models.TextField(blank=True)
    usuario_genero = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='facturas_generadas')
    usuario_valido = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='facturas_validadas')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'Factura'
        verbose_name_plural = 'Facturas'
        permissions = [
            ('can_validar_factura', 'Puede validar factura'),
            ('can_timbrar_factura', 'Puede timbrar factura'),
            ('can_cancelar_factura', 'Puede cancelar factura'),
            ('can_exportar_factura', 'Puede exportar factura'),
        ]

    def __str__(self):
        return f'Factura {self.serie}{self.folio_interno or self.pk or ""} - {self.programacion_unidad}'

    @property
    def semaforo(self):
        if self.estado in (self.Estado.TIMBRADA, self.Estado.VALIDADA, self.Estado.NO_REQUERIDA):
            return 'success'
        if self.estado in (self.Estado.CANCELADA, self.Estado.ERROR_TIMBRADO):
            return 'danger'
        faltantes = self.validar_datos_requeridos()
        return 'danger' if faltantes else 'warning'

    def recalcular_totales(self):
        conceptos = list(self.conceptos.all())
        if conceptos:
            self.subtotal = sum((concepto.importe for concepto in conceptos), Decimal('0'))
        self.total = self.subtotal + self.iva - self.retenciones

    def validar_datos_requeridos(self):
        faltantes = []
        if not self.programacion_unidad_id:
            faltantes.append('Falta viaje relacionado')
        if not (self.cliente_fiscal_id or self.rfc_cliente or self.razon_social):
            faltantes.append('Falta cliente fiscal')
        if self.cliente_fiscal_id and not self.cliente_fiscal.rfc:
            faltantes.append('Falta RFC del cliente')
        if not self.rfc_cliente and not (self.cliente_fiscal and self.cliente_fiscal.rfc):
            faltantes.append('Falta RFC cliente en factura')
        if not self.uso_cfdi and not (self.cliente_fiscal and self.cliente_fiscal.uso_cfdi):
            faltantes.append('Falta uso CFDI')
        if self.subtotal <= 0 and not self.conceptos.exists():
            faltantes.append('Falta importe o conceptos de factura')
        if self.carta_porte_id and self.carta_porte.estado not in (CartaPorte.Estado.VALIDADA, CartaPorte.Estado.TIMBRADA, CartaPorte.Estado.NO_REQUERIDA):
            faltantes.append('Carta Porte relacionada no esta validada')
        return faltantes

    def save(self, *args, **kwargs):
        self.total = self.subtotal + self.iva - self.retenciones
        super().save(*args, **kwargs)


class FacturaConcepto(models.Model):
    factura = models.ForeignKey(Factura, on_delete=models.CASCADE, related_name='conceptos')
    concepto = models.CharField(max_length=120)
    descripcion = models.TextField(blank=True)
    cantidad = models.DecimalField(max_digits=12, decimal_places=2, default=1)
    precio_unitario = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    importe = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta:
        ordering = ['factura', 'id']
        verbose_name = 'Concepto factura'
        verbose_name_plural = 'Conceptos factura'

    def save(self, *args, **kwargs):
        self.importe = self.cantidad * self.precio_unitario
        super().save(*args, **kwargs)
        factura = self.factura
        factura.recalcular_totales()
        factura.save(update_fields=['subtotal', 'total', 'fecha_actualizacion'])

    def __str__(self):
        return self.concepto


class PagoAbonoCobranza(models.Model):
    class Tipo(models.TextChoices):
        PAGO = 'PAGO', 'Pago'
        ABONO = 'ABONO', 'Abono'
        SALDO_FAVOR = 'SALDO_FAVOR', 'Saldo a favor'

    class Estado(models.TextChoices):
        REGISTRADO = 'REGISTRADO', 'Registrado'
        APLICADO = 'APLICADO', 'Aplicado'
        CANCELADO = 'CANCELADO', 'Cancelado'

    factura = models.ForeignKey(Factura, on_delete=models.PROTECT, related_name='pagos_cobranza')
    cliente = models.ForeignKey(ClienteFiscal, on_delete=models.PROTECT, related_name='pagos_cobranza')
    tipo = models.CharField(max_length=20, choices=Tipo.choices, default=Tipo.ABONO)
    fecha = models.DateField(default=timezone.localdate)
    moneda = models.CharField(max_length=10, default='MXN')
    importe = models.DecimalField(max_digits=12, decimal_places=2)
    referencia_bancaria = models.CharField(max_length=120, blank=True)
    forma_pago = models.CharField(max_length=80, blank=True)
    observaciones = models.TextField(blank=True)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.REGISTRADO)
    usuario_registro = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    fecha_registro = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha', '-id']
        verbose_name = 'Pago/abono de cobranza'
        verbose_name_plural = 'Pagos/abonos de cobranza'

    def __str__(self):
        return f'{self.get_tipo_display()} {self.importe} - {self.factura}'


class NotaCreditoCobranza(models.Model):
    class Estado(models.TextChoices):
        BORRADOR = 'BORRADOR', 'Borrador'
        APLICADA = 'APLICADA', 'Aplicada'
        CANCELADA = 'CANCELADA', 'Cancelada'

    factura = models.ForeignKey(Factura, on_delete=models.PROTECT, related_name='notas_credito')
    cliente = models.ForeignKey(ClienteFiscal, on_delete=models.PROTECT, related_name='notas_credito')
    folio = models.CharField(max_length=80, blank=True)
    uuid = models.CharField(max_length=80, blank=True)
    fecha = models.DateField(default=timezone.localdate)
    importe = models.DecimalField(max_digits=12, decimal_places=2)
    motivo = models.TextField()
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.BORRADOR)
    usuario_registro = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    fecha_registro = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha', '-id']
        verbose_name = 'Nota de credito de cobranza'
        verbose_name_plural = 'Notas de credito de cobranza'

    def __str__(self):
        return f'Nota credito {self.folio or self.pk} - {self.factura}'


class ContraReciboCliente(models.Model):
    class Estado(models.TextChoices):
        ABIERTO = 'ABIERTO', 'Abierto'
        ENTREGADO = 'ENTREGADO', 'Entregado'
        PAGADO = 'PAGADO', 'Pagado'
        CANCELADO = 'CANCELADO', 'Cancelado'

    cliente = models.ForeignKey(ClienteFiscal, on_delete=models.PROTECT, related_name='contra_recibos')
    facturas = models.ManyToManyField(Factura, related_name='contra_recibos', blank=True)
    folio = models.CharField(max_length=80, blank=True)
    fecha = models.DateField(default=timezone.localdate)
    fecha_promesa_pago = models.DateField(null=True, blank=True)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.ABIERTO)
    observaciones = models.TextField(blank=True)
    usuario_registro = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    fecha_registro = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha', '-id']
        verbose_name = 'Contra recibo de cliente'
        verbose_name_plural = 'Contra recibos de cliente'

    def __str__(self):
        return f'Contra recibo {self.folio or self.pk} - {self.cliente}'


class EstadoCuentaEnvio(models.Model):
    class Estado(models.TextChoices):
        PREPARADO = 'PREPARADO', 'Preparado'
        ENVIADO = 'ENVIADO', 'Enviado'
        ERROR = 'ERROR', 'Error'

    cliente = models.ForeignKey(ClienteFiscal, on_delete=models.PROTECT, related_name='estados_cuenta')
    desde = models.DateField()
    hasta = models.DateField()
    correo_destino = models.EmailField(blank=True)
    archivo = models.FileField(upload_to='cobranza/estados_cuenta/', null=True, blank=True)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.PREPARADO)
    observaciones = models.TextField(blank=True)
    usuario_registro = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    fecha_registro = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha_registro']
        verbose_name = 'Envio de estado de cuenta'
        verbose_name_plural = 'Envios de estados de cuenta'

    def __str__(self):
        return f'Estado de cuenta {self.cliente} {self.desde} - {self.hasta}'


class BitacoraFiscalDocumento(models.Model):
    carta_porte = models.ForeignKey(CartaPorte, on_delete=models.CASCADE, null=True, blank=True, related_name='bitacora')
    factura = models.ForeignKey(Factura, on_delete=models.CASCADE, null=True, blank=True, related_name='bitacora')
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='bitacoras_fiscales')
    accion = models.CharField(max_length=120)
    antes = models.TextField(blank=True)
    despues = models.TextField(blank=True)
    observaciones = models.TextField(blank=True)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha']
        verbose_name = 'Bitacora fiscal'
        verbose_name_plural = 'Bitacoras fiscales'

    def __str__(self):
        return f'{self.accion} - {self.fecha:%Y-%m-%d %H:%M}'


class AutorizacionDocumentalSalida(models.Model):
    programacion_unidad = models.ForeignKey(ProgramacionUnidad, on_delete=models.PROTECT, related_name='autorizaciones_documentales')
    motivo = models.TextField()
    usuario_autoriza = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='autorizaciones_documentales_salida')
    fecha_autorizacion = models.DateTimeField(default=timezone.now)
    activa = models.BooleanField(default=True)

    class Meta:
        ordering = ['-fecha_autorizacion']
        verbose_name = 'Autorizacion documental de salida'
        verbose_name_plural = 'Autorizaciones documentales de salida'
        permissions = [
            ('can_autorizar_salida_sin_documentos', 'Puede autorizar salida sin documentos fiscales'),
        ]

    def __str__(self):
        return f'Autorizacion documental - {self.programacion_unidad}'


class ProgramacionHuamantla(models.Model):
    class TipoOperacion(models.TextChoices):
        SALIDA = 'Salida', 'Salida'
        RETORNO = 'Retorno', 'Retorno'
        INTERCAMBIO = 'Intercambio', 'Intercambio'

    class TipoViaje(models.TextChoices):
        SENCILLO = 'Sencillo', 'Sencillo'
        FULL = 'Full', 'Full'

    class CargaSalida(models.TextChoices):
        ALIMENTO = 'Alimento', 'Alimento'
        EMPAQUE = 'Empaque', 'Empaque'
        VACIO = 'Vacío', 'Vacío'
        OTRO = 'Otro', 'Otro'

    class CargaRetorno(models.TextChoices):
        HUEVO = 'Huevo', 'Huevo'
        VACIO = 'Vacío', 'Vacío'
        OTRO = 'Otro', 'Otro'

    class EstadoOperativo(models.TextChoices):
        PROGRAMADO = 'Programado', 'Programado'
        EN_PROCESO = 'En proceso', 'En proceso'
        CERRADO = 'Cerrado', 'Cerrado'
        CANCELADO = 'Cancelado', 'Cancelado'

    fecha_programacion = models.DateTimeField(default=timezone.now)
    tipo_operacion = models.CharField(max_length=20, choices=TipoOperacion.choices, default=TipoOperacion.SALIDA)
    tipo_viaje = models.CharField(max_length=20, choices=TipoViaje.choices, default=TipoViaje.SENCILLO)
    destino = models.ForeignKey(Destino, on_delete=models.PROTECT, null=True, blank=True)
    unidad = models.ForeignKey(Unidad, on_delete=models.PROTECT)
    remolque_1 = models.ForeignKey(Remolque, on_delete=models.PROTECT, related_name='huamantla_como_remolque_1')
    remolque_2 = models.ForeignKey(
        Remolque,
        on_delete=models.PROTECT,
        related_name='huamantla_como_remolque_2',
        null=True,
        blank=True,
    )
    dolly = models.ForeignKey(Dolly, on_delete=models.PROTECT, null=True, blank=True)
    operador = models.ForeignKey(Operador, on_delete=models.PROTECT)
    carga_salida = models.CharField(max_length=30, choices=CargaSalida.choices, blank=True)
    carga_retorno = models.CharField(max_length=30, choices=CargaRetorno.choices, blank=True)
    descripcion_carga = models.TextField(blank=True)
    estado_operativo = models.CharField(
        max_length=20,
        choices=EstadoOperativo.choices,
        default=EstadoOperativo.PROGRAMADO,
    )
    observaciones = models.TextField(blank=True)

    class Meta:
        ordering = ['-fecha_programacion']
        verbose_name = 'Programación Huamantla'
        verbose_name_plural = 'Programación Huamantla'

    @classmethod
    def estados_activos(cls):
        return [cls.EstadoOperativo.PROGRAMADO, cls.EstadoOperativo.EN_PROCESO]

    def es_activa(self):
        return self.estado_operativo in self.estados_activos()

    def _programaciones_activas(self):
        programaciones = ProgramacionHuamantla.objects.filter(estado_operativo__in=self.estados_activos())
        if self.pk:
            programaciones = programaciones.exclude(pk=self.pk)
        return programaciones

    def _recurso_asignado_previamente(self, campo, recurso):
        if not self.pk or not recurso:
            return False
        try:
            anterior = ProgramacionHuamantla.objects.get(pk=self.pk)
        except ProgramacionHuamantla.DoesNotExist:
            return False
        return getattr(anterior, f'{campo}_id') == recurso.pk

    def _recurso_ocupado_por_huamantla(self, campo, recurso):
        if not recurso:
            return False
        return self._programaciones_activas().filter(**{campo: recurso}).exists()

    def _recurso_ocupado_por_viaje(self, campo, recurso):
        if not recurso:
            return False
        return ProgramacionUnidad.objects.filter(
            estado__in=ProgramacionUnidad.estados_activos(),
            **{campo: recurso},
        ).exists()

    def _recurso_ocupado_por_recolecta(self, campo, recurso):
        if not recurso:
            return False
        return ProgramacionRecolecta.objects.filter(
            estado_operativo__in=ProgramacionRecolecta.estados_activos(),
            **{campo: recurso},
        ).exists()

    def _remolque_ocupado_por_huamantla(self, remolque):
        if not remolque:
            return False
        return self._programaciones_activas().filter(models.Q(remolque_1=remolque) | models.Q(remolque_2=remolque)).exists()

    def _remolque_ocupado_por_viaje(self, remolque):
        if not remolque:
            return False
        return ProgramacionUnidad.objects.filter(
            models.Q(programacion_remolque__remolque=remolque)
            | models.Q(programacion_remolque__remolque_1=remolque)
            | models.Q(programacion_remolque__remolque_2=remolque)
            | models.Q(programacion_remolque_1__remolque=remolque)
            | models.Q(programacion_remolque_1__remolque_1=remolque)
            | models.Q(programacion_remolque_1__remolque_2=remolque)
            | models.Q(programacion_remolque_2__remolque=remolque)
            | models.Q(programacion_remolque_2__remolque_1=remolque)
            | models.Q(programacion_remolque_2__remolque_2=remolque),
            estado__in=ProgramacionUnidad.estados_activos(),
        ).exists()

    def _remolque_ocupado_por_recolecta(self, remolque):
        if not remolque:
            return False
        return ProgramacionRecolecta.objects.filter(
            remolque=remolque,
            estado_operativo__in=ProgramacionRecolecta.estados_activos(),
        ).exists()

    def _validar_area_unidad_operador(self):
        areas_permitidas_unidad = [Unidad.AreaOperativa.TOLVAS, Unidad.AreaOperativa.COMPARTIDA]
        areas_permitidas_operador = [Operador.AreaOperativa.TOLVAS, Operador.AreaOperativa.COMPARTIDA]
        if self.unidad_id and self.unidad.area_operativa not in areas_permitidas_unidad and not self._recurso_asignado_previamente('unidad', self.unidad):
            raise ValidationError('Esta unidad no es de Tolvas/Huamantla. Para usarla aqui marca su area como Compartida.')
        if self.operador_id and self.operador.area_operativa not in areas_permitidas_operador and not self._recurso_asignado_previamente('operador', self.operador):
            raise ValidationError('Este operador no es de Tolvas/Huamantla. Para usarlo aqui marca su area como Compartida.')

    def clean(self):
        self._validar_area_unidad_operador()
        if self.remolque_1_id and self.remolque_2_id and self.remolque_1_id == self.remolque_2_id:
            raise ValidationError('No puedes seleccionar el mismo remolque/tolva dos veces.')
        if self.tipo_viaje == self.TipoViaje.SENCILLO:
            if self.remolque_2_id or self.dolly_id:
                raise ValidationError('Huamantla sencillo requiere 1 remolque/tolva, sin segundo remolque ni dolly.')
            if self.unidad_id and not self.unidad.permiso_federal:
                raise ValidationError('Huamantla sencillo requiere unidad con permiso federal.')
        if self.tipo_viaje == self.TipoViaje.FULL:
            if not self.remolque_2_id or not self.dolly_id:
                raise ValidationError('Huamantla full requiere 2 remolques/tolvas y 1 dolly.')
            if self.unidad_id and not self.unidad.permiso_full:
                raise ValidationError('Huamantla full requiere unidad con permiso full.')

        if self.operador_id:
            if self.operador.bloqueado:
                raise ValidationError('No se puede programar un operador bloqueado.')
            if not self.operador.licencia_federal or not self.operador.medico_actualizado or not self.operador.licencia_estatal:
                raise ValidationError('El operador no tiene documentos completos.')

        if self.es_activa():
            from . import disponibilidad

            for campo, recurso, mensaje in (
                ('unidad', self.unidad, 'Esta unidad no esta disponible para Huamantla.'),
                ('operador', self.operador, 'Este operador no esta disponible para Huamantla.'),
                ('dolly', self.dolly, 'Este dolly no esta disponible para Huamantla.'),
            ):
                if not recurso or self._recurso_asignado_previamente(campo, recurso):
                    continue
                if self._recurso_ocupado_por_huamantla(campo, recurso) or self._recurso_ocupado_por_viaje(campo, recurso) or self._recurso_ocupado_por_recolecta(campo, recurso):
                    raise ValidationError(mensaje)
            for remolque in (self.remolque_1, self.remolque_2):
                if not remolque:
                    continue
                if self._remolque_ocupado_por_huamantla(remolque) or self._remolque_ocupado_por_viaje(remolque) or self._remolque_ocupado_por_recolecta(remolque):
                    raise ValidationError('Este remolque/tolva ya esta ocupado en otro proceso activo.')
                if not disponibilidad.obtener_disponibilidad_remolque(remolque)['disponible']:
                    raise ValidationError('Este remolque/tolva no esta disponible para Huamantla.')

    def ocupar_recursos(self):
        for recurso in (self.unidad, self.remolque_1, self.remolque_2, self.dolly, self.operador):
            if recurso and hasattr(recurso, 'disponible') and recurso.disponible:
                recurso.disponible = False
                recurso.save(update_fields=['disponible'])

    def liberar_recursos(self):
        for campo, recurso in (('unidad', self.unidad), ('dolly', self.dolly), ('operador', self.operador)):
            if recurso and not self._recurso_ocupado_por_huamantla(campo, recurso) and not self._recurso_ocupado_por_viaje(campo, recurso) and not self._recurso_ocupado_por_recolecta(campo, recurso):
                recurso.disponible = True
                recurso.save(update_fields=['disponible'])
        for remolque in (self.remolque_1, self.remolque_2):
            if remolque and not self._remolque_ocupado_por_huamantla(remolque) and not self._remolque_ocupado_por_viaje(remolque) and not self._remolque_ocupado_por_recolecta(remolque):
                remolque.disponible = True
                remolque.save(update_fields=['disponible'])

    def save(self, *args, **kwargs):
        programacion_anterior = None
        if self.pk:
            try:
                programacion_anterior = ProgramacionHuamantla.objects.select_related(
                    'unidad',
                    'remolque_1',
                    'remolque_2',
                    'dolly',
                    'operador',
                ).get(pk=self.pk)
            except ProgramacionHuamantla.DoesNotExist:
                programacion_anterior = None
        self.full_clean()
        super().save(*args, **kwargs)
        if programacion_anterior:
            programacion_anterior.liberar_recursos()
        if self.es_activa():
            self.ocupar_recursos()
        else:
            self.liberar_recursos()

    def __str__(self):
        return f'{self.fecha_programacion:%Y-%m-%d} - Huamantla - {self.tipo_viaje}'


class ProgramacionRecolecta(models.Model):
    class Seccion(models.TextChoices):
        CONO = 'Cono', 'Cono'

    class CargaParaGranja(models.TextChoices):
        REJA = 'Reja', 'Reja'
        EMPAQUE = 'Empaque', 'Empaque'
        CONO = 'Cono', 'Cono'
        VACIO_ADELANTO = 'Vacío de adelanto', 'Vacío de adelanto'
        CARGA_DIRECTA = 'Carga directa', 'Carga directa'
        OTRO = 'Otro', 'Otro'

    class EstadoOperativo(models.TextChoices):
        PROGRAMADO = 'Programado', 'Programado'
        EN_PROCESO = 'En proceso', 'En proceso'
        CERRADO = 'Cerrado', 'Cerrado'
        CANCELADO = 'Cancelado', 'Cancelado'

    fecha_programacion = models.DateTimeField(default=timezone.now)
    seccion = models.CharField(max_length=10)
    remolque = models.ForeignKey(Remolque, on_delete=models.PROTECT)
    unidad = models.ForeignKey(Unidad, on_delete=models.PROTECT)
    dolly = models.ForeignKey(Dolly, on_delete=models.PROTECT, null=True, blank=True)
    operador = models.ForeignKey(Operador, on_delete=models.PROTECT)
    carga_para_granja = models.CharField(
        'Qué lleva para la granja',
        max_length=30,
        choices=CargaParaGranja.choices,
    )
    descripcion_carga_granja = models.TextField(
        'Descripción adicional de carga',
        blank=True,
        null=True,
    )
    estado_operativo = models.CharField(
        max_length=20,
        choices=EstadoOperativo.choices,
        default=EstadoOperativo.PROGRAMADO,
    )
    observaciones = models.TextField(blank=True)

    class Meta:
        ordering = ['-fecha_programacion']
        verbose_name = 'Programación Recolecta'
        verbose_name_plural = 'Programación Recolecta'

    @classmethod
    def estados_activos(cls):
        return [cls.EstadoOperativo.PROGRAMADO, cls.EstadoOperativo.EN_PROCESO]

    def es_activa(self):
        return self.estado_operativo in self.estados_activos()

    def _programaciones_activas(self):
        programaciones = ProgramacionRecolecta.objects.filter(estado_operativo__in=self.estados_activos())
        if self.pk:
            programaciones = programaciones.exclude(pk=self.pk)
        return programaciones

    def _recurso_asignado_previamente(self, campo, recurso):
        if not self.pk or not recurso:
            return False
        try:
            anterior = ProgramacionRecolecta.objects.get(pk=self.pk)
        except ProgramacionRecolecta.DoesNotExist:
            return False
        return getattr(anterior, f'{campo}_id') == recurso.pk

    def _recurso_ocupado_por_recolecta(self, campo, recurso):
        if not recurso:
            return False
        return self._programaciones_activas().filter(**{campo: recurso}).exists()

    def _recurso_ocupado_por_viaje(self, campo, recurso):
        if not recurso:
            return False
        return ProgramacionUnidad.objects.filter(
            estado__in=ProgramacionUnidad.estados_activos(),
            **{campo: recurso},
        ).exists()

    def _remolque_ocupado_por_viaje(self):
        return ProgramacionUnidad.objects.filter(
            models.Q(programacion_remolque__remolque=self.remolque)
            | models.Q(programacion_remolque__remolque_1=self.remolque)
            | models.Q(programacion_remolque__remolque_2=self.remolque)
            | models.Q(programacion_remolque_1__remolque=self.remolque)
            | models.Q(programacion_remolque_1__remolque_1=self.remolque)
            | models.Q(programacion_remolque_1__remolque_2=self.remolque)
            | models.Q(programacion_remolque_2__remolque=self.remolque)
            | models.Q(programacion_remolque_2__remolque_1=self.remolque)
            | models.Q(programacion_remolque_2__remolque_2=self.remolque),
            estado__in=ProgramacionUnidad.estados_activos(),
        ).exists()

    def clean(self):
        if self.seccion != self.Seccion.CONO:
            try:
                numero_seccion = int(self.seccion)
            except (TypeError, ValueError):
                raise ValidationError('La sección debe ser un número del 1 al 33 o Cono.')
            if numero_seccion < 1 or numero_seccion > 33:
                raise ValidationError('La sección debe ser un número del 1 al 33 o Cono.')

        if (
            self.unidad_id
            and self.unidad.area_operativa == Unidad.AreaOperativa.REPARTO
            and not self._recurso_asignado_previamente('unidad', self.unidad)
        ):
            raise ValidationError('Esta unidad es de Reparto. Para usarla en Recolecta marca su area como Compartida.')

        if (
            self.operador_id
            and self.operador.area_operativa == Operador.AreaOperativa.REPARTO
            and not self._recurso_asignado_previamente('operador', self.operador)
        ):
            raise ValidationError('Este operador es de Reparto. Para usarlo en Recolecta marca su area como Compartida.')

        if not self._recurso_asignado_previamente('operador', self.operador):
            from . import disponibilidad

            if not disponibilidad.obtener_disponibilidad_operador(self.operador)['disponible']:
                raise ValidationError('No se puede programar un operador no disponible.')
        if self.operador.bloqueado:
            raise ValidationError('No se puede programar un operador bloqueado.')
        if not self.operador.licencia_federal or not self.operador.medico_actualizado or not self.operador.licencia_estatal:
            raise ValidationError('El operador no tiene documentos completos.')

        if self.es_activa():
            if self._recurso_ocupado_por_recolecta('remolque', self.remolque) or self._remolque_ocupado_por_viaje():
                raise ValidationError('Este remolque ya está ocupado en otro proceso activo.')
            if not self._recurso_asignado_previamente('remolque', self.remolque):
                from . import disponibilidad

                if not disponibilidad.obtener_disponibilidad_remolque(self.remolque)['disponible']:
                    raise ValidationError('Este remolque no está disponible para recolecta.')
            if self._recurso_ocupado_por_recolecta('unidad', self.unidad) or self._recurso_ocupado_por_viaje('unidad', self.unidad):
                raise ValidationError('Esta unidad ya está ocupada en otro proceso activo.')
            if not self._recurso_asignado_previamente('unidad', self.unidad):
                from . import disponibilidad

                if not disponibilidad.obtener_disponibilidad_unidad(self.unidad)['disponible']:
                    raise ValidationError('Esta unidad no está disponible para recolecta.')
            if self.dolly_id and (self._recurso_ocupado_por_recolecta('dolly', self.dolly) or self._recurso_ocupado_por_viaje('dolly', self.dolly)):
                raise ValidationError('Este dolly ya estÃ¡ ocupado en otro proceso activo.')
            if self.dolly_id and not self._recurso_asignado_previamente('dolly', self.dolly):
                from . import disponibilidad

                if not disponibilidad.obtener_disponibilidad_dolly(self.dolly)['disponible']:
                    raise ValidationError('Este dolly no estÃ¡ disponible para recolecta.')
            if self._recurso_ocupado_por_recolecta('operador', self.operador) or self._recurso_ocupado_por_viaje('operador', self.operador):
                raise ValidationError('Este operador ya está ocupado en otro proceso activo.')

    def ocupar_recursos(self):
        for recurso in (self.remolque, self.unidad, self.dolly, self.operador):
            if not recurso:
                continue
            if recurso.disponible:
                recurso.disponible = False
                recurso.save(update_fields=['disponible'])

    def liberar_recursos(self):
        recursos = [
            ('unidad', self.unidad),
            ('dolly', self.dolly),
            ('operador', self.operador),
        ]
        for campo, recurso in recursos:
            if (
                recurso
                and not self._recurso_ocupado_por_recolecta(campo, recurso)
                and not self._recurso_ocupado_por_viaje(campo, recurso)
            ):
                recurso.disponible = True
                recurso.save(update_fields=['disponible'])

        if (
            self.remolque
            and not self._recurso_ocupado_por_recolecta('remolque', self.remolque)
            and not self._remolque_ocupado_por_viaje()
        ):
            self.remolque.disponible = True
            self.remolque.save(update_fields=['disponible'])

    def save(self, *args, **kwargs):
        programacion_anterior = None
        if self.pk:
            try:
                programacion_anterior = ProgramacionRecolecta.objects.select_related(
                    'remolque',
                    'unidad',
                    'dolly',
                    'operador',
                ).get(pk=self.pk)
            except ProgramacionRecolecta.DoesNotExist:
                programacion_anterior = None

        self.full_clean()
        super().save(*args, **kwargs)

        if programacion_anterior:
            programacion_anterior.liberar_recursos()

        if self.es_activa():
            self.ocupar_recursos()
        else:
            self.liberar_recursos()

    def __str__(self):
        return f'{self.fecha_programacion:%Y-%m-%d} - Sección {self.seccion}'


class EmpresaLogo(models.Model):
    nombre_empresa = models.CharField(max_length=120)
    logo = models.ImageField(
        upload_to='logos_empresas/',
        validators=[FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png'])],
    )
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-activo', 'nombre_empresa']
        verbose_name = 'Logotipo de empresa'
        verbose_name_plural = 'Logotipos de empresas'

    def __str__(self):
        return self.nombre_empresa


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
