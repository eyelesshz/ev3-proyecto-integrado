from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods

from ..forms import BloqueForm, LoteForm, PesajeForm
from ..models import Lote, Pesaje
from ..services import crear_lote, registrar_bloque, registrar_pesaje, siguiente_etapa
from .common import requiere_rol, tiene_rol


@login_required
@require_GET
def inicio(request):
    return render(
        request,
        'core/inicio.html',
        {
            'total_lotes': Lote.objects.count(),
            'lotes_abiertos': Lote.objects.filter(estado='ABIERTO').count(),
            'total_pesajes': Pesaje.objects.count(),
            'ultimos': Lote.objects.select_related('material', 'proveedor').all()[:7],
            'puede_registrar': tiene_rol(request.user, 'Operario', 'Jefatura'),
            'puede_exportar': tiene_rol(request.user, 'Jefatura'),
        },
    )


@requiere_rol('Operario', 'Jefatura', 'TI')
@require_GET
def listar_lotes(request):
    lotes = Lote.objects.select_related('material', 'proveedor', 'turno', 'creado_por').all()
    consulta = request.GET.get('q', '').strip()[:100]
    estado = request.GET.get('estado', '')
    if consulta:
        lotes = lotes.filter(
            Q(codigo__icontains=consulta)
            | Q(proveedor__nombre__icontains=consulta)
            | Q(material__codigo__icontains=consulta)
        )
    if estado in ('ABIERTO', 'CERRADO'):
        lotes = lotes.filter(estado=estado)
    return render(
        request,
        'core/lotes.html',
        {
            'lotes': lotes[:300],
            'q': consulta,
            'estado': estado,
            'puede_registrar': tiene_rol(request.user, 'Operario', 'Jefatura'),
        },
    )


@requiere_rol('Operario', 'Jefatura')
@require_GET
def entrada_pesaje(request):
    lotes = Lote.objects.select_related('material', 'proveedor').filter(estado='ABIERTO')
    consulta = request.GET.get('q', '').strip()[:100]
    if consulta:
        lotes = lotes.filter(
            Q(codigo__icontains=consulta)
            | Q(proveedor__nombre__icontains=consulta)
            | Q(material__codigo__icontains=consulta)
        )
    return render(
        request,
        'core/entrada_pesaje.html',
        {
            'lotes': lotes[:300],
            'q': consulta,
        },
    )


@requiere_rol('Operario', 'Jefatura')
@require_http_methods(['GET', 'POST'])
def nuevo_lote(request):
    form = LoteForm(request.POST or None, initial={'fecha': timezone.localdate()})
    if request.method == 'POST' and form.is_valid():
        try:
            lote = crear_lote(form=form, usuario=request.user)
        except (ValidationError, ValueError) as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, f'Lote {lote.codigo} registrado correctamente.')
            return redirect('lote_detalle', pk=lote.pk)
    return render(
        request,
        'core/formulario.html',
        {
            'form': form,
            'titulo': 'Registrar recepción',
            'descripcion': 'El número del lote se asigna automáticamente. El peso ingresado corresponde al pesaje inicial de la materia prima.',
        },
    )


@requiere_rol('Operario', 'Jefatura', 'TI')
@require_GET
def detalle_lote(request, pk):
    lote = get_object_or_404(
        Lote.objects.select_related('material', 'proveedor', 'turno', 'creado_por'),
        pk=pk,
    )
    return render(
        request,
        'core/detalle.html',
        {
            'lote': lote,
            'pesajes': lote.pesajes.select_related('maquina', 'registrado_por'),
            'siguiente': siguiente_etapa(lote),
            'puede_registrar': tiene_rol(request.user, 'Operario', 'Jefatura'),
            'puede_corregir': tiene_rol(request.user, 'Jefatura', 'TI'),
            'bloques': (
                lote.pallet.bloques.select_related('maquina', 'registrado_por').all()
                if lote.material.codigo == 'EPS' and hasattr(lote, 'pallet')
                else []
            ),
        },
    )


@requiere_rol('Operario', 'Jefatura')
@require_http_methods(['GET', 'POST'])
def nuevo_pesaje(request, pk):
    lote = get_object_or_404(Lote.objects.select_related('material'), pk=pk)
    etapa = siguiente_etapa(lote)
    if lote.material.codigo == 'EPS':
        return redirect('nuevo_bloque', pk=pk)
    if not etapa:
        return redirect('lote_detalle', pk=pk)
    form = PesajeForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            registrar_pesaje(
                lote_id=lote.pk,
                etapa=etapa,
                kilos=form.cleaned_data['kilos'],
                usuario=request.user,
                maquina=form.cleaned_data['maquina'],
                observaciones=form.cleaned_data['observaciones'],
            )
        except (ValidationError, ValueError) as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, 'Pesaje guardado y trazabilidad actualizada.')
            return redirect('lote_detalle', pk=lote.pk)
    return render(
        request,
        'core/formulario.html',
        {
            'form': form,
            'titulo': f'Pesaje: {etapa.title()}',
            'descripcion': f'Lote {lote.codigo} · Todos los pesos en kilogramos.',
        },
    )


@requiere_rol('Operario', 'Jefatura')
@require_http_methods(['GET', 'POST'])
def nuevo_bloque(request, pk):
    lote = get_object_or_404(Lote.objects.select_related('material'), pk=pk)
    if lote.material.codigo != 'EPS' or lote.estado == 'CERRADO':
        return redirect('lote_detalle', pk=pk)
    form = BloqueForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            registrar_bloque(
                lote_id=lote.pk,
                kilos=form.cleaned_data['kilos'],
                maquina=form.cleaned_data['maquina'],
                usuario=request.user,
            )
        except (ValidationError, ValueError) as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, 'Bloque EPS registrado. El pallet se consolida al completar el objetivo.')
            return redirect('lote_detalle', pk=lote.pk)
    return render(
        request,
        'core/formulario.html',
        {
            'form': form,
            'titulo': 'Registrar bloque EPS',
            'descripcion': (
                f'Lote {lote.codigo} · El número de bloque se asigna automáticamente. '
                'Pallet de 9 bloques '
                '(supuesto pendiente de aprobación del cliente).'
            ),
        },
    )
