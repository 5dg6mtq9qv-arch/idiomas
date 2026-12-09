from datetime import date, time, timedelta
from decimal import Decimal, ROUND_HALF_UP
from functools import wraps

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q, Sum
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import (
    AgendaDocenteForm,
    AlumnoForm,
    ClaseRegistroForm,
    CobroForm,
    CursoForm,
    DocenteForm,
    DocenteRapidoForm,
    FacturaForm,
    GastoAcademiaForm,
    NominaDocenteForm,
    PagoAlumnoForm,
    RegistroAlumnoForm,
)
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
from .pdf_documents import generar_factura_pdf
from .roles import es_administradora, es_alumno, es_docente


def admin_required(view_func):
    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not es_administradora(request.user):
            raise PermissionDenied("Acceso restringido a administración.")
        return view_func(request, *args, **kwargs)

    return _wrapped


def docente_o_admin_required(view_func):
    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not (es_administradora(request.user) or es_docente(request.user)):
            raise PermissionDenied("Acceso restringido a docentes o administración.")
        return view_func(request, *args, **kwargs)

    return _wrapped


def _get_academia():
    academia = Academia.objects.first()
    if not academia:
        academia = Academia.objects.create()
    return academia


def _crear_factura_calculada(
    *,
    alumno,
    concepto,
    total_con_iva=None,
    subtotal=None,
    porcentaje_iva=None,
    fecha_emision=None,
    razon_social=None,
    identificacion_fiscal=None,
    correo_facturacion=None,
    direccion_facturacion=None,
    cobro=None,
    pago=None,
    observaciones="",
):
    academia = _get_academia()
    pct = Decimal(porcentaje_iva if porcentaje_iva is not None else academia.iva_porcentaje)
    factor = Decimal("1.00") + (pct / Decimal("100.00"))

    if subtotal is not None:
        sub = Decimal(subtotal).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        iva = (sub * (pct / Decimal("100.00"))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        tot = (sub + iva).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    else:
        tot = Decimal(total_con_iva or "0.00").quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        sub = (tot / factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) if factor > 0 else tot
        iva = (tot - sub).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    return Factura.objects.create(
        numero=academia.siguiente_numero_factura(),
        alumno=alumno,
        cobro=cobro,
        pago=pago,
        fecha_emision=fecha_emision or timezone.localdate(),
        razon_social=razon_social or alumno.nombre_completo,
        identificacion_fiscal=identificacion_fiscal or alumno.identificacion or "9999999999",
        correo_facturacion=correo_facturacion if correo_facturacion is not None else alumno.correo,
        direccion_facturacion=(
            direccion_facturacion if direccion_facturacion is not None else alumno.direccion
        ),
        concepto=concepto,
        subtotal=sub,
        porcentaje_iva=pct,
        iva=iva,
        total=tot,
        observaciones=observaciones,
    )


def _generar_agenda_alumno(alumno, semanas=4):
    """Genera sesiones iniciales en la agenda del docente asignado sin chocar con otros bloques."""
    docente = alumno.docente
    if not docente:
        docente = (
            Docente.objects.filter(activo=True)
            .annotate(num_alumnos=Count("alumnos"))
            .order_by("num_alumnos", "id")
            .first()
        )
        if not docente:
            return 0
        alumno.docente = docente
        alumno.save(update_fields=["docente"])

    hoy = timezone.localdate()
    if AgendaDocente.objects.filter(alumno=alumno, docente=docente, fecha__gte=hoy).exists():
        return 0

    sesiones_por_semana = max(1, min(int(alumno.horas_semanales or 2), 5))
    dias_patron = [0, 2, 4, 1, 3][:sesiones_por_semana]  # Lun, Mié, Vie, Mar, Jue
    horas_candidatas = [19, 18, 20, 17, 16, 10, 11, 15, 9]
    creadas = 0

    # Primer lunes próximo (o mañana si coincide)
    inicio_semana = hoy + timedelta(days=1)
    for sem in range(semanas):
        base = inicio_semana + timedelta(weeks=sem)
        for offset_dia in dias_patron:
            fecha_sesion = base + timedelta(days=offset_dia)
            # Evitar sábado/domingo por defecto salvo ajuste manual
            if fecha_sesion.weekday() >= 5:
                fecha_sesion += timedelta(days=(7 - fecha_sesion.weekday()))
            ocupadas = set(
                AgendaDocente.objects.filter(docente=docente, fecha=fecha_sesion)
                .exclude(estado="CANCELADA")
                .values_list("hora_inicio", flat=True)
            )
            hora_elegida = None
            for h in horas_candidatas:
                t = time(h, 0)
                if t not in ocupadas:
                    hora_elegida = t
                    break
            if hora_elegida is None:
                continue
            AgendaDocente.objects.create(
                docente=docente,
                alumno=alumno,
                curso=alumno.curso,
                fecha=fecha_sesion,
                hora_inicio=hora_elegida,
                hora_fin=time((hora_elegida.hour + 1) % 24, 0),
                modalidad="ONLINE",
                estado="PROGRAMADA",
                notas=f"Horario a acordar · Preferencia: {alumno.horario_preferido}",
            )
            creadas += 1
    return creadas


def inicio(request):
    return render(request, "academia/inicio.html")


def como_funciona(request):
    return render(request, "academia/como_funciona.html")


def cursos_publicos(request):
    cursos = Curso.objects.filter(activo=True)
    return render(request, "academia/cursos_publicos.html", {"cursos": cursos})


def sobre_nosotros(request):
    return render(request, "academia/sobre_nosotros.html")


def registro(request):
    if request.user.is_authenticated:
        return redirect("redireccion_rol")

    form = RegistroAlumnoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user, alumno = form.save()
        hoy = timezone.localdate()
        mes_actual = hoy.strftime("%Y-%m")
        if alumno.cuota_mensual > 0:
            Cobro.objects.create(
                alumno=alumno,
                curso=alumno.curso,
                concepto="MENSUALIDAD",
                mes=mes_actual,
                descripcion=f"Clases en línea ({alumno.horas_semanales}h/sem · $6/h) · {mes_actual}",
                monto=alumno.cuota_mensual,
                fecha_vencimiento=hoy.replace(day=min(alumno.dia_vencimiento, 28)),
            )
        _generar_agenda_alumno(alumno)
        login(request, user)
        messages.success(
            request,
            f"Bem-vindo(a), {alumno.nombres}! Tu cuenta y agenda inicial fueron creadas; tu docente evaluará tu nivel en la primera clase.",
        )
        return redirect("portal_alumno")

    return render(request, "academia/registro.html", {"form": form})


@login_required
def redireccion_rol(request):
    if es_administradora(request.user):
        return redirect("panel")
    if es_docente(request.user):
        return redirect("portal_docente")
    if es_alumno(request.user):
        return redirect("portal_alumno")
    return redirect("inicio")


@admin_required
def panel(request):
    hoy = timezone.localdate()
    mes_actual = hoy.strftime("%Y-%m")

    alumnos_activos = Alumno.objects.filter(estado="ACTIVO").count()
    docentes_activos = Docente.objects.filter(activo=True).count()
    cursos_activos = Curso.objects.filter(activo=True).count()

    ingresos_mes = (
        PagoAlumno.objects.filter(
            fecha_pago__year=hoy.year,
            fecha_pago__month=hoy.month,
        ).aggregate(total=Sum("monto"))["total"]
        or Decimal("0.00")
    )
    gastos_mes = (
        GastoAcademia.objects.filter(
            fecha__year=hoy.year,
            fecha__month=hoy.month,
        ).aggregate(total=Sum("monto"))["total"]
        or Decimal("0.00")
    )
    cobros_pendientes = [
        c for c in Cobro.objects.exclude(estado__in=["PAGADO", "ANULADO"]).select_related("alumno")
    ]
    total_por_cobrar = sum((c.saldo for c in cobros_pendientes), Decimal("0.00"))

    return render(
        request,
        "academia/panel.html",
        {
            "mes_actual": mes_actual,
            "alumnos_activos": alumnos_activos,
            "docentes_activos": docentes_activos,
            "cursos_activos": cursos_activos,
            "ingresos_mes": ingresos_mes,
            "gastos_mes": gastos_mes,
            "balance_mes": ingresos_mes - gastos_mes,
            "total_por_cobrar": total_por_cobrar,
            "cobros_pendientes": cobros_pendientes[:6],
            "ultimos_pagos": PagoAlumno.objects.select_related("cobro__alumno")[:6],
            "ultimas_facturas": Factura.objects.select_related("alumno")[:5],
            "ultimos_alumnos": Alumno.objects.select_related("curso", "docente")[:6],
        },
    )


@admin_required
def precios(request):
    form = CursoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        curso = form.save()
        messages.success(request, f"Curso '{curso.nombre}' guardado correctamente.")
        return redirect("precios")

    cursos = Curso.objects.all()
    return render(request, "academia/precios.html", {"cursos": cursos, "form": form})


@admin_required
def editar_curso(request, pk):
    curso = get_object_or_404(Curso, pk=pk)
    form = CursoForm(request.POST or None, instance=curso)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Precio y datos de '{curso.nombre}' actualizados.")
        return redirect("precios")
    return render(
        request,
        "academia/editar_registro.html",
        {"form": form, "titulo": f"Editar curso · {curso.nombre}", "volver_url": "precios"},
    )


@admin_required
def alumnos(request):
    q = (request.GET.get("q") or "").strip()
    estado = (request.GET.get("estado") or "").strip()

    form = AlumnoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        alumno = form.save()
        messages.success(request, f"Alumno {alumno.nombre_completo} registrado.")
        return redirect("alumnos")

    lista = Alumno.objects.select_related("curso", "docente")
    if q:
        lista = lista.filter(
            Q(nombres__icontains=q)
            | Q(apellidos__icontains=q)
            | Q(identificacion__icontains=q)
            | Q(correo__icontains=q)
        )
    if estado:
        lista = lista.filter(estado=estado)

    return render(
        request,
        "academia/alumnos.html",
        {"alumnos": lista, "form": form, "q": q, "estado": estado},
    )


@admin_required
def detalle_alumno(request, pk):
    alumno = get_object_or_404(Alumno.objects.select_related("curso", "docente"), pk=pk)
    cobros = alumno.cobros.prefetch_related("pagos").all()
    facturas = alumno.facturas.all()
    clases = alumno.clases.select_related("docente", "curso")[:15]
    saldo_total = sum((c.saldo for c in cobros if c.estado != "ANULADO"), Decimal("0.00"))
    return render(
        request,
        "academia/detalle_alumno.html",
        {
            "alumno": alumno,
            "cobros": cobros,
            "facturas": facturas,
            "clases": clases,
            "saldo_total": saldo_total,
        },
    )


@admin_required
def editar_alumno(request, pk):
    alumno = get_object_or_404(Alumno, pk=pk)
    form = AlumnoForm(request.POST or None, instance=alumno)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Ficha de {alumno.nombre_completo} actualizada.")
        return redirect("detalle_alumno", pk=alumno.pk)
    return render(
        request,
        "academia/editar_registro.html",
        {
            "form": form,
            "titulo": f"Editar alumno · {alumno.nombre_completo}",
            "volver_url": "alumnos",
        },
    )


@admin_required
def docentes(request):
    form = DocenteRapidoForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            docente = form.save()
            messages.success(
                request,
                f"Docente {docente.nombre_completo} creado. Puedes completar su ficha cuando quieras.",
            )
            return redirect("docentes")
        detalle = "; ".join(
            f"{campo}: {', '.join(errs)}" for campo, errs in form.errors.items()
        )
        messages.error(request, f"No se pudo crear el docente ({detalle}).")

    lista = Docente.objects.prefetch_related("alumnos").all()
    return render(request, "academia/docentes.html", {"docentes": lista, "form": form})


@admin_required
def editar_docente(request, pk):
    docente = get_object_or_404(Docente, pk=pk)
    form = DocenteForm(request.POST or None, instance=docente)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Docente {docente.nombre_completo} actualizado.")
        return redirect("docentes")
    return render(
        request,
        "academia/editar_registro.html",
        {
            "form": form,
            "titulo": f"Editar docente · {docente.nombre_completo}",
            "volver_url": "docentes",
        },
    )


@admin_required
def pagos(request):
    hoy = timezone.localdate()
    mes = (request.GET.get("mes") or hoy.strftime("%Y-%m")).strip()
    estado = (request.GET.get("estado") or "").strip()
    q = (request.GET.get("q") or "").strip()

    cobro_form = CobroForm(request.POST or None, prefix="cobro")
    pago_form = PagoAlumnoForm(request.POST or None, prefix="pago")
    nomina_form = NominaDocenteForm(request.POST or None, prefix="nomina")

    if request.method == "POST":
        accion = request.POST.get("accion")

        if accion == "generar_mes":
            mes_gen = request.POST.get("mes_generar") or mes
            creados = 0
            try:
                anio_i, mes_i = [int(x) for x in mes_gen.split("-")]
            except ValueError:
                anio_i, mes_i = hoy.year, hoy.month
            for al in Alumno.objects.filter(estado="ACTIVO").select_related("curso"):
                monto = al.cuota_mensual
                if monto <= 0:
                    continue
                existe = Cobro.objects.filter(
                    alumno=al, concepto="MENSUALIDAD", mes=mes_gen
                ).exists()
                if not existe:
                    Cobro.objects.create(
                        alumno=al,
                        curso=al.curso,
                        concepto="MENSUALIDAD",
                        mes=mes_gen,
                        descripcion=f"Mensualidad {al.curso.nombre if al.curso else 'Portugués'} · {mes_gen}",
                        monto=monto,
                        fecha_vencimiento=date(anio_i, mes_i, min(al.dia_vencimiento, 28)),
                    )
                    creados += 1
            messages.success(request, f"Se generaron {creados} cobros mensuales para {mes_gen}.")
            return redirect(f"{request.path}?mes={mes_gen}")

        if accion == "generar_nomina":
            mes_nom = request.POST.get("mes_nomina") or mes
            creados = 0
            for doc in Docente.objects.filter(activo=True):
                _, created = NominaDocente.objects.get_or_create(
                    docente=doc,
                    mes=mes_nom,
                    defaults={"salario_base": doc.salario_base, "estado": "PENDIENTE"},
                )
                if created:
                    creados += 1
            messages.success(request, f"Se generaron {creados} registros de nómina para {mes_nom}.")
            return redirect(f"{request.path}?mes={mes_nom}#nomina")

        if accion == "nuevo_cobro" and cobro_form.is_valid():
            cobro = cobro_form.save()
            messages.success(request, f"Cobro creado para {cobro.alumno.nombre_completo}.")
            return redirect("pagos")

        if accion == "registrar_pago" and pago_form.is_valid():
            pago = pago_form.save(commit=False)
            pago.registrado_por = request.user
            pago.save()
            if pago_form.cleaned_data.get("emitir_factura"):
                fac = _crear_factura_calculada(
                    alumno=pago.cobro.alumno,
                    concepto=pago.cobro.descripcion,
                    total_con_iva=pago.monto,
                    fecha_emision=pago.fecha_pago,
                    cobro=pago.cobro,
                    pago=pago,
                )
                messages.success(
                    request,
                    f"Pago de ${pago.monto} registrado y factura {fac.numero} emitida.",
                )
            else:
                messages.success(request, f"Pago de ${pago.monto} registrado.")
            return redirect("pagos")

        if accion == "nueva_nomina" and nomina_form.is_valid():
            nom = nomina_form.save()
            messages.success(request, f"Nómina de {nom.docente.nombre_completo} guardada.")
            return redirect("pagos")

    cobros_qs = Cobro.objects.select_related("alumno", "curso").prefetch_related("pagos")
    if mes != "todos":
        cobros_qs = cobros_qs.filter(Q(mes=mes) | Q(fecha_vencimiento__startswith=mes))
    if estado:
        cobros_qs = cobros_qs.filter(estado=estado)
    if q:
        cobros_qs = cobros_qs.filter(
            Q(alumno__nombres__icontains=q)
            | Q(alumno__apellidos__icontains=q)
            | Q(descripcion__icontains=q)
        )

    cobros_lista = list(cobros_qs)
    for c in cobros_lista:
        c.actualizar_estado()

    facturado_mes = sum((c.total_a_pagar for c in cobros_lista if c.estado != "ANULADO"), Decimal("0.00"))
    cobrado_mes = sum((c.total_pagado for c in cobros_lista if c.estado != "ANULADO"), Decimal("0.00"))
    pendiente_mes = max(Decimal("0.00"), facturado_mes - cobrado_mes)
    porcentaje_cobro = int((cobrado_mes / facturado_mes) * 100) if facturado_mes > 0 else 0

    transacciones = PagoAlumno.objects.select_related("cobro__alumno")[:30]
    nominas = NominaDocente.objects.select_related("docente").all()[:30]

    return render(
        request,
        "academia/pagos.html",
        {
            "mes": mes,
            "estado": estado,
            "q": q,
            "cobros": cobros_lista,
            "facturado_mes": facturado_mes,
            "cobrado_mes": cobrado_mes,
            "pendiente_mes": pendiente_mes,
            "porcentaje_cobro": porcentaje_cobro,
            "transacciones": transacciones,
            "nominas": nominas,
            "cobro_form": cobro_form,
            "pago_form": pago_form,
            "nomina_form": nomina_form,
        },
    )


@admin_required
def editar_nomina(request, pk):
    nomina = get_object_or_404(NominaDocente, pk=pk)
    form = NominaDocenteForm(request.POST or None, instance=nomina)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Nómina de {nomina.docente.nombre_completo} actualizada.")
        return redirect("pagos")
    return render(
        request,
        "academia/editar_registro.html",
        {
            "form": form,
            "titulo": f"Editar nómina · {nomina.docente.nombre_completo} ({nomina.mes})",
            "volver_url": "pagos",
        },
    )


@admin_required
def facturas(request):
    academia = _get_academia()
    form = FacturaForm(
        request.POST or None,
        initial={"porcentaje_iva": academia.iva_porcentaje},
    )
    if request.method == "POST" and form.is_valid():
        cd = form.cleaned_data
        fac = _crear_factura_calculada(
            alumno=cd["alumno"],
            concepto=cd["concepto"],
            subtotal=cd["subtotal"],
            porcentaje_iva=cd["porcentaje_iva"],
            fecha_emision=cd["fecha_emision"],
            razon_social=cd["razon_social"],
            identificacion_fiscal=cd["identificacion_fiscal"],
            correo_facturacion=cd["correo_facturacion"],
            direccion_facturacion=cd["direccion_facturacion"],
            observaciones=cd["observaciones"],
        )
        messages.success(request, f"Factura {fac.numero} emitida correctamente.")
        return redirect("facturas")

    lista = Factura.objects.select_related("alumno", "cobro").all()
    total_emitido = (
        Factura.objects.filter(estado="EMITIDA").aggregate(total=Sum("total"))["total"]
        or Decimal("0.00")
    )
    return render(
        request,
        "academia/facturas.html",
        {"facturas": lista, "form": form, "total_emitido": total_emitido},
    )


@login_required
def descargar_factura_pdf(request, pk):
    factura = get_object_or_404(Factura.objects.select_related("alumno"), pk=pk)
    es_propia = es_alumno(request.user) and factura.alumno.user_id == request.user.id
    if not (es_administradora(request.user) or es_propia):
        raise PermissionDenied("No tienes permiso para descargar esta factura.")

    academia = _get_academia()
    buffer = generar_factura_pdf(factura, academia)
    return FileResponse(
        buffer,
        as_attachment=True,
        filename=f"Factura_{factura.numero}.pdf",
    )


@admin_required
def anular_factura(request, pk):
    factura = get_object_or_404(Factura, pk=pk)
    if request.method == "POST":
        factura.estado = "ANULADA"
        factura.save(update_fields=["estado"])
        messages.warning(request, f"Factura {factura.numero} marcada como anulada.")
    return redirect("facturas")


@admin_required
def finanzas(request):
    form = GastoAcademiaForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Gasto registrado correctamente.")
        return redirect("finanzas")

    hoy = timezone.localdate()
    ingresos_totales = PagoAlumno.objects.aggregate(total=Sum("monto"))["total"] or Decimal("0.00")
    gastos_totales = GastoAcademia.objects.aggregate(total=Sum("monto"))["total"] or Decimal("0.00")
    ingresos_mes = (
        PagoAlumno.objects.filter(
            fecha_pago__year=hoy.year, fecha_pago__month=hoy.month
        ).aggregate(total=Sum("monto"))["total"]
        or Decimal("0.00")
    )
    gastos_mes = (
        GastoAcademia.objects.filter(
            fecha__year=hoy.year, fecha__month=hoy.month
        ).aggregate(total=Sum("monto"))["total"]
        or Decimal("0.00")
    )

    gastos = GastoAcademia.objects.all()[:40]
    return render(
        request,
        "academia/finanzas.html",
        {
            "form": form,
            "gastos": gastos,
            "ingresos_totales": ingresos_totales,
            "gastos_totales": gastos_totales,
            "balance_total": ingresos_totales - gastos_totales,
            "ingresos_mes": ingresos_mes,
            "gastos_mes": gastos_mes,
        },
    )


@docente_o_admin_required
def clases(request):
    docente_actual = getattr(request.user, "perfil_docente", None)
    es_admin = es_administradora(request.user)

    form = ClaseRegistroForm(
        request.POST or None,
        docente_limitado=None if es_admin else docente_actual,
    )
    if request.method == "POST" and form.is_valid():
        registro_clase = form.save()
        messages.success(
            request,
            f"Clase registrada para {registro_clase.alumno.nombre_completo}.",
        )
        return redirect("clases")

    qs = ClaseRegistro.objects.select_related("alumno", "docente", "curso")
    if not es_admin and docente_actual:
        qs = qs.filter(Q(docente=docente_actual) | Q(alumno__docente=docente_actual))

    return render(
        request,
        "academia/clases.html",
        {"clases": qs[:50], "form": form, "docente_actual": docente_actual},
    )


@login_required
def portal_docente(request):
    if es_administradora(request.user) and not hasattr(request.user, "perfil_docente"):
        return redirect("panel")
    docente = get_object_or_404(Docente, user=request.user)

    if request.method == "POST" and request.POST.get("accion") == "evaluar_nivel":
        al = get_object_or_404(Alumno, pk=request.POST.get("alumno_id"), docente=docente)
        curso_id = request.POST.get("curso_id")
        if curso_id and curso_id.isdigit():
            curso = get_object_or_404(Curso, pk=curso_id, activo=True)
            al.curso = curso
            al.save(update_fields=["curso"])
            AgendaDocente.objects.filter(alumno=al, docente=docente, curso__isnull=True).update(curso=curso)
            messages.success(request, f"Nivel de {al.nombre_completo} actualizado a {curso.nombre}.")
        return redirect("portal_docente")

    mis_alumnos = docente.alumnos.filter(estado="ACTIVO").select_related("curso")
    mis_clases = ClaseRegistro.objects.filter(docente=docente).select_related("alumno", "curso")[:15]
    mis_nominas = docente.nominas.all()[:12]
    mi_agenda = docente.agenda.filter(fecha__gte=timezone.localdate()).select_related("alumno", "curso")[:25]
    cursos_disponibles = Curso.objects.filter(activo=True)
    return render(
        request,
        "academia/portal_docente.html",
        {
            "docente": docente,
            "mis_alumnos": mis_alumnos,
            "mis_clases": mis_clases,
            "mis_nominas": mis_nominas,
            "mi_agenda": mi_agenda,
            "cursos_disponibles": cursos_disponibles,
        },
    )


@login_required
def portal_alumno(request):
    if es_administradora(request.user) and not hasattr(request.user, "perfil_alumno"):
        return redirect("panel")
    alumno = get_object_or_404(
        Alumno.objects.select_related("curso", "docente"),
        user=request.user,
    )
    cobros = alumno.cobros.prefetch_related("pagos").all()
    facturas = alumno.facturas.all()
    clases = alumno.clases.select_related("docente", "curso")[:15]
    proximas_sesiones = alumno.sesiones_agendadas.filter(
        fecha__gte=timezone.localdate()
    ).exclude(estado="CANCELADA").select_related("docente", "curso")[:10]
    saldo_pendiente = sum((c.saldo for c in cobros if c.estado != "ANULADO"), Decimal("0.00"))
    return render(
        request,
        "academia/portal_alumno.html",
        {
            "alumno": alumno,
            "cobros": cobros,
            "facturas": facturas,
            "clases": clases,
            "proximas_sesiones": proximas_sesiones,
            "saldo_pendiente": saldo_pendiente,
        },
    )


@docente_o_admin_required
def agenda(request):
    docente_actual = getattr(request.user, "perfil_docente", None)
    es_admin = es_administradora(request.user)
    form = AgendaDocenteForm(
        request.POST or None,
        docente_limitado=None if es_admin else docente_actual,
    )
    if request.method == "POST":
        accion = request.POST.get("accion")
        if accion == "generar_agenda_alumno" and es_admin:
            al = get_object_or_404(Alumno, pk=request.POST.get("alumno_id"))
            creadas = _generar_agenda_alumno(al)
            messages.success(request, f"Se generaron {creadas} sesiones en la agenda docente para {al.nombre_completo}.")
            return redirect("agenda")
        if form.is_valid():
            sesion = form.save()
            messages.success(request, f"Sesión agendada para {sesion.fecha:%d/%m/%Y} {sesion.hora_inicio:%H:%M}.")
            return redirect("agenda")

    sesiones = AgendaDocente.objects.select_related("docente", "alumno", "curso")
    if not es_admin and docente_actual:
        sesiones = sesiones.filter(docente=docente_actual)
    docente_id = request.GET.get("docente")
    if es_admin and docente_id and docente_id.isdigit():
        sesiones = sesiones.filter(docente_id=docente_id)

    return render(
        request,
        "academia/agenda.html",
        {
            "sesiones": sesiones[:80],
            "form": form,
            "docentes": Docente.objects.filter(activo=True),
            "alumnos": Alumno.objects.filter(estado="ACTIVO"),
            "docente_id": docente_id or "",
        },
    )


@docente_o_admin_required
def cambiar_estado_agenda(request, pk):
    sesion = get_object_or_404(AgendaDocente, pk=pk)
    docente_actual = getattr(request.user, "perfil_docente", None)
    if not es_administradora(request.user) and (not docente_actual or sesion.docente_id != docente_actual.id):
        raise PermissionDenied("No puedes modificar sesiones de otro docente.")
    if request.method == "POST":
        nuevo = request.POST.get("estado")
        if nuevo in dict(AgendaDocente.ESTADO_CHOICES):
            sesion.estado = nuevo
            sesion.save(update_fields=["estado"])
            messages.success(request, f"Sesión actualizada a {sesion.get_estado_display()}.")
    return redirect(request.META.get("HTTP_REFERER") or ("portal_docente" if docente_actual else "agenda"))
