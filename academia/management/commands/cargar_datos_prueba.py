from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from django.utils import timezone

from academia.models import (
    Academia,
    Alumno,
    ClaseRegistro,
    Cobro,
    Curso,
    Docente,
    Factura,
    GastoAcademia,
    NominaDocente,
    PagoAlumno,
)
from academia.roles import GRUPO_ADMIN, GRUPO_ALUMNO, GRUPO_DOCENTE
from academia.views import _generar_agenda_alumno


class Command(BaseCommand):
    help = "Carga datos de demostración idempotentes para la academia de portugués."

    def handle(self, *args, **options):
        academia, _ = Academia.objects.get_or_create(
            pk=1,
            defaults={
                "nombre": "Jeito Brasileiro · Academia de Português",
                "ruc": "1793214560001",
                "direccion": "Av. República E7-123 y Diego de Almagro, Quito",
                "telefono": "+593 99 456 7890",
                "correo": "hola@falabrasil.edu.ec",
                "iva_porcentaje": Decimal("0.00"),
            },
        )

        if not User.objects.filter(is_superuser=True).exists():
            admin_user = User.objects.create_superuser(
                "admin", "admin@falabrasil.edu.ec", "AdminPortugues2026!"
            )
            grupo_admin, _ = Group.objects.get_or_create(name=GRUPO_ADMIN)
            admin_user.groups.add(grupo_admin)

        cursos_data = [
            {
                "codigo": "PT-A1",
                "nombre": "Português Iniciante (A1)",
                "nivel": "A1",
                "modalidad": "ONLINE",
                "duracion_semanas": 12,
                "horas_semana": 2,
                "horario_referencia": "Horario a acordar (en línea)",
                "precio_hora": Decimal("6.00"),
                "precio_mensual": Decimal("48.00"),
                "precio_matricula": Decimal("0.00"),
                "descripcion": "Empieza desde cero: fonética brasileña, saludos, presente y conversaciones reales a $6/hora.",
                "destacado": False,
            },
            {
                "codigo": "PT-A2",
                "nombre": "Português Básico (A2)",
                "nivel": "A2",
                "modalidad": "ONLINE",
                "duracion_semanas": 12,
                "horas_semana": 2,
                "horario_referencia": "Horario a acordar (en línea)",
                "precio_hora": Decimal("6.00"),
                "precio_mensual": Decimal("48.00"),
                "precio_matricula": Decimal("0.00"),
                "descripcion": "Amplía tu vocabulario, tiempos pasados, viajes y fluidez en situaciones laborales a $6/hora.",
                "destacado": True,
            },
            {
                "codigo": "PT-B1",
                "nombre": "Português Intermediário (B1)",
                "nivel": "B1",
                "modalidad": "ONLINE",
                "duracion_semanas": 14,
                "horas_semana": 3,
                "horario_referencia": "Horario a acordar (en línea)",
                "precio_hora": Decimal("6.00"),
                "precio_mensual": Decimal("72.00"),
                "precio_matricula": Decimal("0.00"),
                "descripcion": "Debates, comprensión auditiva avanzada, subjuntivo y redacción profesional a $6/hora.",
                "destacado": False,
            },
            {
                "codigo": "PT-CELPE",
                "nombre": "Preparación CELPE-Bras",
                "nivel": "CELPE",
                "modalidad": "ONLINE",
                "duracion_semanas": 8,
                "horas_semana": 4,
                "horario_referencia": "Horario a acordar (en línea)",
                "precio_hora": Decimal("6.00"),
                "precio_mensual": Decimal("96.00"),
                "precio_matricula": Decimal("0.00"),
                "descripcion": "Simulacros reales de examen oral y escrito para certificación oficial del MEC de Brasil a $6/hora.",
                "destacado": False,
            },
        ]
        cursos = {}
        for item in cursos_data:
            curso, _ = Curso.objects.update_or_create(codigo=item["codigo"], defaults=item)
            cursos[item["codigo"]] = curso

        grupo_doc, _ = Group.objects.get_or_create(name=GRUPO_DOCENTE)
        docentes_data = [
            (
                "profe.fernanda",
                "Fernanda",
                "Oliveira",
                "1750011223",
                "fernanda@falabrasil.edu.ec",
                "Nativo",
                "MENSUAL",
                Decimal("750.00"),
                Decimal("15.00"),
            ),
            (
                "profe.lucas",
                "Lucas",
                "Mendes",
                "1750044556",
                "lucas@falabrasil.edu.ec",
                "C2",
                "POR_HORA",
                Decimal("0.00"),
                Decimal("14.00"),
            ),
        ]
        docentes = {}
        for uname, nom, ape, ident, email, niv, mod, sal, tarifa in docentes_data:
            user, created = User.objects.get_or_create(
                username=uname,
                defaults={"email": email, "first_name": nom, "last_name": ape},
            )
            if created:
                user.set_password("DemoPortugues2026!")
                user.save()
            user.groups.add(grupo_doc)
            doc, _ = Docente.objects.get_or_create(
                identificacion=ident,
                defaults={
                    "user": user,
                    "nombres": nom,
                    "apellidos": ape,
                    "correo": email,
                    "nivel_certificado": niv,
                    "modalidad_pago": mod,
                    "salario_base": sal,
                    "tarifa_hora": tarifa,
                },
            )
            docentes[uname] = doc

        grupo_al, _ = Group.objects.get_or_create(name=GRUPO_ALUMNO)
        alumnos_data = [
            ("ana.silva", "Ana", "Silva", "1712345678", "ana@ejemplo.com", "PT-A1", "profe.fernanda"),
            ("carlos.mendez", "Carlos", "Méndez", "1723456789", "carlos@ejemplo.com", "PT-A2", "profe.fernanda"),
            ("sofia.costa", "Sofía", "Costa", "1734567890", "sofia@ejemplo.com", "PT-CELPE", "profe.lucas"),
        ]
        hoy = timezone.localdate()
        mes_actual = hoy.strftime("%Y-%m")

        for uname, nom, ape, ident, email, c_cod, d_uname in alumnos_data:
            user, created = User.objects.get_or_create(
                username=uname,
                defaults={"email": email, "first_name": nom, "last_name": ape},
            )
            if created:
                user.set_password("DemoPortugues2026!")
                user.save()
            user.groups.add(grupo_al)
            alumno, _ = Alumno.objects.get_or_create(
                identificacion=ident,
                defaults={
                    "user": user,
                    "nombres": nom,
                    "apellidos": ape,
                    "correo": email,
                    "telefono": "+593 99 111 2233",
                    "direccion": "Quito, Ecuador",
                    "curso": cursos[c_cod],
                    "docente": docentes[d_uname],
                },
            )
            cobro, c_created = Cobro.objects.get_or_create(
                alumno=alumno,
                concepto="MENSUALIDAD",
                mes=mes_actual,
                defaults={
                    "curso": alumno.curso,
                    "descripcion": f"Mensualidad {alumno.curso.nombre} · {mes_actual}",
                    "monto": alumno.cuota_mensual,
                    "fecha_vencimiento": hoy + timedelta(days=5),
                },
            )
            if c_created and uname == "ana.silva":
                pago = PagoAlumno.objects.create(
                    cobro=cobro,
                    fecha_pago=hoy,
                    monto=cobro.monto,
                    metodo="TRANSFERENCIA",
                    referencia="TRF-00192",
                )
                Factura.objects.create(
                    numero=academia.siguiente_numero_factura(),
                    alumno=alumno,
                    cobro=cobro,
                    pago=pago,
                    fecha_emision=hoy,
                    razon_social=alumno.nombre_completo,
                    identificacion_fiscal=alumno.identificacion,
                    correo_facturacion=alumno.correo,
                    direccion_facturacion=alumno.direccion,
                    concepto=cobro.descripcion,
                    subtotal=pago.monto,
                    porcentaje_iva=Decimal("0.00"),
                    iva=Decimal("0.00"),
                    total=pago.monto,
                )

            ClaseRegistro.objects.get_or_create(
                alumno=alumno,
                fecha=hoy,
                tema="Apresentações e fonética nasal (ão, õe)",
                defaults={
                    "docente": alumno.docente,
                    "curso": alumno.curso,
                    "asistencia": "PRESENTE",
                    "desempeno": 5,
                    "tarea": "Grabar audio de 1 minuto presentándose en portugués.",
                },
            )
            _generar_agenda_alumno(alumno, semanas=2)

        NominaDocente.objects.get_or_create(
            docente=docentes["profe.fernanda"],
            mes=mes_actual,
            defaults={
                "salario_base": Decimal("750.00"),
                "estado": "PAGADO",
                "fecha_pago": hoy,
                "comprobante": "NOM-2026-001",
            },
        )
        GastoAcademia.objects.get_or_create(
            fecha=hoy,
            categoria="PLATAFORMA",
            concepto="Suscripción Zoom Pro aulas virtuales",
            defaults={"monto": Decimal("18.99"), "comprobante": "ZM-8841"},
        )

        self.stdout.write(
            self.style.SUCCESS(
                "Datos de prueba cargados. Admin: admin / AdminPortugues2026! | "
                "Docente: profe.fernanda / DemoPortugues2026! | "
                "Alumno: ana.silva / DemoPortugues2026!"
            )
        )
