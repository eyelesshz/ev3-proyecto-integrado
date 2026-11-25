from io import BytesIO
from functools import wraps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import Count, Q
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from .forms import BloqueForm, CorreccionForm, LoteForm, PesajeForm
from .models import Lote, Pesaje
from .services import corregir_pesaje, crear_lote, registrar_bloque, registrar_pesaje, siguiente_etapa

def tiene_rol(user, *roles):
    return user.is_authenticated and (user.is_superuser or user.groups.filter(name__in=roles).exists())

def requiere_rol(*roles):
    def decorador(view):
        @wraps(view)
        @login_required
        def wrapper(request,*args,**kwargs):
            if not tiene_rol(request.user,*roles): return HttpResponseForbidden('No tienes permisos para esta acción.')
            return view(request,*args,**kwargs)
        return wrapper
    return decorador

@login_required
@require_GET
def inicio(request):
    return render(request,'core/inicio.html',{
        'total_lotes':Lote.objects.count(),
        'lotes_abiertos':Lote.objects.filter(estado='ABIERTO').count(),
        'total_pesajes':Pesaje.objects.count(),
        'ultimos':Lote.objects.select_related('material','proveedor').all()[:7],
        'puede_registrar':tiene_rol(request.user,'Operario','Jefatura'),
        'puede_exportar':tiene_rol(request.user,'Jefatura')})

@requiere_rol('Operario','Jefatura','TI')
@require_GET
def listar_lotes(request):
    lotes=Lote.objects.select_related('material','proveedor','turno','creado_por').all()
    consulta=request.GET.get('q','').strip()[:100]
    estado=request.GET.get('estado','')
    if consulta: lotes=lotes.filter(Q(codigo__icontains=consulta)|Q(proveedor__nombre__icontains=consulta)|Q(material__codigo__icontains=consulta))
    if estado in ('ABIERTO','CERRADO'): lotes=lotes.filter(estado=estado)
    return render(request,'core/lotes.html',{'lotes':lotes[:300], 'q':consulta,'estado':estado,'puede_registrar':tiene_rol(request.user,'Operario','Jefatura')})

@requiere_rol('Operario','Jefatura')
@require_http_methods(['GET','POST'])
def nuevo_lote(request):
    form=LoteForm(request.POST or None,initial={'fecha':timezone.localdate()})
    if request.method=='POST' and form.is_valid():
        try:
            lote=crear_lote(form=form,usuario=request.user)
        except (ValidationError,ValueError) as exc:
            form.add_error(None,str(exc))
        else:
            messages.success(request,f'Lote {lote.codigo} registrado correctamente.')
            return redirect('lote_detalle',pk=lote.pk)
    return render(request,'core/formulario.html',{'form':form,'titulo':'Registrar recepción','descripcion':'El peso ingresado corresponde al pesaje inicial de la materia prima.'})

@requiere_rol('Operario','Jefatura','TI')
@require_GET
def detalle_lote(request,pk):
    lote=get_object_or_404(Lote.objects.select_related('material','proveedor','turno','creado_por'),pk=pk)
    return render(request,'core/detalle.html',{'lote':lote,
        'pesajes':lote.pesajes.select_related('maquina','registrado_por'),
        'siguiente':siguiente_etapa(lote),
        'puede_registrar':tiene_rol(request.user,'Operario','Jefatura'),
        'puede_corregir':tiene_rol(request.user,'Jefatura'),
        'bloques':lote.pallet.bloques.all() if lote.material.codigo=='EPS' and hasattr(lote,'pallet') else []})

@requiere_rol('Operario','Jefatura')
@require_http_methods(['GET','POST'])
def nuevo_pesaje(request,pk):
    lote=get_object_or_404(Lote.objects.select_related('material'),pk=pk)
    etapa=siguiente_etapa(lote)
    if lote.material.codigo=='EPS':return redirect('nuevo_bloque',pk=pk)
    if not etapa:return redirect('lote_detalle',pk=pk)
    form=PesajeForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        try:
            registrar_pesaje(lote_id=lote.pk,etapa=etapa,kilos=form.cleaned_data['kilos'],usuario=request.user,
                maquina=form.cleaned_data['maquina'],observaciones=form.cleaned_data['observaciones'])
        except (ValidationError,ValueError) as exc:
            form.add_error(None,str(exc))
        else:
            messages.success(request,'Pesaje guardado y trazabilidad actualizada.')
            return redirect('lote_detalle',pk=lote.pk)
    return render(request,'core/formulario.html',{'form':form,'titulo':f'Pesaje: {etapa.title()}','descripcion':f'Lote {lote.codigo} · Todos los pesos en kilogramos.'})

