# Evaluación 3 · GreenSpot · Plan de entrega por rúbrica

**Base: Informe 2 del sistema de recepción y procesamiento de plásticos de GreenSpot.**

Diferencia tres estados de evidencia:
1. **Implementado en código:** se puede ubicar una función en este repositorio.
2. **Probado localmente:** se ejecutó una prueba y se conserva su resultado.
3. **Validado con empresa:** un usuario de GreenSpot aceptó el requisito por medio de un registro verificable.

Este repositorio se entrega con código fuente sin validación de ejecución integrada en el entorno del asistente, porque Django no se pudo instalar allí. **No declares las pruebas ejecutadas hasta correrlas tú en el equipo**.

| Criterio rúbrica | Archivo/módulo que apoya | Evidencia que debes reunir para máximo puntaje |
|---|---|---|
| 1. Coherencia interfaz/negocio (5) | templates, views | Mapa de casos de uso con pantallas y capturas de cada flujo; confirmación del cliente |
| 2. Lineamientos estéticos (5) | styles.css | Capturas 360/768/1366 px, accesibilidad y coherencia visual |
| 3. Base de datos (5) | models.py | Migraciones aplicadas en PostgreSQL, diagrama ER actualizado, restricciones e índices |
| 4. Normalización (5) | models.py | Análisis de 1FN-3FN, justificación de catálogos y EXPLAIN ANALYZE |
| 5. Seguridad (5) | auth, services, views | Pruebas de permisos, CSRF, SQLi, XSS, sesiones, HTTPS |
| 6. Equipo (5) | GitHub | Commits verificables, PRs, actas Sprint, bitácora de contribuciones |
| 7. Entorno (10) | README, settings | Instalación repetida por otro integrante y capturas |
| 8. Documentación (5) | README, docs | Manual técnico y de usuario, restauración y mantenimiento |
| 9. Plan de pruebas (10) | docs/MATRIZ_PRUEBAS.csv | Mapa de cobertura completo de casos de uso, bordes y carga |
| 10. Ejecución (10) | tests.py | Salida real manage.py test, capturas, Postman, carga |
| 11. Validación (10) | resultados obtenidos | Análisis de fallos, repetición de pruebas y UAT |
| 12. Comparación (10) | matriz resultados | Esperado vs obtenido, discrepancias y causas |
| 13. Recomendaciones (5) | informe final | Mejoras priorizadas por severidad y esfuerzo |
| 14. Preguntas profesor (5) | docs/PREGUNTAS_DEFENSA.md | Ensayo oral técnico y demo |
| 15. Informe final (5) | Informe 2 + EV3 | Documento final con índice, evidencia e informe de pruebas |

## Orden de avance

- **Bloque A:** instalar, migrar y demostrar login + recepción + pesajes.
- **Bloque B:** ejecutar tests, corregir errores e instalar PostgreSQL.
- **Bloque C:** verificar exportación Excel y auditoría MongoDB, probar roles y seguridad.
- **Bloque D:** obtener retroalimentación del cliente; si no es posible, declarar limitación.
- **Bloque E:** pruebas de carga, evidencias, resultados esperados vs obtenidos, mejoras e informe.

## Pendientes de negocio para consultar a GreenSpot

- ¿El pallet EPS es siempre de 9 bloques? ¿Se permiten pallets incompletos?
- ¿Cómo se calcula el rendimiento esperado según promedios históricos? ¿Hay planilla de referencia?
- ¿Hay más de un pesaje por lote y etapa? ¿Cómo se registra un retrabajo?
- ¿Qué columnas y formatos exactos debe tener Excel? ¿Hay datos confidenciales?
- ¿Qué usuarios pueden corregir y bajo qué justificación?
- ¿Dónde estará alojado el sistema y con qué conectividad en zonas de báscula?
