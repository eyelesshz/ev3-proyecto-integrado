"""Reglas de negocio para correcciones auditables de pesajes."""
from django.core.exceptions import ValidationError
from django.db import transaction

from ..models import Correccion, Lote, Pesaje
from .production import FLUJOS, emitir, validar_positivo


@transaction.atomic
def corregir_pesaje(*, pesaje_id, kilos, motivo, usuario):
    pesaje = Pesaje.objects.select_for_update().select_related('lote').get(pk=pesaje_id)
    lote = Lote.objects.select_for_update().get(pk=pesaje.lote_id)
    kilos = validar_positivo(kilos)
    if len(motivo.strip()) < 10:
        raise ValidationError('Explica el motivo (mínimo 10 caracteres).')
    if lote.material.codigo == 'EPS' and pesaje.etapa == 'COMPACTADO':
        raise ValidationError('Un peso EPS consolidado depende de bloques; corrige los bloques antes de ajustar el total.')
    orden = FLUJOS[lote.material.codigo]
    etapa_idx = orden.index(pesaje.etapa)
    for p in lote.pesajes.exclude(pk=pesaje.pk):
        i = orden.index(p.etapa)
        if i < etapa_idx and kilos > p.kilos:
            raise ValidationError('El peso corregido supera la etapa anterior.')
        if i > etapa_idx and kilos < p.kilos:
            raise ValidationError('El peso corregido es inferior a la etapa posterior.')
    anterior = pesaje.kilos
    pesaje.kilos = kilos
    pesaje.full_clean()
    pesaje.save(update_fields=['kilos'])
    Correccion.objects.create(
        pesaje=pesaje,
        kilos_anteriores=anterior,
        kilos_nuevos=kilos,
        motivo=motivo,
        realizado_por=usuario,
    )
    emitir(
        'correccion_pesaje',
        {
            'id_lote': lote.pk,
            'id_pesaje': pesaje.pk,
            'anterior': str(anterior),
            'nuevo': str(kilos),
            'actor': usuario.pk,
            'motivo': motivo,
        },
    )
    return pesaje
