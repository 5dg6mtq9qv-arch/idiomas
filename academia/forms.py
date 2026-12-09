from decimal import Decimal

from django import forms
from django.contrib.auth.models import Group, User
from django.core.exceptions import ValidationError
from django.db.models import Count

from .models import (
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
from .roles import GRUPO_ALUMNO, GRUPO_DOCENTE


def aplicar_estilos(form):
    for field in form.fields.values():
        widget = field.widget
        if isinstance(widget, forms.CheckboxInput):
            widget.attrs.setdefault("class", "campo-check")
        else:
            existing = widget.attrs.get("class", "")
            widget.attrs["class"] = f"{existing} campo".strip()


class RegistroAlumnoForm(forms.Form):
    nombres = forms.CharField(max_length=100, label="Nombres")
    apellidos = forms.CharField(max_length=100, label="Apellidos")
    correo = forms.EmailField(label="Correo electrónico")
    telefono = forms.CharField(max_length=30, label="Teléfono / WhatsApp")
    horas_semanales = forms.IntegerField(
        min_value=1,
        max_value=12,
        initial=2,
        label="Horas por semana ($6.00/h en línea)",
    )
    horario_preferido = forms.CharField(
        max_length=160,
        required=False,
        initial="Horario a acordar",
        label="Disponibilidad / horario preferido",
        widget=forms.TextInput(attrs={"placeholder": "Ej. Lun y Mié 19:00 o tardes a acordar"}),
    )
    username = forms.CharField(max_length=150, label="Usuario para ingresar")
    password = forms.CharField(widget=forms.PasswordInput, min_length=6, label="Contraseña")
    password_confirm = forms.CharField(
        widget=forms.PasswordInput,
        min_length=6,
        label="Confirmar contraseña",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        aplicar_estilos(self)

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError("Ese nombre de usuario ya está en uso.")
        return username

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get("password")
        p2 = cleaned.get("password_confirm")
        if p1 and p2 and p1 != p2:
            self.add_error("password_confirm", "Las contraseñas no coinciden.")
        return cleaned

    def save(self):
        data = self.cleaned_data
        user = User.objects.create_user(
            username=data["username"],
            email=data["correo"],
            password=data["password"],
            first_name=data["nombres"],
            last_name=data["apellidos"],
        )
        grupo, _ = Group.objects.get_or_create(name=GRUPO_ALUMNO)
        user.groups.add(grupo)

        docente_asignado = (
            Docente.objects.filter(activo=True)
            .annotate(num_alumnos=Count("alumnos"))
            .order_by("num_alumnos", "id")
            .first()
        )
        alumno = Alumno.objects.create(
            user=user,
            nombres=data["nombres"],
            apellidos=data["apellidos"],
            correo=data["correo"],
            telefono=data.get("telefono", ""),
            curso=None,
            docente=docente_asignado,
            horas_semanales=data.get("horas_semanales") or 2,
            horario_preferido=(data.get("horario_preferido") or "").strip() or "Horario a acordar",
            estado="ACTIVO",
        )
        return user, alumno


class CursoForm(forms.ModelForm):
    class Meta:
        model = Curso
        fields = [
            "codigo",
            "nombre",
            "nivel",
            "modalidad",
            "duracion_semanas",
            "horas_semana",
            "horario_referencia",
            "precio_hora",
            "precio_mensual",
            "precio_matricula",
            "descripcion",
            "destacado",
            "activo",
        ]
        widgets = {"descripcion": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        aplicar_estilos(self)


class AlumnoForm(forms.ModelForm):
    crear_usuario = forms.BooleanField(
        required=False,
        initial=False,
        label="Crear acceso al portal del alumno",
    )
    username = forms.CharField(max_length=150, required=False, label="Usuario")
    password = forms.CharField(
        widget=forms.PasswordInput,
        required=False,
        label="Contraseña temporal",
    )

    class Meta:
        model = Alumno
        fields = [
            "nombres",
            "apellidos",
            "identificacion",
            "correo",
            "telefono",
            "direccion",
            "curso",
            "docente",
            "horas_semanales",
            "horario_preferido",
            "tarifa_mensual_personalizada",
            "dia_vencimiento",
            "estado",
            "observaciones",
        ]
        widgets = {"observaciones": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["curso"].queryset = Curso.objects.filter(activo=True)
        self.fields["docente"].queryset = Docente.objects.filter(activo=True)
        if self.instance and self.instance.pk and self.instance.user:
            self.fields["crear_usuario"].widget = forms.HiddenInput()
            self.fields["username"].initial = self.instance.user.username
        aplicar_estilos(self)

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("crear_usuario") and not (self.instance and self.instance.user):
            username = (cleaned.get("username") or "").strip()
            password = cleaned.get("password") or ""
            if not username:
                self.add_error("username", "Ingresa un nombre de usuario.")
            elif User.objects.filter(username__iexact=username).exists():
                self.add_error("username", "Ese usuario ya existe.")
            if len(password) < 6:
                self.add_error("password", "La contraseña debe tener al menos 6 caracteres.")
        return cleaned

    def save(self, commit=True):
        alumno = super().save(commit=False)
        if self.cleaned_data.get("crear_usuario") and not alumno.user:
            user = User.objects.create_user(
                username=self.cleaned_data["username"].strip(),
                email=alumno.correo,
                password=self.cleaned_data["password"],
                first_name=alumno.nombres,
                last_name=alumno.apellidos,
            )
            grupo, _ = Group.objects.get_or_create(name=GRUPO_ALUMNO)
            user.groups.add(grupo)
            alumno.user = user
        if commit:
            alumno.save()
        return alumno


class DocenteRapidoForm(forms.Form):
    nombres = forms.CharField(
        max_length=100,
        required=False,
        label="Nombre del docente (opcional)",
        widget=forms.TextInput(attrs={"placeholder": "Si se deja vacío usa el usuario"}),
    )
    username = forms.CharField(max_length=150, label="Usuario de acceso")
    password = forms.CharField(
        widget=forms.PasswordInput,
        min_length=4,
        label="Contraseña",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        aplicar_estilos(self)

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError("Ese nombre de usuario ya está en uso.")
        return username

    def save(self):
        username = self.cleaned_data["username"].strip()
        nombre = (self.cleaned_data.get("nombres") or "").strip() or username
        user = User.objects.create_user(
            username=username,
            password=self.cleaned_data["password"],
            first_name=nombre,
        )
        grupo, _ = Group.objects.get_or_create(name=GRUPO_DOCENTE)
        user.groups.add(grupo)
        return Docente.objects.create(user=user, nombres=nombre)


class DocenteForm(forms.ModelForm):
    username = forms.CharField(max_length=150, required=False, label="Usuario de acceso")
    password = forms.CharField(
        widget=forms.PasswordInput,
        required=False,
        label="Contraseña (dejar vacío para mantener)",
    )

    class Meta:
        model = Docente
        fields = [
            "nombres",
            "apellidos",
            "identificacion",
            "correo",
            "telefono",
            "especialidad",
            "nivel_certificado",
            "modalidad_pago",
            "salario_base",
            "tarifa_hora",
            "activo",
            "biografia",
        ]
        widgets = {"biografia": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.user:
            self.fields["username"].initial = self.instance.user.username
        aplicar_estilos(self)

    def clean(self):
        cleaned = super().clean()
        username = (cleaned.get("username") or "").strip()
        password = cleaned.get("password") or ""
        current_user = self.instance.user if self.instance and self.instance.pk else None

        if username:
            qs = User.objects.filter(username__iexact=username)
            if current_user:
                qs = qs.exclude(pk=current_user.pk)
            if qs.exists():
                self.add_error("username", "Ese nombre de usuario ya está en uso.")
            if not current_user and len(password) < 4:
                self.add_error("password", "Define una contraseña de al menos 4 caracteres.")
        return cleaned

    def save(self, commit=True):
        docente = super().save(commit=False)
        username = (self.cleaned_data.get("username") or "").strip()
        password = self.cleaned_data.get("password") or ""
        if username:
            if docente.user:
                user = docente.user
                user.username = username
                user.email = docente.correo
                user.first_name = docente.nombres
                user.last_name = docente.apellidos
                if password:
                    user.set_password(password)
                user.save()
            else:
                user = User.objects.create_user(
                    username=username,
                    email=docente.correo,
                    password=password,
                    first_name=docente.nombres,
                    last_name=docente.apellidos,
                )
                grupo, _ = Group.objects.get_or_create(name=GRUPO_DOCENTE)
                user.groups.add(grupo)
                docente.user = user
        if commit:
            docente.save()
        return docente


class CobroForm(forms.ModelForm):
    class Meta:
        model = Cobro
        fields = [
            "alumno",
            "curso",
            "concepto",
            "mes",
            "descripcion",
            "monto",
            "descuento",
            "fecha_vencimiento",
        ]
        widgets = {"fecha_vencimiento": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["alumno"].queryset = Alumno.objects.filter(estado="ACTIVO")
        aplicar_estilos(self)


class PagoAlumnoForm(forms.ModelForm):
    emitir_factura = forms.BooleanField(
        required=False,
        initial=True,
        label="Emitir factura automáticamente por este pago",
    )

    class Meta:
        model = PagoAlumno
        fields = ["cobro", "fecha_pago", "monto", "metodo", "referencia", "observacion"]
        widgets = {"fecha_pago": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["cobro"].queryset = Cobro.objects.exclude(estado__in=["PAGADO", "ANULADO"])
        aplicar_estilos(self)

    def clean_monto(self):
        monto = self.cleaned_data.get("monto") or Decimal("0.00")
        if monto <= 0:
            raise ValidationError("El monto debe ser mayor a cero.")
        return monto


class FacturaForm(forms.ModelForm):
    class Meta:
        model = Factura
        fields = [
            "alumno",
            "fecha_emision",
            "razon_social",
            "identificacion_fiscal",
            "correo_facturacion",
            "direccion_facturacion",
            "concepto",
            "subtotal",
            "porcentaje_iva",
            "observaciones",
        ]
        widgets = {
            "fecha_emision": forms.DateInput(attrs={"type": "date"}),
            "observaciones": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        aplicar_estilos(self)


class NominaDocenteForm(forms.ModelForm):
    class Meta:
        model = NominaDocente
        fields = [
            "docente",
            "mes",
            "horas_dictadas",
            "salario_base",
            "bonos",
            "descuentos",
            "estado",
            "fecha_pago",
            "metodo_pago",
            "comprobante",
        ]
        widgets = {"fecha_pago": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        aplicar_estilos(self)


class GastoAcademiaForm(forms.ModelForm):
    class Meta:
        model = GastoAcademia
        fields = ["fecha", "categoria", "concepto", "monto", "comprobante", "observacion"]
        widgets = {
            "fecha": forms.DateInput(attrs={"type": "date"}),
            "observacion": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        aplicar_estilos(self)


class ClaseRegistroForm(forms.ModelForm):
    class Meta:
        model = ClaseRegistro
        fields = [
            "alumno",
            "docente",
            "curso",
            "fecha",
            "tema",
            "asistencia",
            "desempeno",
            "tarea",
            "observaciones",
        ]
        widgets = {
            "fecha": forms.DateInput(attrs={"type": "date"}),
            "observaciones": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, docente_limitado=None, **kwargs):
        super().__init__(*args, **kwargs)
        if docente_limitado:
            self.fields["alumno"].queryset = Alumno.objects.filter(
                docente=docente_limitado, estado="ACTIVO"
            )
            self.fields["docente"].queryset = Docente.objects.filter(pk=docente_limitado.pk)
            self.fields["docente"].initial = docente_limitado
        else:
            self.fields["alumno"].queryset = Alumno.objects.filter(estado="ACTIVO")
            self.fields["docente"].queryset = Docente.objects.filter(activo=True)
        aplicar_estilos(self)


class AgendaDocenteForm(forms.ModelForm):
    class Meta:
        model = AgendaDocente
        fields = [
            "docente",
            "alumno",
            "curso",
            "fecha",
            "hora_inicio",
            "hora_fin",
            "modalidad",
            "enlace_clase",
            "estado",
            "notas",
        ]
        widgets = {
            "fecha": forms.DateInput(attrs={"type": "date"}),
            "hora_inicio": forms.TimeInput(attrs={"type": "time"}),
            "hora_fin": forms.TimeInput(attrs={"type": "time"}),
        }

    def __init__(self, *args, docente_limitado=None, **kwargs):
        super().__init__(*args, **kwargs)
        if docente_limitado:
            self.fields["docente"].queryset = Docente.objects.filter(pk=docente_limitado.pk)
            self.fields["docente"].initial = docente_limitado
            self.fields["alumno"].queryset = Alumno.objects.filter(
                docente=docente_limitado, estado="ACTIVO"
            )
        else:
            self.fields["docente"].queryset = Docente.objects.filter(activo=True)
            self.fields["alumno"].queryset = Alumno.objects.filter(estado="ACTIVO")
        aplicar_estilos(self)
