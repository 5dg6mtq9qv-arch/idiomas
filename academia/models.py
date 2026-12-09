from decimal import Decimal

from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Sum
from django.utils import timezone


class Academia(models.Model):
    nombre = models.CharField(max_length=150, default="Jeito Brasileiro · Academia de Português")
    eslogan = models.CharField(
        max_length=220,
        default="Aprende portugués con fluidez, cultura y profesores nativos.",
    )
    ruc = models.CharField(max_length=20, blank=True, default="1790000000001")
    direccion = models.CharField(max_length=250, blank=True, default="Av. República y Eloy Alfaro, Quito")
    telefono = models.CharField(max_length=40, blank=True, default="+593 99 000 0000")
    correo = models.EmailField(blank=True, default="hola@falabrasil.edu.ec")
    mision = models.TextField(
        blank=True,
        default=(
            "Formar hablantes seguros de portugués mediante clases prácticas, "
            "acompañamiento personalizado e inmersión en la cultura lusófona."
        ),
    )
    vision = models.TextField(
        blank=True,
        default=(
            "Ser la academia referente de enseñanza del portugués en la región, "
            "conectando estudiantes con oportunidades académicas y profesionales en Brasil y Portugal."
        ),
    )
    iva_porcentaje = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Porcentaje de IVA por defecto al emitir facturas (ej. 0.00 o 15.00).",
    )
    establecimiento = models.CharField(max_length=3, default="001")
    punto_emision = models.CharField(max_length=3, default="001")
    secuencial_factura = models.PositiveIntegerField(default=1)
    logo = models.ImageField(upload_to="academia/", blank=True, null=True)

    class Meta:
        verbose_name = "Configuración de Academia"
        verbose_name_plural = "Configuración de Academia"

    def __str__(self):
        return self.nombre

    def siguiente_numero_factura(self):
        numero = f"{self.establecimiento}-{self.punto_emision}-{self.secuencial_factura:07d}"
        self.secuencial_factura += 1
        self.save(update_fields=["secuencial_factura"])
        return numero


class Curso(models.Model):
    NIVEL_CHOICES = [
        ("A1", "A1 · Iniciante"),
        ("A2", "A2 · Básico"),
        ("B1", "B1 · Intermediário"),
        ("B2", "B2 · Avançado"),
        ("C1", "C1 · Fluente"),
        ("CONVERSACION", "Conversación"),
        ("CELPE", "Preparación CELPE-Bras"),
        ("PRIVADO", "Clases Privadas 1 a 1"),
    ]
    MODALIDAD_CHOICES = [
        ("ONLINE", "Online en vivo"),
        ("PRESENCIAL", "Presencial"),
        ("HIBRIDO", "Híbrido"),
    ]

    codigo = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=140)
    nivel = models.CharField(max_length=20, choices=NIVEL_CHOICES, default="A1")
    modalidad = models.CharField(max_length=20, choices=MODALIDAD_CHOICES, default="ONLINE")
    descripcion = models.TextField(blank=True)
    duracion_semanas = models.PositiveSmallIntegerField(default=12)
    horas_semana = models.PositiveSmallIntegerField(default=4)
    horario_referencia = models.CharField(
        max_length=120,
        blank=True,
        default="Horario a acordar (en línea)",
    )
    precio_hora = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("6.00"),
        help_text="Tarifa por hora en línea (por defecto $6.00/h).",
    )
    precio_mensual = models.DecimalField(max_digits=10, decimal_places=2)
    precio_matricula = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    destacado = models.BooleanField(default=False)
    activo = models.BooleanField(default=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["precio_mensual", "codigo"]
        verbose_name = "Curso / Plan"
        verbose_name_plural = "Cursos y Precios"

    def __str__(self):
        return f"{self.nombre} (${self.precio_mensual}/mes)"


class Docente(models.Model):
    MODALIDAD_PAGO_CHOICES = [
        ("MENSUAL", "Sueldo mensual fijo"),
        ("POR_HORA", "Pago por hora dictada"),
    ]
    NIVEL_CERTIFICADO_CHOICES = [
        ("Nativo", "Nativo (Brasil / Portugal)"),
        ("C2", "C2 · Maestría"),
        ("C1", "C1 · Avanzado"),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="perfil_docente",
    )
    nombres = models.CharField(max_length=100)
    apellidos = models.CharField(max_length=100, blank=True)
    identificacion = models.CharField(max_length=20, unique=True, null=True, blank=True)
    correo = models.EmailField(blank=True)
    telefono = models.CharField(max_length=30, blank=True)
    especialidad = models.CharField(
        max_length=150,
        default="Portugués Brasileño · Enseñanza Comunicativa",
    )
    nivel_certificado = models.CharField(
        max_length=20,
        choices=NIVEL_CERTIFICADO_CHOICES,
        default="Nativo",
    )
    modalidad_pago = models.CharField(
        max_length=20,
        choices=MODALIDAD_PAGO_CHOICES,
        default="MENSUAL",
    )
    salario_base = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    tarifa_hora = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("12.00"))
    fecha_ingreso = models.DateField(default=timezone.localdate)
    activo = models.BooleanField(default=True)
    foto = models.ImageField(upload_to="docentes/", blank=True, null=True)
    biografia = models.TextField(blank=True)

    class Meta:
        ordering = ["apellidos", "nombres"]
        verbose_name = "Docente"
        verbose_name_plural = "Docentes"

    def __str__(self):
        return f"{self.nombres} {self.apellidos}".strip()

    @property
    def nombre_completo(self):
        return f"{self.nombres} {self.apellidos}".strip()

    @property
    def iniciales(self):
        return f"{self.nombres[:1]}{self.apellidos[:1]}".upper()


