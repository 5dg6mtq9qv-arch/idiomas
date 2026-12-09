from django.contrib import admin

from .models import (
    Academia,
    AgendaDocente,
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

admin.site.register(Academia)
admin.site.register(AgendaDocente)
admin.site.register(Curso)
admin.site.register(Docente)
admin.site.register(Alumno)
admin.site.register(Cobro)
admin.site.register(PagoAlumno)
admin.site.register(Factura)
admin.site.register(GastoAcademia)
admin.site.register(NominaDocente)
admin.site.register(ClaseRegistro)
