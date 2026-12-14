from decimal import Decimal
from django import forms
from django.core.exceptions import ValidationError
from .models import BloqueEPS, Lote, Pesaje, POSITIVO

class EstiloFormMixin:
    def _estilos(self):
        for field in self.fields.values():
            field.widget.attrs.setdefault('class','field')

class LoteForm(EstiloFormMixin,forms.ModelForm):
    peso_inicial = forms.DecimalField(label='Peso inicial (kg)', max_digits=12, decimal_places=3, min_value=Decimal('0.001'))
    class Meta:
        model=Lote
        fields=['material','proveedor','turno','fecha','observaciones']
        widgets={'fecha':forms.DateInput(attrs={'type':'date'}),'observaciones':forms.Textarea(attrs={'rows':2})}
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.fields['observaciones'].required=False
        self._estilos()

class PesajeForm(EstiloFormMixin,forms.Form):
    kilos = forms.DecimalField(label='Peso (kg)',max_digits=12,decimal_places=3,min_value=Decimal('0.001'))
    maquina = forms.ModelChoiceField(label='Máquina',queryset=None,required=False)
    observaciones = forms.CharField(required=False,max_length=1000,widget=forms.Textarea(attrs={'rows':2}))
    def __init__(self,*args,**kwargs):
        from .models import Maquina
        super().__init__(*args,**kwargs)
        self.fields['maquina'].queryset=Maquina.objects.all()
        self._estilos()

class BloqueForm(EstiloFormMixin,forms.Form):
    numero = forms.IntegerField(label='Número de bloque',min_value=1,max_value=99)
    kilos = forms.DecimalField(label='Peso (kg)',max_digits=12,decimal_places=3,min_value=Decimal('0.001'))
    maquina = forms.ModelChoiceField(label='Máquina',queryset=None)
    def __init__(self,*args,**kwargs):
        from .models import Maquina
        super().__init__(*args,**kwargs)
        self.fields['maquina'].queryset=Maquina.objects.all()
        self._estilos()

class CorreccionForm(EstiloFormMixin,forms.Form):
    kilos = forms.DecimalField(label='Peso corregido (kg)',max_digits=12,decimal_places=3,min_value=Decimal('0.001'))
    motivo = forms.CharField(label='Motivo de la corrección',max_length=500,min_length=10,widget=forms.Textarea(attrs={'rows':3}))
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self._estilos()