class Alumno(models.Model):
    ESTADO_CHOICES = [
        ("ACTIVO", "Activo"),
        ("PAUSADO", "Pausado"),
        ("EGRESADO", "Egresado"),
        ("RETIRADO", "Retirado"),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="perfil_alumno",
    )
    nombres = models.CharField(max_length=100)
    apellidos = models.CharField(max_length=100)
    identificacion = models.CharField(
        max_length=20,
        unique=True,
        null=True,
        blank=True,
        verbose_name="Cédula / RUC / Pasaporte",
    )
    correo = models.EmailField()
    telefono = models.CharField(max_length=30, blank=True)
    direccion = models.CharField(max_length=220, blank=True)
    curso = models.ForeignKey(
        Curso,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="alumnos",
    )
    docente = models.ForeignKey(
        Docente,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="alumnos",
    )
    tarifa_mensual_personalizada = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Dejar vacío para usar el precio mensual del curso asignado.",
    )
    horas_semanales = models.PositiveSmallIntegerField(
        default=2,
        validators=[MinValueValidator(1), MaxValueValidator(20)],
        help_text="Horas semanales acordadas (tarifa base $6.00/hora en línea).",
    )
    horario_preferido = models.CharField(
        max_length=160,
        blank=True,
        default="Horario a acordar",
        help_text="Ej. Lunes y Miércoles 19:00 o Tardes a acordar.",
    )
    dia_vencimiento = models.PositiveSmallIntegerField(
        default=5,
        validators=[MinValueValidator(1), MaxValueValidator(28)],
    )
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default="ACTIVO")
    fecha_inscripcion = models.DateField(default=timezone.localdate)
    observaciones = models.TextField(blank=True)
    foto = models.ImageField(upload_to="alumnos/", blank=True, null=True)

    class Meta:
        ordering = ["apellidos", "nombres"]
        verbose_name = "Alumno"
        verbose_name_plural = "Alumnos"

    def __str__(self):
        return f"{self.nombres} {self.apellidos}".strip()

    @property
    def nombre_completo(self):
        return f"{self.nombres} {self.apellidos}".strip()

    @property
    def iniciales(self):
        return f"{self.nombres[:1]}{self.apellidos[:1]}".upper()

    @property
    def cuota_mensual(self):
        if self.tarifa_mensual_personalizada is not None:
            return self.tarifa_mensual_personalizada
        if self.curso:
            if self.curso.precio_mensual and self.curso.precio_mensual > 0:
                return self.curso.precio_mensual
            return (self.curso.precio_hora or Decimal("6.00")) * Decimal(self.horas_semanales * 4)
        return Decimal("6.00") * Decimal(self.horas_semanales * 4)


