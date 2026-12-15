# Informe del proyecto: contador de personas mediante Wi‑Fi CSI

**Curso:** Sistemas Embebidos  
**Fecha:** 15 de diciembre de 2026  
**Estado:** Análisis de los sketches proporcionados; funcionamiento físico y precisión no verificados en esta revisión.

## 1. Resumen

El proyecto busca detectar cruces de personas mediante cambios en la señal Wi‑Fi entre dos placas y mostrar un conteo. La propuesta compartida describe un sistema de detección CSI con un emisor y un receptor. Los sketches entregados conservan esa idea general y agregan una página web local para consultar y controlar el conteo.

La implementación actual es adecuada como **prototipo local**, siempre que las placas se conecten y la detección se calibre en el espacio donde se usará. No permite consultar el conteo desde cualquier red o lugar: para eso falta una conexión a internet y un servicio remoto que reciba los datos.

## 2. Material revisado

- `count.ino`: programa del emisor basado en **ESP8266**.
- `count1.ino`: programa del receptor basado en **ESP32-C3**.
- Conversación compartida sobre el proyecto de conteo con Wi‑Fi CSI: [propuesta de referencia](https://share.gemini.google/MINSqrxeP5gu).

La conversación describe originalmente dos placas ESP32. En el código disponible, el emisor es ESP8266 y el receptor es ESP32-C3. Es una adaptación de hardware y conviene describirla así en la entrega; la compatibilidad final depende de las pruebas con las placas y la versión de las bibliotecas instaladas.

## 3. Funcionamiento implementado

### Emisor — ESP8266

El archivo `count.ino` configura el ESP8266 en modo punto de acceso (AP). Crea una red Wi‑Fi propia con el nombre y contraseña definidos en el sketch. El receptor se conecta a esa red; no es el Wi‑Fi doméstico ni el de la universidad. El emisor utiliza UDP para enviar paquetes periódicos al receptor una vez que conoce su dirección.

### Receptor — ESP32-C3

El archivo `count1.ino` conecta el receptor a la red del emisor, habilita la captura CSI y procesa las subportadoras para estimar cambios en la señal. El algoritmo calibra el ambiente vacío, calcula umbrales y registra cruces que superan las condiciones programadas.

Además, inicia un servidor web en el receptor. La página muestra el conteo y permite reiniciarlo, recalibrarlo y ajustar la sensibilidad. La dirección IP del receptor se imprime por el Monitor Serie; el acceso por `radar.local` también se intenta, aunque el nombre local puede no resolverse en todos los teléfonos.

## 4. ¿Qué se puede hacer con el montaje actual?

- Encender las dos placas y usar la red local que crea el emisor, sin depender del router de casa.
- Consultar la página desde un celular conectado a esa red y que esté dentro del alcance del punto de acceso.
- Probar el conteo desde el Monitor Serie y ajustar la ubicación y sensibilidad mediante ensayos.

El teléfono y el receptor deben poder comunicarse dentro de la red local para abrir la página. La red creada por el emisor no proporciona internet por sí sola.

## 5. ¿Qué falta para verlo desde cualquier lugar?

Para que un celular conectado a otra red vea el conteo, el sistema debe transmitir los datos por internet. Hace falta:

1. Dar conectividad a internet al sistema, mediante una red Wi‑Fi autorizada o un punto de acceso de celular.
2. Enviar el conteo a un servicio remoto, por ejemplo una plataforma IoT con MQTT o HTTP.
3. Crear o configurar un panel remoto que consulte ese dato.

Conectar el teléfono al hotspot no basta por sí solo: el ESP32 receptor actualmente se asocia a la red del ESP8266 para recibir CSI. La arquitectura debe modificarse y probarse para conservar la medición mientras publica el conteo. No se puede afirmar, sin esa adaptación y pruebas, que los sketches actuales ya permitan acceso remoto. El acceso por la IP local del ESP32 tampoco es accesible desde otras redes de forma automática.

## 6. Evaluación y limitaciones

**Conclusión:** el proyecto sí corresponde a un prototipo de conteo por alteración de ondas Wi‑Fi, y la página local mejora la visualización. Para una entrega académica, se debe presentar como una implementación local y señalar claramente que la visualización remota por internet queda como trabajo futuro.

La detección por umbral es experimental: puede variar con la distancia entre placas, el entorno, otras señales y el movimiento. El conteo debe validarse con cruces repetidos y registrar falsos positivos y omisiones antes de afirmar una precisión determinada. La calibración se realiza al iniciar y requiere despejar el área durante ese proceso.

La página ofrece acciones de reinicio y ajuste a cualquier dispositivo con acceso a ella; el código revisado no incorpora autenticación. Conviene no publicar credenciales Wi‑Fi reales en el repositorio y cambiar cualquier contraseña que ya se haya compartido públicamente.

## 7. Recomendación de presentación

Presentar el montaje con esta descripción:

> “Prototipo de conteo de cruces mediante análisis CSI entre un emisor ESP8266 en modo punto de acceso y un receptor ESP32-C3. El conteo y la interfaz web funcionan en la red local del dispositivo. La consulta desde redes externas requiere integrar un servicio IoT en la nube y no forma parte de la implementación actual.”

Como siguiente etapa, probar primero la operación local en la ubicación de uso y guardar resultados de varias pruebas. Después, diseñar y validar el envío remoto sin interrumpir la recepción CSI.

## 8. Referencias del proyecto

- Sketch emisor: `count/count.ino` (archivo proporcionado por la autora).
- Sketch receptor: `count1/count1.ino` (archivo proporcionado por la autora).
- Conversación de referencia: [Conteo de personas con ESP32 y Wi‑Fi](https://share.gemini.google/MINSqrxeP5gu).
