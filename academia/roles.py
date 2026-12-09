from django.contrib.auth.models import Group, Permission
from django.db.models.signals import post_migrate
from django.dispatch import receiver

GRUPO_ADMIN = "Administradora"
GRUPO_DOCENTE = "Docente"
GRUPO_ALUMNO = "Alumno"


def configurar_roles():
    administradora, _ = Group.objects.get_or_create(name=GRUPO_ADMIN)
    docente, _ = Group.objects.get_or_create(name=GRUPO_DOCENTE)
    alumno, _ = Group.objects.get_or_create(name=GRUPO_ALUMNO)

    administradora.permissions.set(Permission.objects.all())

    permisos_docente = Permission.objects.filter(
        content_type__app_label="academia",
        codename__in=(
            "view_alumno",
            "view_curso",
            "view_claseregistro",
            "add_claseregistro",
            "change_claseregistro",
        ),
    )
    docente.permissions.set(permisos_docente)

    permisos_alumno = Permission.objects.filter(
        content_type__app_label="academia",
        codename__in=("view_curso", "view_cobro", "view_factura"),
    )
    alumno.permissions.set(permisos_alumno)


@receiver(post_migrate)
def crear_roles(sender, **kwargs):
    if sender.label == "academia":
        configurar_roles()


def es_administradora(user):
    return user.is_authenticated and (
        user.is_superuser or user.groups.filter(name=GRUPO_ADMIN).exists()
    )


def es_docente(user):
    return user.is_authenticated and (
        hasattr(user, "perfil_docente") or user.groups.filter(name=GRUPO_DOCENTE).exists()
    )


def es_alumno(user):
    return user.is_authenticated and (
        hasattr(user, "perfil_alumno") or user.groups.filter(name=GRUPO_ALUMNO).exists()
    )
