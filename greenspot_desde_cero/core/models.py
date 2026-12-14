import uuid
from decimal import Decimal
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Sum

POSITIVO = MinValueValidator(Decimal('0.001'))
class Material(models.Model):
    codigo = models.CharField(max_length=8, unique=True)
    nombre = models.CharField(max_length=90)
    def __str__(self): return f'{self.codigo} – {self.nombre}'

class Proveedor(models.Model):
    nombre = models.CharField(max_length=120, unique=True)
    def __str__(self): return self.nombre

class Turno(models.Model):
    nombre = models.CharField(max_length=40, unique=True)
    def __str__(self): return self.nombre

class Maquina(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    def __str__(self): return self.nombre

class Lote(models.Model):
    ESTADOS = [('ABIERTO','Abierto'),('CERRADO','Cerrado')]
    codigo = models.CharField(max_length=60, unique=True)
    material = models.ForeignKey(Material, on_delete=models.PROTECT)
    proveedor = models.ForeignKey(Proveedor,on_delete=models.PROTECT)
    turno = models.ForeignKey(Turno,on_delete=models.PROTECT)
    fecha = models.DateField()
    estado = models.CharField(max_length=10, choices=ESTADOS, default='ABIERTO')
    observaciones = models.TextField(max_length=1000, blank=True)
    creado_por = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    creado_en = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['-creado_en']
        indexes = [models.Index(fields=['fecha']), models.Index(fields=['estado','fecha'])]
    def __str__(self): return self.codigo
    def peso_inicial(self):
        p = self.pesajes.filter(etapa='RECEPCION').first()
        return p.kilos if p else None
    def peso_final(self):
        p = self.pesajes.exclude(etapa='RECEPCION').order_by('-fecha','-id').first()
        return p.kilos if p else None
    def merma_kg(self):
        a,b=self.peso_inicial(),self.peso_final()
        return (a-b) if a is not None and b is not None else None
    def merma_porcentaje(self):
        a,merma=self.peso_inicial(),self.merma_kg()
        return ((merma / a) * Decimal(100)).quantize(Decimal('0.01')) if a and merma is not None else None

class Pesaje(models.Model):
    ETAPAS = [('RECEPCION','Recepción'),('TRITURADO','Triturado'),('EXTRUSION','Extrusión'),('COMPACTADO','Compactado EPS')]
    lote = models.ForeignKey(Lote,on_delete=models.CASCADE,related_name='pesajes')
    etapa = models.CharField(max_length=15,choices=ETAPAS)
    kilos = models.DecimalField(max_digits=12,decimal_places=3,validators=[POSITIVO])
    maquina = models.ForeignKey(Maquina,on_delete=models.PROTECT,null=True,blank=True)
    observaciones = models.CharField(max_length=1000,blank=True)
    registrado_por = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    fecha = models.DateTimeField(auto_now_add=True)
    id_operacion = models.UUIDField(default=uuid.uuid4,unique=True,editable=False)
    class Meta:
        ordering = ['fecha','id']
        constraints = [models.UniqueConstraint(fields=['lote','etapa'],name='un_pesaje_por_lote_etapa')]
        indexes = [models.Index(fields=['lote','fecha'])]
    def __str__(self): return f'{self.lote.codigo} – {self.etapa}: {self.kilos} kg'

class PalletEPS(models.Model):
    lote = models.OneToOneField(Lote,on_delete=models.CASCADE,related_name='pallet')
    objetivo_bloques = models.PositiveSmallIntegerField(default=9)
    def total(self): return self.bloques.aggregate(total=Sum('kilos'))['total'] or Decimal('0')
    def cantidad(self): return self.bloques.count()
    def __str__(self): return f'Pallet EPS – {self.lote.codigo}'

class BloqueEPS(models.Model):
    pallet = models.ForeignKey(PalletEPS,on_delete=models.CASCADE,related_name='bloques')
    numero = models.PositiveSmallIntegerField()
    kilos = models.DecimalField(max_digits=12,decimal_places=3,validators=[POSITIVO])
    maquina = models.ForeignKey(Maquina,on_delete=models.PROTECT,null=True,blank=True)
    registrado_por = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    fecha = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering=['numero']
        constraints=[models.UniqueConstraint(fields=['pallet','numero'],name='numero_bloque_unico_por_pallet')]

class Correccion(models.Model):
    pesaje = models.ForeignKey(Pesaje,on_delete=models.PROTECT,related_name='correcciones')
    kilos_anteriores = models.DecimalField(max_digits=12,decimal_places=3)
    kilos_nuevos = models.DecimalField(max_digits=12,decimal_places=3)
    motivo = models.CharField(max_length=500)
    realizado_por = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    fecha = models.DateTimeField(auto_now_add=True)

class CorreccionBloqueEPS(models.Model):
    bloque = models.ForeignKey(BloqueEPS,on_delete=models.PROTECT,related_name='correcciones')
    kilos_anteriores = models.DecimalField(max_digits=12,decimal_places=3)
    kilos_nuevos = models.DecimalField(max_digits=12,decimal_places=3)
    motivo = models.CharField(max_length=500)
    realizado_por = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    fecha = models.DateTimeField(auto_now_add=True)

class EventoPendiente(models.Model):
    id_evento = models.UUIDField(default=uuid.uuid4,unique=True,editable=False)
    tipo = models.CharField(max_length=60)
    contenido = models.JSONField()
    creado_en = models.DateTimeField(auto_now_add=True)
    enviado_en = models.DateTimeField(null=True,blank=True)
    class Meta:
        ordering=['creado_en']
        indexes=[models.Index(fields=['enviado_en','creado_en'])]
