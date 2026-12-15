# Prácticas introductorias de TinyML

Informe y materiales de las tres prácticas del curso Sistemas Embebidos.

## Contenido
- `Informe_Practicas_TinyML.docx` y `.pdf`: informe.
- `main.tex`: fuente LaTeX editable (requiere `logo.png`, `unsaac.png`, `grafica_seno.png` y `escenas_sinteticas_obstaculos.png` en el mismo directorio).
- `entrenar_seno.py`: entrena una red MLP pequeña para aproximar `sin(x)`.
- `simular_practicas_2_3.py`: genera datos sintéticos para temperatura y escenas, entrena/evalúa los clasificadores.
- CSV, JSON y figuras: salidas reproducibles de las ejecuciones.

## Ejecución
Requiere Python 3 y NumPy. Desde esta carpeta:

```bash
python entrenar_seno.py
python simular_practicas_2_3.py
```

## Alcance de los resultados
La aproximación de seno se ejecutó en CPU. La clasificación de temperatura usa datos artificiales y reglas pedagógicas. La evasión de obstáculos usa escenas generadas por software. No se ha validado ninguno de los resultados en placa ESP32/ESP32-CAM ni con motores o sensores físicos.
