"""Reglas de negocio de GreenSpot; no confiar en validaciones del navegador."""
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from .models import BloqueEPS, Correccion, EventoPendiente, Lote, PalletEPS, Pesaje

FLUJOS = {'HDPE':['RECEPCION','TRITURADO','EXTRUSION'],'LDPE':['RECEPCION','TRITURADO','EXTRUSION'],'EPS':['RECEPCION','COMPACTADO']}

def validar_positivo(kilos):
    if not isinstance(kilos,Decimal):
        kilos=Decimal(str(kilos))
    if not kilos.is_finite() or kilos <= 0 or kilos.as_tuple().exponent < -3 or kilos >= Decimal('1000000000'):
        raise ValidationError('El peso debe ser positivo y tener hasta 3 decimales.')
    return kilos

def emitir(tipo,contenido):
    return EventoPendiente.objects.create(tipo=tipo,contenido=contenido)

@transaction.atomic
def crear_lote(*,form,usuario):
    peso=validar_positivo(form.cleaned_data['peso_inicial'])
    lote=form.save(commit=False)
    lote.creado_por=usuario
    lote.full_clean()
    lote.save()
    Pesaje.objects.create(lote=lote,etapa='RECEPCION',kilos=peso,registrado_por=usuario)
    if lote.material.codigo == 'EPS':
        PalletEPS.objects.create(lote=lote,objetivo_bloques=9)
    emitir('lote_creado',{'id_lote':lote.pk,'codigo':lote.codigo,'actor':usuario.pk,'peso_inicial':str(peso)})
    return lote

def siguiente_etapa(lote):
    flujo=FLUJOS.get(lote.material.codigo,[])
    realizadas=set(lote.pesajes.values_list('etapa',flat=True))
    return next((etapa for etapa in flujo if etapa not in realizadas),None)

@transaction.atomic
def registrar_pesaje(*,lote_id,etapa,kilos,usuario,maquina=None,observaciones=''):
    lote=Lote.objects.select_for_update().select_related('material').get(pk=lote_id)
    kilos=validar_positivo(kilos)
    if lote.estado=='CERRADO': raise ValidationError('El lote está cerrado.')
    esperada=siguiente_etapa(lote)
    if etapa != esperada: raise ValidationError(f'La siguiente etapa permitida es {esperada or "ninguna"}.')
    if lote.material.codigo=='EPS': raise ValidationError('La compactación EPS se completa mediante los bloques.')
    anterior=lote.pesajes.order_by('-fecha','-id').first()
    if anterior and kilos>anterior.kilos: raise ValidationError('El peso no puede superar el pesaje anterior sin una corrección autorizada.')
    pesaje=Pesaje.objects.create(lote=lote,etapa=etapa,kilos=kilos,maquina=maquina,observaciones=observaciones,registrado_por=usuario)
    emitir('pesaje_creado',{'id_lote':lote.pk,'id_pesaje':pesaje.pk,'actor':usuario.pk,'etapa':etapa,'kilos':str(kilos)})
    if siguiente_etapa(lote) is None:
        lote.estado='CERRADO';lote.save(update_fields=['estado'])
    return pesaje

@transaction.atomic
def registrar_bloque(*,lote_id,numero,kilos,usuario):
    lote=Lote.objects.select_for_update().select_related('material').get(pk=lote_id)
    if lote.material.codigo!='EPS' or lote.estado=='CERRADO': raise ValidationError('Este lote no admite bloques EPS.')
    pallet=lote.pallet
    kilos=validar_positivo(kilos)
    if numero<1 or numero>pallet.objetivo_bloques: raise ValidationError('Número de bloque fuera del objetivo del pallet.')
    if pallet.bloques.filter(numero=numero).exists(): raise ValidationError('Este número de bloque ya fue ingresado.')
    acumulado=pallet.total()+kilos
    if acumulado>lote.peso_inicial(): raise ValidationError('La suma de bloques supera el peso recibido.')
    bloque=BloqueEPS.objects.create(pallet=pallet,numero=numero,kilos=kilos,registrado_por=usuario)
    emitir('bloque_eps_creado',{'id_lote':lote.pk,'numero':numero,'kilos':str(kilos),'actor':usuario.pk})
    if pallet.cantidad()==pallet.objetivo_bloques:
        pesaje=Pesaje.objects.create(lote=lote,etapa='COMPACTADO',kilos=acumulado,registrado_por=usuario)
        lote.estado='CERRADO';lote.save(update_fields=['estado'])
        emitir('compactado_eps_completado',{'id_lote':lote.pk,'id_pesaje':pesaje.pk,'kilos':str(acumulado)})
    return bloque

@transaction.atomic
def corregir_pesaje(*,pesaje_id,kilos,motivo,usuario):
    pesaje=Pesaje.objects.select_for_update().select_related('lote').get(pk=pesaje_id)
    lote=Lote.objects.select_for_update().get(pk=pesaje.lote_id)
    kilos=validar_positivo(kilos)
    if len(motivo.strip())<10: raise ValidationError('Explica el motivo (mínimo 10 caracteres).')
    if lote.material.codigo=='EPS' and pesaje.etapa=='COMPACTADO':
        raise ValidationError('Un peso EPS consolidado depende de bloques; corrige los bloques antes de ajustar el total.')
    orden=FLUJOS[lote.material.codigo]
    etapa_idx=orden.index(pesaje.etapa)
    for p in lote.pesajes.exclude(pk=pesaje.pk):
        i=orden.index(p.etapa)
        if i < etapa_idx and kilos>p.kilos: raise ValidationError('El peso corregido supera la etapa anterior.')
        if i > etapa_idx and kilos<p.kilos: raise ValidationError('El peso corregido es inferior a la etapa posterior.')
    anterior=pesaje.kilos
    pesaje.kilos=kilos;pesaje.full_clean();pesaje.save(update_fields=['kilos'])
    Correccion.objects.create(pesaje=pesaje,kilos_anteriores=anterior,kilos_nuevos=kilos,motivo=motivo,realizado_por=usuario)
    emitir('correccion_pesaje',{'id_lote':lote.pk,'id_pesaje':pesaje.pk,'anterior':str(anterior),'nuevo':str(kilos),'actor':usuario.pk,'motivo':motivo})
    return pesaje
