# Guía de estudio en español

## Qué es el proyecto

AstraArena convierte telemetría de videojuegos en información operativa. Recibe eventos de partidas, evita duplicados, actualiza características de jugadores, entrena dos modelos de machine learning y muestra riesgos, anomalías y salud del sistema en un panel web.

No es solamente “un modelo de IA”. Es una plataforma completa: API, base de datos, procesos en segundo plano, ML, seguridad, tiempo real, interfaz, contenedores, pruebas y CI.

## Flujo principal

1. Un servicio manda un lote JSON a FastAPI.
2. La API valida tamaño, tipos, jugador, sesión y autorización.
3. La clave de idempotencia evita repetir una operación completa.
4. El checksum evita guardar el mismo evento lógico dos veces.
5. PostgreSQL guarda eventos, resultado del lote y trabajo pendiente en una transacción.
6. Un worker toma el trabajo con bloqueo para que dos workers no procesen lo mismo.
7. Se recalculan nueve características del comportamiento del jugador.
8. Los modelos calculan riesgo de abandono y comportamiento anómalo.
9. Las versiones, métricas, predicciones y alertas quedan registradas.
10. Redis avisa al panel por WebSocket; el panel vuelve a consultar la API para obtener el estado confiable.

## Los dos modelos

- **Churn:** regresión logística. Entrega una probabilidad de que el jugador abandone y permite explicar qué variables empujaron el riesgo hacia arriba o abajo.
- **Anomalías:** Isolation Forest. Busca patrones poco comunes, pero una anomalía no prueba trampa; solo pide revisión.

## Conceptos que debes dominar

- **Idempotencia:** repetir la misma petición produce el mismo resultado, no datos duplicados.
- **Transacción:** los eventos, el lote y el trabajo quedan todos guardados o ninguno.
- **RBAC:** cada rol tiene permisos distintos; un analista no puede entrenar modelos.
- **Feature:** número derivado del comportamiento, por ejemplo sesiones en 30 días o latencia p95.
- **Registry:** historial de versiones de modelos, métricas, esquema y checksum.
- **Drift:** los datos reales cambian y dejan de parecerse a los datos de entrenamiento.
- **Source of truth:** PostgreSQL manda; Redis solo notifica.
- **Fallback:** si la extensión C no compila, la implementación Python conserva la funcionalidad.

## Cómo explicarlo sin exagerar

Di que es una implementación de referencia funcional con datos sintéticos. No digas que procesa millones de eventos si no hiciste una prueba de carga. No presentes las métricas sintéticas como resultados empresariales. La parte profesional es precisamente poder distinguir entre lo que ya funciona y lo que falta validar en producción.

## Orden recomendado para estudiarlo

1. `README.md` para comprender el producto.
2. `backend/astra_arena/tables.py` para ver el modelo de datos.
3. `services/telemetry.py` para idempotencia y validación.
4. `services/jobs.py` y `worker.py` para trabajo asíncrono.
5. `ml/features.py` y `ml/training.py` para ML.
6. `services/models.py` para registro, artefactos y predicciones.
7. `security.py` y `dependencies.py` para autenticación y permisos.
8. `events.py` para Redis/WebSockets.
9. `native/astra_native.c` y `native.py` para C y fallback.
10. `.github/workflows/ci.yml` para las verificaciones automáticas.

Después practica en voz alta las respuestas de [`interview-guide.md`](interview-guide.md).