class Cobro(models.Model):
    CONCEPTO_CHOICES = [
        ("MENSUALIDAD", "Mensualidad"),
        ("MATRICULA", "Matrícula"),
        ("MATERIAL", "Material didáctico"),
        ("EXAMEN", "Derecho de examen"),
        ("OTRO", "Otro"),
    ]
    ESTADO_CHOICES = [
        ("PENDIENTE", "Pendiente"),
        ("PARCIAL", "Pago parcial"),
        ("PAGADO", "Pagado"),
        ("VENCIDO", "Vencido"),
        ("ANULADO", "Anulado"),
    ]

    alumno = models.ForeignKey(Alumno, on_delete=models.CASCADE, related_name="cobros")
    curso = models.ForeignKey(Curso, on_delete=models.SET_NULL, null=True, blank=True)
    concepto = models.CharField(max_length=20, choices=CONCEPTO_CHOICES, default="MENSUALIDAD")
    mes = models.CharField(max_length=7, blank=True, help_text="Formato YYYY-MM")
    descripcion = models.CharField(max_length=180)
    monto = models.DecimalField(max_digits=10, decimal_places=2)
    descuento = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    fecha_vencimiento = models.DateField(default=timezone.localdate)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default="PENDIENTE")
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha_vencimiento", "-id"]
        verbose_name = "Cobro"
        verbose_name_plural = "Cobros y Mensualidades"

    def __str__(self):
        return f"{self.alumno.nombre_completo} · {self.descripcion} (${self.total_a_pagar})"

    @property
    def total_a_pagar(self):
        return max(Decimal("0.00"), (self.monto or Decimal("0.00")) - (self.descuento or Decimal("0.00")))

    @property
    def total_pagado(self):
        agg = self.pagos.aggregate(total=Sum("monto"))
        return agg["total"] or Decimal("0.00")

    @property
    def saldo(self):
        return max(Decimal("0.00"), self.total_a_pagar - self.total_pagado)

    @property
    def porcentaje_pagado(self):
        total = self.total_a_pagar
        if total <= 0:
            return 100
        return min(100, int((self.total_pagado / total) * 100))

    def actualizar_estado(self):
        if self.estado == "ANULADO":
            return
        pagado = self.total_pagado
        total = self.total_a_pagar
        if pagado >= total and total > 0:
            nuevo = "PAGADO"
        elif pagado > 0:
            nuevo = "PARCIAL"
        elif self.fecha_vencimiento < timezone.localdate():
            nuevo = "VENCIDO"
        else:
            nuevo = "PENDIENTE"
        if nuevo != self.estado:
            self.estado = nuevo
            self.save(update_fields=["estado"])


class PagoAlumno(models.Model):
    METODO_CHOICES = [
        ("TRANSFERENCIA", "Transferencia bancaria"),
        ("EFECTIVO", "Efectivo"),
        ("TARJETA", "Tarjeta de crédito/débito"),
        ("PAYPHONE", "PayPhone / Link de pago"),
        ("OTRO", "Otro"),
    ]

    cobro = models.ForeignKey(Cobro, on_delete=models.CASCADE, related_name="pagos")
    fecha_pago = models.DateField(default=timezone.localdate)
    monto = models.DecimalField(max_digits=10, decimal_places=2)
    metodo = models.CharField(max_length=20, choices=METODO_CHOICES, default="TRANSFERENCIA")
    referencia = models.CharField(max_length=80, blank=True)
    observacion = models.CharField(max_length=200, blank=True)
    registrado_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pagos_registrados",
    )
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha_pago", "-id"]
        verbose_name = "Pago de Alumno"
        verbose_name_plural = "Pagos de Alumnos"

    def __str__(self):
        return f"Pago ${self.monto} · {self.cobro.alumno.nombre_completo}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.cobro.actualizar_estado()

    def delete(self, *args, **kwargs):
        cobro = self.cobro
        super().delete(*args, **kwargs)
        cobro.actualizar_estado()


