from django.urls import path

from . import views

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("como-funciona/", views.como_funciona, name="como_funciona"),
    path("cursos/", views.cursos_publicos, name="cursos_publicos"),
    path("sobre-nosotros/", views.sobre_nosotros, name="sobre_nosotros"),
    path("registro/", views.registro, name="registro"),
    path("ingresar/", views.redireccion_rol, name="redireccion_rol"),
    path("panel/", views.panel, name="panel"),
    path("precios/", views.precios, name="precios"),
    path("precios/<int:pk>/editar/", views.editar_curso, name="editar_curso"),
    path("alumnos/", views.alumnos, name="alumnos"),
    path("alumnos/<int:pk>/", views.detalle_alumno, name="detalle_alumno"),
    path("alumnos/<int:pk>/editar/", views.editar_alumno, name="editar_alumno"),
    path("docentes/", views.docentes, name="docentes"),
    path("docentes/<int:pk>/editar/", views.editar_docente, name="editar_docente"),
    path("pagos/", views.pagos, name="pagos"),
    path("pagos/nomina/<int:pk>/editar/", views.editar_nomina, name="editar_nomina"),
    path("facturas/", views.facturas, name="facturas"),
    path("facturas/<int:pk>/pdf/", views.descargar_factura_pdf, name="descargar_factura_pdf"),
    path("facturas/<int:pk>/anular/", views.anular_factura, name="anular_factura"),
    path("finanzas/", views.finanzas, name="finanzas"),
    path("clases/", views.clases, name="clases"),
    path("agenda/", views.agenda, name="agenda"),
    path("agenda/<int:pk>/estado/", views.cambiar_estado_agenda, name="cambiar_estado_agenda"),
    path("docente/", views.portal_docente, name="portal_docente"),
    path("mi-portal/", views.portal_alumno, name="portal_alumno"),
]
