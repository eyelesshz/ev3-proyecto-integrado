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


@requiere_rol('Jefatura')
@require_GET
def exportar_excel(request):
    lotes = (
        Lote.objects.select_related('material', 'proveedor', 'turno', 'creado_por')
        .prefetch_related('pesajes__maquina', 'pallet__bloques__maquina')
        .order_by('fecha', 'codigo')
    )
    wb = Workbook()
    ws_produccion = wb.active
    ws_produccion.title = 'Producción HDPE-LDPE'
    encabezados_produccion = [
        'Código de lote',
        'Fecha',
        'Material',
        'Proveedor',
        'Turno',
        'Recepción (kg)',
        'Triturado (kg)',
        'Máquina de triturado',
        'Extrusión (kg)',
        'Máquina de extrusión',
        'Merma final (kg)',
        'Merma final (%)',
        'Estado',
    ]
    ws_produccion.append(encabezados_produccion)

    ws_eps = wb.create_sheet('Producción EPS')
    encabezados_eps = [
        'Código de lote',
        'Fecha',
        'Material',
        'Proveedor',
        'Turno',
        'Peso total EPS (kg)',
        'Bloques EPS registrados',
        'Máquinas usadas EPS',
        'Merma final (kg)',
        'Merma final (%)',
        'Estado',
    ]
    ws_eps.append(encabezados_eps)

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
        if es_eps:
            merma_final = lote.merma_kg() if eps_completo else None
            porcentaje_final = lote.merma_porcentaje() if eps_completo else None
            fila = [
                lote.codigo,
                lote.fecha.isoformat(),
                lote.material.codigo,
                lote.proveedor.nombre,
                lote.turno.nombre,
                peso_total_eps,
                len(bloques),
                maquinas_eps,
                merma_final,
                porcentaje_final,
                lote.estado,
            ]
            ws_eps.append([excel_seguro(valor) for valor in fila])
        else:
            fila = [
                lote.codigo,
                lote.fecha.isoformat(),
                lote.material.codigo,
                lote.proveedor.nombre,
                lote.turno.nombre,
                pesos.get('RECEPCION'),
                pesos.get('TRITURADO'),
                pesajes['TRITURADO'].maquina.nombre
                if pesajes.get('TRITURADO') and pesajes['TRITURADO'].maquina_id
                else '',
                pesos.get('EXTRUSION'),
                pesajes['EXTRUSION'].maquina.nombre
                if pesajes.get('EXTRUSION') and pesajes['EXTRUSION'].maquina_id
                else '',
                lote.merma_kg(),
                lote.merma_porcentaje(),
                lote.estado,
            ]
            ws_produccion.append([excel_seguro(valor) for valor in fila])

    for ws in wb.worksheets:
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
