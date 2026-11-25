from django.conf import settings
from django.contrib.auth.models import Group,User
from django.core.management.base import BaseCommand, CommandError
from core.models import Maquina,Material,Proveedor,Turno
class Command(BaseCommand):
    help='Crea catálogos y tres cuentas DEMO en desarrollo (requiere contraseña explícita).'
    def add_arguments(self,parser): parser.add_argument('--password',required=True)
    def handle(self,*args,**opts):
        if not settings.DEBUG:raise CommandError('No se permite seed_demo con DEBUG=False.')
        if len(opts['password'])<12:raise CommandError('Usa una contraseña de al menos 12 caracteres.')
        for code,nombre in [('HDPE','Soplado alta densidad'),('LDPE','Rotomoldado baja densidad'),('EPS','Plumavit')]:Material.objects.get_or_create(codigo=code,defaults={'nombre':nombre})
        for name in ['Turno día','Turno noche']:Turno.objects.get_or_create(nombre=name)
        Proveedor.objects.get_or_create(nombre='Proveedor de demostración')
        for name in ['Molino','Extrusora','Compactadora','Corte']:Maquina.objects.get_or_create(nombre=name)
        for username,rol in [('operario_demo','Operario'),('jefatura_demo','Jefatura'),('ti_demo','TI')]:
            grupo,_=Group.objects.get_or_create(name=rol)
            usuario,_=User.objects.get_or_create(username=username)
            usuario.set_password(opts['password'])
            usuario.is_staff=(rol=='TI')
            usuario.save()
            usuario.groups.clear(); usuario.groups.add(grupo)
        self.stdout.write(self.style.SUCCESS('Catálogos y cuentas de demostración creados. Cambia la contraseña antes de usar datos reales.'))
