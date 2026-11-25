# Preguntas y respuestas para defender GreenSpot

**¿Qué problema resuelve?** Reemplaza la transcripción manual de pesajes en papel/Excel por registros centralizados con trazabilidad de lote, etapa, fecha y usuario.

**¿Por qué Django?** Integra autenticación, ORM, validaciones, vistas y administración, agilizando el desarrollo de un prototipo web con roles definidos.

**¿Para qué sirve PostgreSQL?** Para almacenar de forma relacional lotes, catálogos, proveedores y registros con claves foráneas, transacciones y restricciones de integridad.

**¿Para qué sirve MongoDB?** Como almacenamiento documental de eventos de auditoría; en este diseño, un outbox SQL conserva los eventos mientras Mongo no esté disponible.

**¿Qué es la normalización?** Organizar datos para evitar redundancia y anomalías. Los datos maestros de materiales, proveedores, turnos y máquinas se almacenan separados y se referencian por claves foráneas.

**¿Cómo se calcula la merma?** Peso inicial menos peso de la última etapa. El porcentaje se calcula dividiendo esa diferencia por el inicial y multiplicando por 100. Ejemplo: 1000 → 820 kg = 180 kg y 18 %.

**¿Qué pasa con un valor negativo?** Se rechaza en formulario y en la función de negocio; no se debe guardar.

**¿Cómo se evita acceso no autorizado?** Login obligatorio y control de grupo del lado servidor. Un operario no puede exportar Excel ni corregir pesajes, incluso modificando la URL manualmente.

**¿Qué ocurre si un operario repite la etapa?** La lógica valida el orden y la base impone una restricción única por lote/etapa.

**¿Qué garantiza un QR?** Permite abrir la ficha de un lote, pero no reemplaza la autenticación ni concede permisos por sí solo.

**¿Por qué no afirmar que está validado con GreenSpot?** Porque el diseño inicial y las pruebas automáticas no reemplazan la aceptación de los operarios/jefatura ni los resultados en planta.

**¿Cuáles son las limitaciones?** Falta validación de reglas EPS, formato Excel exacto, estimaciones históricas, pruebas de carga y seguridad de producción.
