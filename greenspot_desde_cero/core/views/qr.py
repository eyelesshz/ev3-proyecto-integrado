from io import BytesIO

from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.views.decorators.http import require_GET

from ..models import Lote
from .common import requiere_rol


@requiere_rol('Operario', 'Jefatura', 'TI')
@require_GET
def codigo_qr_pesaje(request):
    import qrcode

    url = request.build_absolute_uri(reverse('entrada_pesaje'))
    imagen = qrcode.make(url)
    salida = BytesIO()
    imagen.save(salida, format='PNG')
    return HttpResponse(salida.getvalue(), content_type='image/png')


@requiere_rol('Operario', 'Jefatura', 'TI')
@require_GET
def codigo_qr(request, pk):
    import qrcode

    lote = get_object_or_404(Lote, pk=pk)
    url = request.build_absolute_uri(f'/lotes/{lote.pk}/')
    imagen = qrcode.make(url)
    salida = BytesIO()
    imagen.save(salida, format='PNG')
    return HttpResponse(salida.getvalue(), content_type='image/png')


@requiere_rol('Operario', 'Jefatura', 'TI')
@require_GET
def escanear_qr(request):
    return render(request, 'core/escanear.html')
