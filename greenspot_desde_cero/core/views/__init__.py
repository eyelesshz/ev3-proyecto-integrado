from .audit import corregir, corregir_bloque_view
from .common import requiere_rol, tiene_rol
from .production import detalle_lote, entrada_pesaje, inicio, listar_lotes, nuevo_bloque, nuevo_lote, nuevo_pesaje
from .qr import codigo_qr, codigo_qr_pesaje, escanear_qr
from .reports import excel_seguro, exportar_excel

__all__ = [
    'codigo_qr',
    'codigo_qr_pesaje',
    'corregir',
    'corregir_bloque_view',
    'detalle_lote',
    'entrada_pesaje',
    'escanear_qr',
    'excel_seguro',
    'exportar_excel',
    'inicio',
    'listar_lotes',
    'nuevo_bloque',
    'nuevo_lote',
    'nuevo_pesaje',
    'requiere_rol',
    'tiene_rol',
]
