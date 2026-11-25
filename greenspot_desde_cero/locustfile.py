
import os
from locust import HttpUser, task, between
from locust.exception import StopUser

class UsuarioGreenSpot(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        usuario = os.environ.get("LOCUST_USER")
        clave = os.environ.get("LOCUST_PASSWORD")

        if not usuario or not clave:
            raise RuntimeError(
                "Configura LOCUST_USER y LOCUST_PASSWORD"
            )

        self.client.get(
            "/cuentas/ingresar/",
            name="Pantalla de login"
        )

        csrf = self.client.cookies.get("csrftoken")

        with self.client.post(
            "/cuentas/ingresar/",
            data={
                "username": usuario,
                "password": clave,
                "csrfmiddlewaretoken": csrf,
            },
            headers={
                "Referer": self.host + "/cuentas/ingresar/"
            },
            allow_redirects=False,
            catch_response=True,
            name="Autenticacion"
        ) as respuesta:
            if respuesta.status_code != 302:
                respuesta.failure("Inicio de sesion rechazado")
                raise StopUser()

    @task(3)
    def consultar_panel(self):
        self.client.get("/", name="Panel principal")

    @task(2)
    def consultar_lotes(self):
        self.client.get("/lotes/", name="Listado de lotes")

    @task(1)
    def consultar_trazabilidad(self):
        self.client.get("/lotes/1/", name="Trazabilidad")
