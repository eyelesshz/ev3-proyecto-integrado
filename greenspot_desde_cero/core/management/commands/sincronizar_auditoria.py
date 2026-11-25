from django.conf import settings
from django.core.management.base import BaseCommand,CommandError
from django.utils import timezone
from core.models import EventoPendiente
class Command(BaseCommand):
    help='Copia eventos pendientes a MongoDB con upsert idempotente. Ejecutar periódicamente.'
    def handle(self,*args,**kwargs):
        if not settings.MONGO_URI:raise CommandError('Configura MONGO_URI antes de sincronizar.')
        try:
            from pymongo import MongoClient,ASCENDING
            client=MongoClient(settings.MONGO_URI,serverSelectionTimeoutMS=4000)
            client.admin.command('ping')
            coleccion=client[settings.MONGO_DB]['auditoria']
            coleccion.create_index([('id_evento',ASCENDING)],unique=True)
            n=0
            for ev in EventoPendiente.objects.filter(enviado_en__isnull=True).order_by('creado_en')[:500]:
                coleccion.update_one({'id_evento':str(ev.id_evento)},{'$setOnInsert':{'id_evento':str(ev.id_evento),'tipo':ev.tipo,'contenido':ev.contenido,'creado_en':ev.creado_en.isoformat()}},upsert=True)
                ev.enviado_en=timezone.now();ev.save(update_fields=['enviado_en']);n+=1
            client.close()
        except Exception as exc:
            raise CommandError(f'No se pudo enviar auditoría; eventos conservados para reintento. {exc}') from exc
        self.stdout.write(self.style.SUCCESS(f'{n} eventos sincronizados.'))
