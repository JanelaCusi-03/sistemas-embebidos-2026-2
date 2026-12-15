# Contador de personas CSI

Esta carpeta contiene el informe académico y los sketches del prototipo.

## Archivos

- `Informe_Contador_Personas_CSI.tex`: informe LaTeX (incluye diagrama de arquitectura en TikZ).
- `codigo/count_emisor_esp8266.ino`: firmware del emisor ESP8266.
- `codigo/count_receptor_esp32c3.ino`: firmware del receptor ESP32-C3 con detector CSI y servidor web local.

## Credenciales

Los sketches usan los marcadores `CSI_PERSONAS` y `CAMBIAR_CLAVE_WIFI`. Antes de cargarlos, define un nombre y contraseña propios e iguales en ambos archivos. No publiques credenciales reales.

## Compilar el informe

Con una distribución LaTeX que incluya TikZ, ejecuta dos veces:

```sh
pdflatex Informe_Contador_Personas_CSI.tex
pdflatex Informe_Contador_Personas_CSI.tex
```

El informe documenta la interfaz local existente. La consulta remota desde otra red requiere integración de internet y un servicio IoT adicional.
