
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import connection, connections, close_old_connections
from django.test import TransactionTestCase

from core.models import (
    Lote, Pesaje, Material, Proveedor, Turno
)
from core.services import registrar_pesaje


class PruebaConcurrencia(TransactionTestCase):

    def setUp(self):
        Usuario = get_user_model()

        self.usuario = Usuario.objects.create_user(
            username="operario_concurrencia",
            password="TemporalPrueba123!"
        )

        material = Material.objects.create(
            codigo="HDPE", nombre="HDPE prueba"
        )

        proveedor = Proveedor.objects.create(
            nombre="Proveedor prueba concurrencia"
        )

        turno = Turno.objects.create(nombre="Dia")

        self.lote = Lote.objects.create(
            codigo="CONC-001",
            material=material,
            proveedor=proveedor,
            turno=turno,
            fecha=date.today(),
            creado_por=self.usuario
        )

        Pesaje.objects.create(
            lote=self.lote,
            etapa="RECEPCION",
            kilos=Decimal("500"),
            registrado_por=self.usuario
        )

    def test_dos_operarios_misma_etapa(self):

        if connection.vendor != "postgresql":
            self.skipTest("Requiere PostgreSQL")

        barrera = Barrier(2)

        def registrar():
            close_old_connections()

            try:
                barrera.wait(timeout=10)

                registrar_pesaje(
                    lote_id=self.lote.pk,
                    etapa="TRITURADO",
                    kilos=Decimal("400"),
                    usuario=self.usuario
                )

                return "guardado"

            except ValidationError:
                return "rechazado"

            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as executor:
            resultados = list(
                executor.map(lambda _: registrar(), range(2))
            )

        print("Resultados:", resultados)

        self.assertCountEqual(
            resultados, ["guardado", "rechazado"]
        )

        self.assertEqual(
            Pesaje.objects.filter(
                lote=self.lote,
                etapa="TRITURADO"
            ).count(),
            1
        )