class Factura(models.Model):
    ESTADO_CHOICES = [
        ("EMITIDA", "Emitida"),
        ("ANULADA", "Anulada"),
    ]

    numero = models.CharField(max_length=30, unique=True)
    alumno = models.ForeignKey(Alumno, on_delete=models.PROTECT, related_name="facturas")
    cobro = models.ForeignKey(
        Cobro,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="facturas",
    )
    pago = models.ForeignKey(
        PagoAlumno,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="facturas",
    )
    fecha_emision = models.DateField(default=timezone.localdate)
    razon_social = models.CharField(max_length=160)
    identificacion_fiscal = models.CharField(max_length=20, verbose_name="RUC / Cédula / Pasaporte")
    correo_facturacion = models.EmailField(blank=True)
    direccion_facturacion = models.CharField(max_length=220, blank=True)
    concepto = models.CharField(max_length=220)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    porcentaje_iva = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.00"))
    iva = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    total = models.DecimalField(max_digits=10, decimal_places=2)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default="EMITIDA")
    observaciones = models.TextField(blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha_emision", "-id"]
        verbose_name = "Factura"
        verbose_name_plural = "Facturas"

    def __str__(self):
        return f"Factura {self.numero} · {self.razon_social} (${self.total})"


class GastoAcademia(models.Model):
    CATEGORIA_CHOICES = [
        ("NOMINA", "Nómina docente"),
        ("ALQUILER", "Alquiler / Local"),
        ("PLATAFORMA", "Plataformas y Zoom"),
        ("MATERIAL", "Material didáctico"),
        ("MARKETING", "Marketing y publicidad"),
        ("SERVICIOS", "Servicios básicos"),
        ("OTRO", "Otros gastos"),
    ]

    fecha = models.DateField(default=timezone.localdate)
    categoria = models.CharField(max_length=20, choices=CATEGORIA_CHOICES, default="OTRO")
    concepto = models.CharField(max_length=180)
    monto = models.DecimalField(max_digits=10, decimal_places=2)
    comprobante = models.CharField(max_length=80, blank=True)
    observacion = models.TextField(blank=True)

    class Meta:
        ordering = ["-fecha", "-id"]
        verbose_name = "Gasto de Academia"
        verbose_name_plural = "Gastos de Academia"

    def __str__(self):
        return f"{self.concepto} (${self.monto})"


class NominaDocente(models.Model):
    ESTADO_CHOICES = [
        ("PENDIENTE", "Pendiente"),
        ("PAGADO", "Pagado"),
    ]

    docente = models.ForeignKey(Docente, on_delete=models.CASCADE, related_name="nominas")
    mes = models.CharField(max_length=7, help_text="Formato YYYY-MM")
    horas_dictadas = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("0.00"))
    salario_base = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    bonos = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    descuentos = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    total_pagar = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default="PENDIENTE")
    fecha_pago = models.DateField(null=True, blank=True)
    metodo_pago = models.CharField(max_length=40, blank=True, default="Transferencia")
    comprobante = models.CharField(max_length=80, blank=True)
    gasto_asociado = models.OneToOneField(
        GastoAcademia,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="nomina_origen",
    )

    class Meta:
        ordering = ["-mes", "docente__apellidos"]
        unique_together = ("docente", "mes")
        verbose_name = "Nómina Docente"
        verbose_name_plural = "Nóminas Docentes"

    def __str__(self):
        return f"{self.docente.nombre_completo} · {self.mes} (${self.total_pagar})"

    def calcular_total(self):
        if self.docente.modalidad_pago == "POR_HORA":
            base = (self.horas_dictadas or Decimal("0.00")) * (self.docente.tarifa_hora or Decimal("0.00"))
        else:
            base = self.salario_base or self.docente.salario_base or Decimal("0.00")
        return max(Decimal("0.00"), base + (self.bonos or Decimal("0.00")) - (self.descuentos or Decimal("0.00")))

    def save(self, *args, **kwargs):
        self.total_pagar = self.calcular_total()
        super().save(*args, **kwargs)
        if self.estado == "PAGADO":
            fecha = self.fecha_pago or timezone.localdate()
            concepto = f"Nómina docente {self.mes} · {self.docente.nombre_completo}"
            if self.gasto_asociado:
                self.gasto_asociado.fecha = fecha
                self.gasto_asociado.concepto = concepto
                self.gasto_asociado.monto = self.total_pagar
                self.gasto_asociado.comprobante = self.comprobante
                self.gasto_asociado.save()
            else:
                gasto = GastoAcademia.objects.create(
                    fecha=fecha,
                    categoria="NOMINA",
                    concepto=concepto,
                    monto=self.total_pagar,
                    comprobante=self.comprobante,
                )
                self.gasto_asociado = gasto
                NominaDocente.objects.filter(pk=self.pk).update(gasto_asociado=gasto)


