from decimal import Decimal
from io import BytesIO

from django.http import HttpResponse
from django.views.decorators.http import require_GET
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from ..models import Lote
from .common import requiere_rol


def excel_seguro(valor):
    if isinstance(valor, str) and valor.lstrip()[:1] in ('=', '+', '-', '@', '\t', '\r', '\n'):
        return "'" + valor
    return valor


def merma_entre_etapas(pesos, etapa_anterior, etapa_actual):
    peso_anterior = pesos.get(etapa_anterior)
    peso_actual = pesos.get(etapa_actual)
    if peso_anterior is None or peso_actual is None:
        return None
    return peso_anterior - peso_actual


@requiere_rol('Jefatura')
@require_GET
def exportar_excel(request):
    lotes = (
        Lote.objects.select_related('material', 'proveedor', 'turno', 'creado_por')
        .prefetch_related('pesajes__maquina', 'pallet__bloques__maquina')
        .order_by('fecha', 'codigo')
    )
    wb = Workbook()
    ws = wb.active
    ws.title = 'Producción GreenSpot'
    ws.append(
        [
            'Código de lote',
            'Fecha',
            'Material',
            'Proveedor',
            'Turno',
            'Recepción (kg)',
            'Triturado (kg)',
            'Máquina de triturado',
            'Merma de triturado (kg)',
            'Extrusión (kg)',
            'Máquina de extrusión',
            'Merma de extrusión (kg)',
            'Compactado EPS (kg)',
            'Máquina de compactado EPS',
            'Merma de compactado EPS (kg)',
            'Peso total EPS (kg)',
            'Bloques EPS registrados',
            'Máquinas usadas EPS',
            'Merma (kg)',
            'Merma (%)',
            'Estado',
        ]
    )
    for lote in lotes:
        es_eps = lote.material.codigo == 'EPS'
        pesajes = {pesaje.etapa: pesaje for pesaje in lote.pesajes.all()}
        pesos = {etapa: pesaje.kilos for etapa, pesaje in pesajes.items()}
        pallet = getattr(lote, 'pallet', None) if es_eps else None
        bloques = list(pallet.bloques.all()) if pallet else []
        peso_total_eps = sum((bloque.kilos for bloque in bloques), Decimal('0'))
        maquinas_eps = ', '.join(
            sorted({bloque.maquina.nombre for bloque in bloques if bloque.maquina_id})
        )
        eps_completo = bool(pallet and len(bloques) == pallet.objetivo_bloques)
        merma_total = lote.merma_kg() if not es_eps or eps_completo else None
        merma_porcentaje = lote.merma_porcentaje() if not es_eps else None
        fila = [
            lote.codigo,
            lote.fecha.isoformat(),
            lote.material.codigo,
            lote.proveedor.nombre,
            lote.turno.nombre,
            None if es_eps else pesos.get('RECEPCION'),
            None if es_eps else pesos.get('TRITURADO'),
            pesajes['TRITURADO'].maquina.nombre
            if not es_eps and pesajes.get('TRITURADO') and pesajes['TRITURADO'].maquina_id
            else '',
            None if es_eps else merma_entre_etapas(pesos, 'RECEPCION', 'TRITURADO'),
            None if es_eps else pesos.get('EXTRUSION'),
            pesajes['EXTRUSION'].maquina.nombre
            if not es_eps and pesajes.get('EXTRUSION') and pesajes['EXTRUSION'].maquina_id
            else '',
            None if es_eps else merma_entre_etapas(pesos, 'TRITURADO', 'EXTRUSION'),
            None if es_eps else pesos.get('COMPACTADO'),
            pesajes['COMPACTADO'].maquina.nombre
            if not es_eps and pesajes.get('COMPACTADO') and pesajes['COMPACTADO'].maquina_id
            else '',
            None if es_eps else merma_entre_etapas(pesos, 'RECEPCION', 'COMPACTADO'),
            peso_total_eps if es_eps else None,
            len(bloques) if es_eps else None,
            maquinas_eps if es_eps else '',
            merma_total,
            merma_porcentaje,
            lote.estado,
        ]
        ws.append([excel_seguro(valor) for valor in fila])
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = ws.dimensions
    for celda in ws[1]:
        celda.font = Font(bold=True, color='FFFFFF')
        celda.fill = PatternFill('solid', fgColor='146B45')
    for columna in ws.columns:
        letra = columna[0].column_letter
        ws.column_dimensions[letra].width = min(
            max(max(len(str(celda.value or '')) for celda in columna) + 3, 14),
            38,
        )
    data = BytesIO()
    wb.save(data)
    respuesta = HttpResponse(
        data.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    respuesta['Content-Disposition'] = 'attachment; filename="greenspot_produccion.xlsx"'
    return respuesta
