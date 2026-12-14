from django.contrib import admin
from .models import BloqueEPS,Correccion,CorreccionBloqueEPS,EventoPendiente,Lote,Maquina,Material,PalletEPS,Pesaje,Proveedor,Turno
@admin.register(Lote)
class LoteAdmin(admin.ModelAdmin):
    list_display=('codigo','material','proveedor','turno','fecha','estado','creado_por')
    search_fields=('codigo','proveedor__nombre')
    list_filter=('estado','material','fecha')
    readonly_fields=('creado_por','creado_en')
    def save_model(self,request,obj,form,change):
        if not change: obj.creado_por=request.user
        super().save_model(request,obj,form,change)
@admin.register(Pesaje)
class PesajeAdmin(admin.ModelAdmin):
    list_display=('lote','etapa','kilos','registrado_por','fecha')
    readonly_fields=('lote','etapa','kilos','registrado_por','fecha','id_operacion','maquina','observaciones')
    def has_add_permission(self,request):return False
    def has_delete_permission(self,request,obj=None):return False
@admin.register(Correccion)
class CorreccionAdmin(admin.ModelAdmin):
    list_display=('pesaje','kilos_anteriores','kilos_nuevos','realizado_por','fecha')
    def has_add_permission(self,request):return False
    def has_change_permission(self,request,obj=None):return False
    def has_delete_permission(self,request,obj=None):return False
@admin.register(CorreccionBloqueEPS)
class CorreccionBloqueEPSAdmin(admin.ModelAdmin):
    list_display=('bloque','kilos_anteriores','kilos_nuevos','realizado_por','fecha')
    readonly_fields=('bloque','kilos_anteriores','kilos_nuevos','motivo','realizado_por','fecha')
    def has_add_permission(self,request):return False
    def has_change_permission(self,request,obj=None):return False
    def has_delete_permission(self,request,obj=None):return False
@admin.register(BloqueEPS)
class BloqueEPSAdmin(admin.ModelAdmin):
    list_display=('pallet','numero','kilos','maquina','registrado_por','fecha')
    readonly_fields=('pallet','numero','kilos','maquina','registrado_por','fecha')
    def has_add_permission(self,request):return False
    def has_change_permission(self,request,obj=None):return False
    def has_delete_permission(self,request,obj=None):return False
@admin.register(EventoPendiente)
class EventoAdmin(admin.ModelAdmin):
    list_display=('id_evento','tipo','creado_en','enviado_en')
    def has_add_permission(self,request):return False
    def has_change_permission(self,request,obj=None):return False
    def has_delete_permission(self,request,obj=None):return False
admin.site.register([Material,Proveedor,Turno,Maquina,PalletEPS])