@requiere_rol('Operario','Jefatura')
@require_http_methods(['GET','POST'])
def nuevo_bloque(request,pk):
    lote=get_object_or_404(Lote.objects.select_related('material'),pk=pk)
    if lote.material.codigo!='EPS' or lote.estado=='CERRADO':return redirect('lote_detalle',pk=pk)
    form=BloqueForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        try:
            registrar_bloque(lote_id=lote.pk,numero=form.cleaned_data['numero'],kilos=form.cleaned_data['kilos'],usuario=request.user)
        except (ValidationError,ValueError) as exc:
            form.add_error(None,str(exc))
        else:
            messages.success(request,'Bloque EPS registrado. El pallet se consolida al completar el objetivo.')
            return redirect('lote_detalle',pk=lote.pk)
    return render(request,'core/formulario.html',{'form':form,'titulo':'Registrar bloque EPS','descripcion':f'Lote {lote.codigo} · Pallet de 9 bloques (supuesto pendiente de aprobación del cliente).'})

@requiere_rol('Jefatura')
@require_http_methods(['GET','POST'])
def corregir(request,pk):
    pesaje=get_object_or_404(Pesaje.objects.select_related('lote'),pk=pk)
    form=CorreccionForm(request.POST or None,initial={'kilos':pesaje.kilos})
    if request.method=='POST' and form.is_valid():
        try:
            corregir_pesaje(pesaje_id=pesaje.pk,kilos=form.cleaned_data['kilos'],motivo=form.cleaned_data['motivo'],usuario=request.user)
        except (ValidationError,ValueError) as exc:
            form.add_error(None,str(exc))
        else:
            messages.success(request,'Corrección guardada con auditoría del valor anterior.')
            return redirect('lote_detalle',pk=pesaje.lote_id)
    return render(request,'core/formulario.html',{'form':form,'titulo':'Corregir pesaje','descripcion':f'{pesaje.lote.codigo} · {pesaje.get_etapa_display()} · Antes: {pesaje.kilos} kg'})

def excel_seguro(v):
    if isinstance(v,str) and v.lstrip()[:1] in ('=','+','-','@','\t','\r','\n'):
        return "'" + v
    return v

@requiere_rol('Jefatura')
@require_GET
def exportar_excel(request):
    lotes=Lote.objects.select_related('material','proveedor','turno','creado_por').prefetch_related('pesajes').order_by('fecha','codigo')
    wb=Workbook();ws=wb.active;ws.title='Producción GreenSpot'
    ws.append(['Código de lote','Fecha','Material','Proveedor','Turno','Recepción (kg)','Triturado (kg)','Extrusión (kg)','Compactado EPS (kg)','Merma (kg)','Merma (%)','Estado'])
    for lote in lotes:
        pesos={p.etapa:p.kilos for p in lote.pesajes.all()}
        fila=[lote.codigo,lote.fecha.isoformat(),lote.material.codigo,lote.proveedor.nombre,lote.turno.nombre,
            pesos.get('RECEPCION'),pesos.get('TRITURADO'),pesos.get('EXTRUSION'),pesos.get('COMPACTADO'),lote.merma_kg(),lote.merma_porcentaje(),lote.estado]
        ws.append([excel_seguro(valor) for valor in fila])
    ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
    for celda in ws[1]: celda.font=Font(bold=True,color='FFFFFF');celda.fill=PatternFill('solid',fgColor='146B45')
    for columna in ws.columns:
        letra=columna[0].column_letter
        ws.column_dimensions[letra].width=min(max(max(len(str(c.value or '')) for c in columna)+3,14),38)
    data=BytesIO();wb.save(data)
    respuesta=HttpResponse(data.getvalue(),content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    respuesta['Content-Disposition']='attachment; filename="greenspot_produccion.xlsx"'
    return respuesta

@requiere_rol('Operario','Jefatura','TI')
@require_GET
def codigo_qr(request,pk):
    import qrcode
    lote=get_object_or_404(Lote,pk=pk)
    url=request.build_absolute_uri(f'/lotes/{lote.pk}/')
    imagen=qrcode.make(url)
    salida=BytesIO();imagen.save(salida,format='PNG')
    return HttpResponse(salida.getvalue(),content_type='image/png')

@requiere_rol('Operario','Jefatura','TI')
@require_GET
def escanear_qr(request):
    return render(request,'core/escanear.html')
