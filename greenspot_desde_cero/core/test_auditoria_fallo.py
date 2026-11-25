
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from pymongo.errors import ConnectionFailure

from core.models import EventoPendiente


class PruebaRecuperacionMongo(TestCase):

    @override_settings(
        MONGO_URI="mongodb://127.0.0.1:27018",
        MONGO_DB="greenspot"
    )
    def test_fallo_y_recuperacion(self):

        evento = EventoPendiente.objects.create(
            tipo="prueba_recuperacion",
            contenido={"mensaje": "Prueba AUD-03"}
        )

        # Simular que MongoDB no responde
        with patch("pymongo.MongoClient") as cliente:
            cliente.return_value.admin.command.side_effect = (
                ConnectionFailure("MongoDB no disponible")
            )

            with self.assertRaises(CommandError):
                call_command("sincronizar_auditoria")

        evento.refresh_from_db()

        # PostgreSQL debe conservar el evento
        self.assertIsNone(evento.enviado_en)
        print("Fallo simulado: evento conservado")

        # Simular que MongoDB vuelve a funcionar
        with patch("pymongo.MongoClient") as cliente:
            call_command("sincronizar_auditoria")

            coleccion = (
                cliente.return_value
                .__getitem__.return_value
                .__getitem__.return_value
            )
            self.assertEqual(coleccion.update_one.call_count, 1)

        evento.refresh_from_db()

        self.assertIsNotNone(evento.enviado_en)
        print("Recuperacion simulada: evento enviado")

        self.assertEqual(
            EventoPendiente.objects.filter(
                enviado_en__isnull=True
            ).count(),
            0
        )
