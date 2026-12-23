# Decisiones sobre puntos no definidos

Los documentos del proyecto dejan algunos puntos sin definir. `docs/especificacion_ui.md` pide preguntar en esos casos; mientras no hay respuesta, se tomó un criterio y se dejó aquí por escrito, con su motivo, para poder mencionarlo y cambiarlo si hace falta.

Estado: **Aplicada** si el código ya la implementa, **Pendiente** si se aplicará al construir esa función.

| # | Punto no definido | Decisión | Por qué | Estado |
| --- | --- | --- | --- | --- |
| D1 | El `iframe` no puede mandar el header `X-User-Id`; ¿cómo se autoriza el HTML del reporte? | El front pide el HTML con `fetch` y el header, y lo muestra con `<iframe srcDoc>`. El back exige `X-User-Id` y se elimina el parámetro `usuario_id` de la URL. | Es la opción más simple. No cambia el contrato de otras rutas ni agrega tokens o tablas. | Aplicada (ISS-02) |
| D2 | ¿Qué cliente puede ver un reporte? | El dueño del workspace del reporte, o un cliente invitado a **al menos un espacio, abierto o cerrado,** que use ese reporte. | Los docs dicen "invitado a un espacio que use ese reporte" sin distinguir estatus. Un espacio cerrado sigue siendo consultable. | Aplicada (ISS-02) |
| D3 | Orden de validaciones cuando varias fallan | `401`, luego `404`, luego `403`, luego `422`, luego `409`. | Es el orden natural y coincide con la tabla de códigos de `reglas_negocio.md`. | Aplicada (reportes, mensajes, cerrar, invitar y quitar) |
| D4 | ¿Se puede invitar, quitar o cerrar en un espacio ya cerrado? | Invitar y quitar **sí**. Cerrar uno ya cerrado responde `409`. Las acciones del dueño siguen visibles. | Los docs solo bloquean escribir mensajes en espacios cerrados. No se agregan restricciones que no están. | Aplicada |
| D5 | Validación del texto de un mensaje | Se recorta con `strip`, mínimo 1 y máximo 2000 caracteres. Si no cumple, `422`. | `422` ya es el código de datos de entrada inválidos. El límite evita mensajes enormes. | Aplicada |
| D6 | Al quitar a un cliente, ¿qué pasa con sus mensajes? | Se conservan. | Son parte del historial de la conversación. Quien ya no es participante deja de leerlos. | Aplicada |
| D7 | ¿El `id` de la respuesta de invitar es del usuario o de la invitación? | El `id` del usuario invitado. | La tabla `espacio_invitados` no tiene un id propio; su llave es (`espacio_id`, `usuario_id`). | Aplicada |
| D8 | ¿`HH:mm` va en hora local o en UTC? | Hora local del navegador. | Las fechas se guardan en UTC y se convierten al mostrarlas. | Aplicada |
| D9 | ¿Qué hace la recarga de mensajes cada 10 s si un ciclo falla? | Sigue intentando en el siguiente ciclo y conserva los mensajes ya cargados; muestra el error con `.error`. | Evita perder la conversación por un fallo de red puntual. | Aplicada |
| D10 | ¿Cómo se alinean los mensajes propios (derecha) y ajenos (izquierda)? | Con un estilo en línea (`textAlign`) en cada mensaje. | `styles.css` no define clases para mensajes y el doc pide no agregar librerías ni estilos nuevos. | Aplicada |
| D11 | Espaciado entre la caja de escribir, el selector de invitar y la sección Acciones del dueño | Márgenes mínimos en línea (8 px bajo los campos, 28 px antes de las acciones). | Sin ellos los botones quedaban pegados al campo de arriba; no se tocó `styles.css`. | Aplicada |
| D12 | ¿Qué se muestra si falla la red? | El mensaje del servidor o del proxy (por ejemplo `Internal Server Error`) y, si no hay respuesta, "No se pudo conectar con el servidor", siempre con la clase `.error`. | El doc pide un mensaje con `.error`, nunca una pantalla en blanco ni un "Cargando..." infinito. | Aplicada |
| D13 | ¿Qué pasa cuando hay muchos mensajes? | La lista tiene una altura máxima de 320 px con barra de desplazamiento propia. Abre en el mensaje más reciente y sigue a los nuevos solo si el lector ya estaba al final; si subió a leer, no se mueve. Al enviar uno propio baja al final. | El doc no lo define y, sin límite, la tarjeta crecía sin fin y empujaba las acciones del dueño hacia abajo. | Aplicada |

## Qué cambiaría si el evaluador decide distinto

| # | Si la respuesta es otra | Impacto |
| --- | --- | --- |
| D1 | Token firmado en la URL del `iframe` | Cambia `reportes.py` y `api.ts`. El resto de la autorización (D2) se conserva. |
| D2 | Solo espacios abiertos dan acceso al reporte | Una condición más en la consulta de `reportes.py` y un test. |
| D4 | Espacio cerrado bloquea invitar y quitar | Un `409` más en dos rutas y ajustar los botones del front. |
| D6 | Borrar mensajes al quitar al cliente | Un `DELETE` en la misma transacción de quitar. |
| D8 | Mostrar siempre en UTC | Cambia solo el formato de hora en `Espacio.tsx`. |
