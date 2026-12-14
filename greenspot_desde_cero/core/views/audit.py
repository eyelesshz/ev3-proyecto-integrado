from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from ..forms import CorreccionForm
from ..models import BloqueEPS, Pesaje
from ..services import corregir_bloque, corregir_pesaje
from .common import requiere_rol


@requiere_rol('Jefatura', 'TI')
@require_http_methods(['GET', 'POST'])
def corregir(request, pk):
    pesaje = get_object_or_404(Pesaje.objects.select_related('lote'), pk=pk)
    form = CorreccionForm(request.POST or None, initial={'kilos': pesaje.kilos})
    if request.method == 'POST' and form.is_valid():
        try:
            corregir_pesaje(
                pesaje_id=pesaje.pk,
                kilos=form.cleaned_data['kilos'],
                motivo=form.cleaned_data['motivo'],
                usuario=request.user,
            )
        except (ValidationError, ValueError) as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, 'Corrección guardada con auditoría del valor anterior.')
            return redirect('lote_detalle', pk=pesaje.lote_id)
    return render(
        request,
        'core/formulario.html',
        {
            'form': form,
            'titulo': 'Corregir pesaje',
            'descripcion': (
                f'{pesaje.lote.codigo} · {pesaje.get_etapa_display()} · '
                f'Antes: {pesaje.kilos} kg'
            ),
        },
    )


@requiere_rol('Jefatura', 'TI')
@require_http_methods(['GET', 'POST'])
def corregir_bloque_view(request, pk):
    bloque = get_object_or_404(
        BloqueEPS.objects.select_related('pallet__lote', 'maquina'),
        pk=pk,
    )
    form = CorreccionForm(request.POST or None, initial={'kilos': bloque.kilos})
    if request.method == 'POST' and form.is_valid():
        try:
            corregir_bloque(
                bloque_id=bloque.pk,
                kilos=form.cleaned_data['kilos'],
                motivo=form.cleaned_data['motivo'],
                usuario=request.user,
            )
        except (ValidationError, ValueError) as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, 'Corrección del bloque EPS guardada con auditoría.')
            return redirect('lote_detalle', pk=bloque.pallet.lote_id)
    return render(
        request,
        'core/formulario.html',
        {
            'form': form,
            'titulo': f'Corregir bloque EPS {bloque.numero}',
            'descripcion': (
                f'{bloque.pallet.lote.codigo} · Bloque {bloque.numero} · '
                f'Antes: {bloque.kilos} kg'
            ),
        },
    )
