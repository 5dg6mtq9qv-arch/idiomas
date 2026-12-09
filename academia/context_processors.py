from .models import Academia
from .roles import es_administradora, es_alumno, es_docente


def academia_context(request):
    return {
        "academia": Academia.objects.first(),
        "es_administradora": es_administradora(request.user),
        "es_docente": es_docente(request.user),
        "es_alumno": es_alumno(request.user),
    }
