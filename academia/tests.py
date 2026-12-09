from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from academia.models import (
    Academia,
    AgendaDocente,
    Alumno,
    Cobro,
    Curso,
    Docente,
    Factura,
    GastoAcademia,
    NominaDocente,
)
from academia.roles import GRUPO_ADMIN


class AcademiaPlataformaTests(TestCase):
    def setUp(self):
        self.academia = Academia.objects.create(nombre="Jeito Brasileiro", iva_porcentaje=Decimal("0.00"))
        self.curso = Curso.objects.create(
            codigo="PT-A1",
            nombre="Português A1",
            nivel="A1",
            precio_mensual=Decimal("65.00"),
            precio_matricula=Decimal("15.00"),
        )
        self.admin = User.objects.create_superuser("admin_test", "a@test.com", "pass12345")
        grupo_admin, _ = Group.objects.get_or_create(name=GRUPO_ADMIN)
        self.admin.groups.add(grupo_admin)

    def test_landing_publica_muestra_cursos_y_precios(self):
        resp = self.client.get(reverse("inicio"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Jeito Brasileiro")
        self.assertContains(resp, "$6 por hora")

        resp_cursos = self.client.get(reverse("cursos_publicos"))
        self.assertEqual(resp_cursos.status_code, 200)
        self.assertContains(resp_cursos, "Português A1")
        self.assertContains(resp_cursos, "6,00")

        self.assertEqual(self.client.get(reverse("como_funciona")).status_code, 200)
        self.assertEqual(self.client.get(reverse("sobre_nosotros")).status_code, 200)

    def test_registro_publico_alumno_crea_cuenta_cobros_y_agenda_docente(self):
        docente = Docente.objects.create(
            nombres="Fernanda",
            apellidos="Oliveira",
            identificacion="1755667788",
            correo="fernanda@test.com",
        )
        resp = self.client.post(
            reverse("registro"),
            {
                "nombres": "Maria",
                "apellidos": "Pereira",
                "correo": "maria@test.com",
                "telefono": "0991234567",
                "horas_semanales": 2,
                "horario_preferido": "Tardes a acordar",
                "username": "maria.pereira",
                "password": "ClaveSegura123",
                "password_confirm": "ClaveSegura123",
            },
        )
        self.assertRedirects(resp, reverse("portal_alumno"))
        alumno = Alumno.objects.get(correo="maria@test.com")
        self.assertIsNone(alumno.curso)  # El docente evalúa y asigna el nivel
        self.assertEqual(alumno.docente, docente)
        self.assertEqual(alumno.cobros.count(), 1)
        self.assertGreaterEqual(AgendaDocente.objects.filter(docente=docente, alumno=alumno).count(), 4)

    def test_generar_mes_y_pago_con_factura_pdf(self):
        alumno = Alumno.objects.create(
            nombres="João",
            apellidos="Souza",
            identificacion="1711223344",
            correo="joao@test.com",
            curso=self.curso,
        )
        self.client.force_login(self.admin)
        mes = timezone.localdate().strftime("%Y-%m")

        self.client.post(
            reverse("pagos"),
            {"accion": "generar_mes", "mes_generar": mes},
        )
        # Idempotente: segunda llamada no duplica
        self.client.post(
            reverse("pagos"),
            {"accion": "generar_mes", "mes_generar": mes},
        )
        self.assertEqual(Cobro.objects.filter(alumno=alumno, mes=mes).count(), 1)
        cobro = Cobro.objects.get(alumno=alumno, mes=mes)

        self.client.post(
            reverse("pagos"),
            {
                "accion": "registrar_pago",
                "pago-cobro": cobro.pk,
                "pago-fecha_pago": timezone.localdate().isoformat(),
                "pago-monto": "65.00",
                "pago-metodo": "TRANSFERENCIA",
                "pago-emitir_factura": "on",
            },
        )
        cobro.refresh_from_db()
        self.assertEqual(cobro.estado, "PAGADO")
        self.assertEqual(Factura.objects.filter(alumno=alumno).count(), 1)
        factura = Factura.objects.get(alumno=alumno)

        pdf_resp = self.client.get(reverse("descargar_factura_pdf", args=[factura.pk]))
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertTrue(b"".join(pdf_resp.streaming_content).startswith(b"%PDF"))

    def test_nomina_pagada_sincroniza_gasto(self):
        doc = Docente.objects.create(
            nombres="Lucas",
            apellidos="Lima",
            identificacion="1788776655",
            correo="lucas@test.com",
            modalidad_pago="MENSUAL",
            salario_base=Decimal("500.00"),
        )
        nom = NominaDocente.objects.create(
            docente=doc,
            mes="2026-12",
            salario_base=Decimal("500.00"),
            bonos=Decimal("50.00"),
            estado="PAGADO",
        )
        self.assertEqual(nom.total_pagar, Decimal("550.00"))
        self.assertIsNotNone(nom.gasto_asociado)
        self.assertEqual(GastoAcademia.objects.filter(categoria="NOMINA").count(), 1)

    def test_crear_docente_rapido_solo_usuario_y_contrasenia(self):
        self.client.force_login(self.admin)
        resp = self.client.post(
            reverse("docentes"),
            {
                "username": "profe.nuevo",
                "password": "clave123",
            },
        )
        self.assertRedirects(resp, reverse("docentes"))
        doc = Docente.objects.get(user__username="profe.nuevo")
        self.assertEqual(doc.nombres, "profe.nuevo")
