"""Pruebas para ejecutar con: python manage.py test"""
from datetime import date
from decimal import Decimal
from io import BytesIO
from urllib.parse import parse_qs, urlparse

from django.contrib.auth.models import Group,User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from openpyxl import load_workbook
from .forms import LoteForm
from .models import BloqueEPS, Correccion, CorreccionBloqueEPS, EventoPendiente, Lote, Maquina, Material, Pesaje, Proveedor, Turno
from .services import crear_lote,registrar_bloque,registrar_pesaje,corregir_bloque,corregir_pesaje,siguiente_etapa

class BaseGreenSpot(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.operario=User.objects.create_user(username='operario',password='ContrasenaSegura012!')
        cls.jefa=User.objects.create_user(username='jefatura',password='ContrasenaSegura012!')
        cls.ti=User.objects.create_user(username='ti',password='ContrasenaSegura012!')
        cls.sinrol=User.objects.create_user(username='invitado',password='ContrasenaSegura012!')
        g,_=Group.objects.get_or_create(name='Operario');cls.operario.groups.add(g)
        g,_=Group.objects.get_or_create(name='Jefatura');cls.jefa.groups.add(g)
        g,_=Group.objects.get_or_create(name='TI');cls.ti.groups.add(g)
        cls.hdpe=Material.objects.create(codigo='HDPE',nombre='Alta densidad')
        cls.eps=Material.objects.create(codigo='EPS',nombre='Plumavit')
        cls.proveedor=Proveedor.objects.create(nombre='Proveedor de prueba')
        cls.turno=Turno.objects.create(nombre='Día')
        cls.maquina=Maquina.objects.create(nombre='Molino')
    def alta(self,material=None,peso='1000.000'):
        form=LoteForm(data={'material':(material or self.hdpe).pk,'proveedor':self.proveedor.pk,'turno':self.turno.pk,'fecha':'2026-11-18','observaciones':'Prueba académica','peso_inicial':peso})
        assert form.is_valid(),form.errors
        return crear_lote(form=form,usuario=self.operario)

class ReglasNegocioTest(BaseGreenSpot):
    def test_alta_crea_lote_recepcion_y_auditoria(self):
        lote=self.alta()
        self.assertEqual(lote.codigo,f'LOTE-{lote.pk:06d}')
        self.assertEqual(lote.peso_inicial(),Decimal('1000.000'))
        self.assertEqual(lote.pesajes.count(),1)
        self.assertEqual(EventoPendiente.objects.count(),1)
        self.assertEqual(siguiente_etapa(lote),'TRITURADO')
    def test_codigos_automaticos_son_unicos(self):
        primero=self.alta()
        segundo=self.alta()
        self.assertNotEqual(primero.codigo,segundo.codigo)
    def test_secuencia_y_merma_correcta(self):
        lote=self.alta()
        registrar_pesaje(lote_id=lote.pk,etapa='TRITURADO',kilos=Decimal('910'),usuario=self.operario)
        registrar_pesaje(lote_id=lote.pk,etapa='EXTRUSION',kilos=Decimal('820'),usuario=self.operario)
        lote.refresh_from_db()
        self.assertEqual(lote.merma_kg(),Decimal('180'))
        self.assertEqual(lote.merma_porcentaje(),Decimal('18.00'))
        self.assertEqual(lote.estado,'CERRADO')
        self.assertEqual(EventoPendiente.objects.count(),3)
    def test_peso_negativo_rechazado(self):
        lote=self.alta()
        with self.assertRaises(ValidationError): registrar_pesaje(lote_id=lote.pk,etapa='TRITURADO',kilos=Decimal('-5'),usuario=self.operario)
        self.assertEqual(lote.pesajes.count(),1)
    def test_peso_superior_a_anterior_rechazado(self):
        lote=self.alta()
        with self.assertRaises(ValidationError):registrar_pesaje(lote_id=lote.pk,etapa='TRITURADO',kilos=Decimal('1050'),usuario=self.operario)
    def test_salto_de_etapa_rechazado(self):
        lote=self.alta()
        with self.assertRaises(ValidationError):registrar_pesaje(lote_id=lote.pk,etapa='EXTRUSION',kilos=Decimal('800'),usuario=self.operario)
    def test_doble_registro_de_etapa_rechazado(self):
        lote=self.alta()
        registrar_pesaje(lote_id=lote.pk,etapa='TRITURADO',kilos=Decimal('900'),usuario=self.operario)
        with self.assertRaises(ValidationError):registrar_pesaje(lote_id=lote.pk,etapa='TRITURADO',kilos=Decimal('900'),usuario=self.operario)
        self.assertEqual(lote.pesajes.count(),2)
    def test_eps_suma_nueve_bloques_y_cierra(self):
        lote=self.alta(material=self.eps)
        for _ in range(9):registrar_bloque(lote_id=lote.pk,kilos=Decimal('30'),usuario=self.operario,maquina=self.maquina)
        lote.refresh_from_db()
        self.assertEqual(lote.estado,'CERRADO')
        self.assertEqual(lote.peso_final(),Decimal('270'))
        self.assertEqual(lote.pallet.bloques.count(),9)
        self.assertEqual(list(lote.pallet.bloques.values_list('numero',flat=True)),list(range(1,10)))
    def test_numero_bloque_se_asigna_automaticamente(self):
        lote=self.alta(material=self.eps)
        primero=registrar_bloque(lote_id=lote.pk,kilos=Decimal('20'),usuario=self.operario,maquina=self.maquina)
        segundo=registrar_bloque(lote_id=lote.pk,kilos=Decimal('20'),usuario=self.operario,maquina=self.maquina)
        self.assertEqual((primero.numero,segundo.numero),(1,2))
    def test_eps_no_supera_peso_entrada(self):
        lote=self.alta(material=self.eps,peso='50')
        with self.assertRaises(ValidationError):registrar_bloque(lote_id=lote.pk,kilos=Decimal('55'),usuario=self.operario,maquina=self.maquina)
    def test_corregir_bloque_actualiza_total_y_audita(self):
        lote=self.alta(material=self.eps,peso='200')
        for _ in range(9):
            registrar_bloque(lote_id=lote.pk,kilos=Decimal('10'),usuario=self.operario,maquina=self.maquina)
        bloque=lote.pallet.bloques.get(numero=1)
        corregir_bloque(
            bloque_id=bloque.pk,
            kilos=Decimal('12'),
            motivo='Se corrigió el peso registrado por error.',
            usuario=self.jefa,
        )
        bloque.refresh_from_db()
        self.assertEqual(bloque.kilos,Decimal('12'))
        correccion=CorreccionBloqueEPS.objects.get(bloque=bloque)
        self.assertEqual(correccion.kilos_anteriores,Decimal('10'))
        self.assertEqual(correccion.kilos_nuevos,Decimal('12'))
        self.assertEqual(lote.pesajes.get(etapa='COMPACTADO').kilos,Decimal('92'))
    def test_corregir_bloque_no_supera_peso_recibido(self):
        lote=self.alta(material=self.eps,peso='100')
        for _ in range(9):
            registrar_bloque(lote_id=lote.pk,kilos=Decimal('10'),usuario=self.operario,maquina=self.maquina)
        bloque=lote.pallet.bloques.get(numero=1)
        with self.assertRaises(ValidationError):
            corregir_bloque(
                bloque_id=bloque.pk,
                kilos=Decimal('21'),
                motivo='Se corrige el peso del bloque.',
                usuario=self.jefa,
            )
        bloque.refresh_from_db()
        self.assertEqual(bloque.kilos,Decimal('10'))
        self.assertFalse(CorreccionBloqueEPS.objects.filter(bloque=bloque).exists())
    def test_correccion_audita_antes_despues(self):
        lote=self.alta()
        pesaje=registrar_pesaje(lote_id=lote.pk,etapa='TRITURADO',kilos=Decimal('900'),usuario=self.operario)
        corregir_pesaje(pesaje_id=pesaje.pk,kilos=Decimal('870'),motivo='Error en digitación del peso',usuario=self.jefa)
        pesaje.refresh_from_db()
        self.assertEqual(pesaje.kilos,Decimal('870'))
        self.assertEqual(Correccion.objects.get(pesaje=pesaje).kilos_anteriores,Decimal('900'))

class VistasYPermisosTest(BaseGreenSpot):
    def test_anonimo_redirige_login(self):
        self.assertEqual(self.client.get(reverse('lotes')).status_code,302)
    def test_entrada_pesaje_anonimo_vuelve_a_la_ruta_despues_del_login(self):
        respuesta=self.client.get(reverse('entrada_pesaje'))
        self.assertEqual(respuesta.status_code,302)
        self.assertEqual(urlparse(respuesta['Location']).path,reverse('login'))
        self.assertEqual(parse_qs(urlparse(respuesta['Location']).query)['next'],[reverse('entrada_pesaje')])
    def test_entrada_pesaje_solo_muestra_lotes_abiertos(self):
        abierto=self.alta()
        cerrado=self.alta()
        Lote.objects.filter(pk=cerrado.pk).update(estado='CERRADO')
        self.client.force_login(self.operario)
        respuesta=self.client.get(reverse('entrada_pesaje'))
        self.assertEqual(respuesta.status_code,200)
        self.assertContains(respuesta,abierto.codigo)
        self.assertNotContains(respuesta,cerrado.codigo)
        self.assertContains(respuesta,reverse('pesaje_nuevo',args=[abierto.pk]))
    def test_entrada_pesaje_envia_eps_al_formulario_de_bloque(self):
        lote=self.alta(material=self.eps)
        self.client.force_login(self.operario)
        respuesta=self.client.get(reverse('entrada_pesaje'))
        self.assertContains(respuesta,reverse('nuevo_bloque',args=[lote.pk]))
    def test_usuario_sin_rol_no_puede_abrir_entrada_pesaje(self):
        self.client.force_login(self.sinrol)
        self.assertEqual(self.client.get(reverse('entrada_pesaje')).status_code,403)
    def test_menu_resalta_la_seccion_actual(self):
        lote=self.alta()
        self.client.force_login(self.operario)
        paginas=[
            (reverse('inicio'),reverse('inicio')),
            (reverse('lotes'),reverse('lotes')),
            (reverse('lote_detalle',args=[lote.pk]),reverse('lotes')),
            (reverse('entrada_pesaje'),reverse('lotes')),
            (reverse('escanear_qr'),reverse('escanear_qr')),
            (reverse('lote_nuevo'),reverse('lote_nuevo')),
        ]
        for pagina,enlace_activo in paginas:
            with self.subTest(pagina=pagina):
                respuesta=self.client.get(pagina)
                self.assertEqual(respuesta.status_code,200)
                self.assertContains(
                    respuesta,
                    f'href="{enlace_activo}" class="nav-link" aria-current="page"',
                )
                self.assertEqual(respuesta.content.count(b'aria-current="page"'),1)
    def test_operario_crea_lote_por_formulario(self):
        self.client.force_login(self.operario)
        pagina=self.client.get(reverse('lote_nuevo'))
        self.assertNotIn('codigo',pagina.context['form'].fields)
        resp=self.client.post(reverse('lote_nuevo'),{'material':self.hdpe.pk,'proveedor':self.proveedor.pk,'turno':self.turno.pk,'fecha':'2026-11-18','peso_inicial':'500.000','observaciones':''})
        self.assertEqual(resp.status_code,302)
        lote=Lote.objects.get()
        self.assertEqual(lote.codigo,f'LOTE-{lote.pk:06d}')
    def test_usuario_sin_rol_no_puede_crear(self):
        self.client.force_login(self.sinrol)
        self.assertEqual(self.client.get(reverse('lote_nuevo')).status_code,403)
    def test_operario_no_exporta(self):
        self.client.force_login(self.operario)
        self.assertEqual(self.client.get(reverse('exportar_excel')).status_code,403)
    def test_bloque_eps_requiere_maquina_y_la_exporta(self):
        lote=self.alta(material=self.eps)
        self.client.force_login(self.operario)
        url=reverse('nuevo_bloque',args=[lote.pk])
        pagina=self.client.get(url)
        self.assertNotIn('numero',pagina.context['form'].fields)
        datos={'kilos':'20.000'}
        respuesta=self.client.post(url,datos)
        self.assertEqual(respuesta.status_code,200)
        self.assertEqual(lote.pallet.bloques.count(),0)
        datos['maquina']=self.maquina.pk
        respuesta=self.client.post(url,datos)
        self.assertEqual(respuesta.status_code,302)
        bloque=lote.pallet.bloques.get(numero=1)
        self.assertEqual(bloque.maquina,self.maquina)
        maquina_dos=Maquina.objects.create(nombre='Prensa EPS')
        datos.update({'kilos':'20.000','maquina':maquina_dos.pk})
        self.assertEqual(self.client.post(url,datos).status_code,302)
        self.client.force_login(self.jefa)
        respuesta=self.client.get(reverse('exportar_excel'))
        self.assertEqual(respuesta.status_code,200)
        libro=load_workbook(BytesIO(respuesta.content),read_only=True)
        self.assertEqual(libro.sheetnames,['Producción HDPE-LDPE','Producción EPS'])
        self.assertEqual(libro['Producción HDPE-LDPE'].max_row,1)
        hoja=libro['Producción EPS']
        encabezados=[celda.value for celda in hoja[1]]
        fila=next(hoja.iter_rows(min_row=2,values_only=True))
        valores=dict(zip(encabezados,fila))
        self.assertEqual(float(valores['Peso total EPS (kg)']),40)
        self.assertEqual(valores['Bloques EPS registrados'],2)
        self.assertEqual(valores['Máquinas usadas EPS'],'Molino, Prensa EPS')
        self.assertIsNone(valores['Merma final (kg)'])
        self.assertIsNone(valores['Merma final (%)'])
        self.assertNotIn('Merma de triturado (kg)',encabezados)
        self.assertNotIn('Merma de extrusión (kg)',encabezados)
        self.assertNotIn('Merma de compactado EPS (kg)',encabezados)
        for _ in range(7):
            registrar_bloque(lote_id=lote.pk,kilos=Decimal('20'),usuario=self.operario,maquina=maquina_dos)
        respuesta=self.client.get(reverse('exportar_excel'))
        hoja=load_workbook(BytesIO(respuesta.content),read_only=True)['Producción EPS']
        fila=next(
            fila
            for fila in hoja.iter_rows(min_row=2,values_only=True)
            if fila[encabezados.index('Código de lote')]==lote.codigo
        )
        valores=dict(zip(encabezados,fila))
        self.assertEqual(float(valores['Peso total EPS (kg)']),180)
        self.assertEqual(valores['Bloques EPS registrados'],9)
        self.assertEqual(float(valores['Merma final (kg)']),820)
        self.assertEqual(float(valores['Merma final (%)']),82)
    def test_jefatura_exporta_excel(self):
        lote=self.alta()
        registrar_pesaje(lote_id=lote.pk,etapa='TRITURADO',kilos=Decimal('900'),usuario=self.operario,maquina=self.maquina)
        maquina_final=Maquina.objects.create(nombre='Extrusora')
        registrar_pesaje(lote_id=lote.pk,etapa='EXTRUSION',kilos=Decimal('800'),usuario=self.operario,maquina=maquina_final)
        self.client.force_login(self.jefa)
        resp=self.client.get(reverse('exportar_excel'))
        self.assertEqual(resp.status_code,200)
        self.assertEqual(resp.content[:2],b'PK')
        libro=load_workbook(BytesIO(resp.content),read_only=True)
        self.assertEqual(libro.sheetnames,['Producción HDPE-LDPE','Producción EPS'])
        hoja=libro['Producción HDPE-LDPE']
        encabezados=[celda.value for celda in hoja[1]]
        fila=next(hoja.iter_rows(min_row=2,values_only=True))
        valores=dict(zip(encabezados,fila))
        self.assertEqual(valores['Máquina de triturado'],'Molino')
        self.assertEqual(valores['Máquina de extrusión'],'Extrusora')
        self.assertEqual(float(valores['Merma final (kg)']),200)
        self.assertAlmostEqual(valores['Merma final (%)'],20)
        self.assertNotIn('Merma de triturado (kg)',encabezados)
        self.assertNotIn('Merma de extrusión (kg)',encabezados)
    def test_operario_no_corrige_pesaje(self):
        lote=self.alta()
        self.client.force_login(self.operario)
        self.assertEqual(self.client.get(reverse('corregir_pesaje',args=[lote.pesajes.first().pk])).status_code,403)
    def test_jefatura_y_ti_pueden_corregir_bloque_eps(self):
        lote=self.alta(material=self.eps)
        bloque=registrar_bloque(lote_id=lote.pk,kilos=Decimal('20'),usuario=self.operario,maquina=self.maquina)
        url=reverse('corregir_bloque',args=[bloque.pk])
        self.client.force_login(self.ti)
        self.assertEqual(self.client.get(url).status_code,200)
        self.client.force_login(self.operario)
        self.assertEqual(self.client.get(url).status_code,403)
        self.client.force_login(self.jefa)
        respuesta=self.client.post(url,{'kilos':'22','motivo':'Ajuste por error de digitación.'})
        self.assertEqual(respuesta.status_code,302)
        bloque.refresh_from_db()
        self.assertEqual(bloque.kilos,Decimal('22'))
    def test_qr_es_png(self):
        lote=self.alta()
        self.client.force_login(self.operario)
        respuesta=self.client.get(reverse('lote_qr',args=[lote.pk]))
        self.assertEqual(respuesta.status_code,200)
        self.assertTrue(respuesta.content.startswith(b'\x89PNG'))
    def test_qr_fijo_de_planta_es_png(self):
        self.client.force_login(self.operario)
        respuesta=self.client.get(reverse('codigo_qr_pesaje'))
        self.assertEqual(respuesta.status_code,200)
        self.assertEqual(respuesta['Content-Type'],'image/png')
        self.assertTrue(respuesta.content.startswith(b'\x89PNG'))
    def test_login_post_cuenta_valida(self):
        self.assertTrue(self.client.login(username='operario',password='ContrasenaSegura012!'))
        self.assertEqual(self.client.get(reverse('inicio')).status_code,200)