class ClaseRegistro(models.Model):
    ASISTENCIA_CHOICES = [
        ("PRESENTE", "Presente"),
        ("AUSENTE", "Ausente"),
        ("JUSTIFICADO", "Justificado"),
    ]

    alumno = models.ForeignKey(Alumno, on_delete=models.CASCADE, related_name="clases")
    docente = models.ForeignKey(
        Docente,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="clases",
    )
    curso = models.ForeignKey(Curso, on_delete=models.SET_NULL, null=True, blank=True)
    fecha = models.DateField(default=timezone.localdate)
    tema = models.CharField(max_length=180)
    asistencia = models.CharField(max_length=20, choices=ASISTENCIA_CHOICES, default="PRESENTE")
    desempeno = models.PositiveSmallIntegerField(
        default=5,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text="Valoración de 1 a 5 estrellas",
    )
    observaciones = models.TextField(blank=True)
    tarea = models.CharField(max_length=220, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha", "-id"]
        verbose_name = "Registro de Clase"
        verbose_name_plural = "Registros de Clases"

    def __str__(self):
        return f"{self.alumno.nombre_completo} · {self.tema} ({self.fecha})"


class AgendaDocente(models.Model):
    ESTADO_CHOICES = [
        ("PROGRAMADA", "Programada (por confirmar)"),
        ("CONFIRMADA", "Confirmada"),
        ("COMPLETADA", "Completada"),
        ("REPROGRAMADA", "Reprogramada"),
        ("CANCELADA", "Cancelada"),
    ]
    MODALIDAD_CHOICES = [
        ("ONLINE", "En línea"),
        ("PRESENCIAL", "Presencial"),
    ]

    docente = models.ForeignKey(
        Docente,
        on_delete=models.CASCADE,
        related_name="agenda",
    )
    alumno = models.ForeignKey(
        Alumno,
        on_delete=models.CASCADE,
        related_name="sesiones_agendadas",
        null=True,
        blank=True,
    )
    curso = models.ForeignKey(
        Curso,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    fecha = models.DateField(default=timezone.localdate)
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()
    modalidad = models.CharField(max_length=20, choices=MODALIDAD_CHOICES, default="ONLINE")
    enlace_clase = models.CharField(
        max_length=250,
        blank=True,
        default="https://meet.google.com/",
        help_text="Enlace de videollamada para la clase en línea.",
    )
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default="PROGRAMADA")
    notas = models.CharField(max_length=220, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["fecha", "hora_inicio"]
        verbose_name = "Sesión de Agenda Docente"
        verbose_name_plural = "Agenda de Docentes"

    def __str__(self):
        alumno_txt = self.alumno.nombre_completo if self.alumno else "Bloque disponible"
        return f"{self.docente.nombre_completo} · {self.fecha} {self.hora_inicio:%H:%M} · {alumno_txt}"
