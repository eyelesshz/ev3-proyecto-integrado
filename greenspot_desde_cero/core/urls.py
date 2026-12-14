from django.urls import path
from . import views
urlpatterns=[
    path('',views.inicio,name='inicio'),
    path('escanear/',views.escanear_qr,name='escanear_qr'),
    path('pesajes/registrar/',views.entrada_pesaje,name='entrada_pesaje'),
    path('pesajes/qr.png',views.codigo_qr_pesaje,name='codigo_qr_pesaje'),
    path('lotes/',views.listar_lotes,name='lotes'),
    path('lotes/nuevo/',views.nuevo_lote,name='lote_nuevo'),
    path('lotes/<int:pk>/',views.detalle_lote,name='lote_detalle'),
    path('lotes/<int:pk>/pesar/',views.nuevo_pesaje,name='pesaje_nuevo'),
    path('lotes/<int:pk>/bloques/',views.nuevo_bloque,name='nuevo_bloque'),
    path('lotes/<int:pk>/qr.png',views.codigo_qr,name='lote_qr'),
    path('pesajes/<int:pk>/corregir/',views.corregir,name='corregir_pesaje'),
    path('bloques/<int:pk>/corregir/',views.corregir_bloque_view,name='corregir_bloque'),
    path('exportar/excel/',views.exportar_excel,name='exportar_excel'),
]
