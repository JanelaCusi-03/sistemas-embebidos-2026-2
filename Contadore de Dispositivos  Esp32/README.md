# Contador de dispositivos con ESP32 y AWS

Escáner de equipos conectados a una red Wi-Fi con ESP32 y visualización mediante AWS.

## Componentes y flujo

1. **`Escaner.ino`** se conecta al Wi-Fi, descubre hosts de la subred con ARP, recoge RSSI en modo promiscuo, intenta resolver nombres y escanea redes cercanas.
2. Cada ciclo envía equipos y redes en JSON mediante HTTPS a la **Lambda Function URL**.
3. **`lambda.py`** procesa el POST, calcula datos derivados, y escribe equipos y redes en DynamoDB. El GET lista equipos recientes; `?redes=1` lista redes.
4. **`index.html`** consulta la Function URL cada cinco segundos y muestra los datos.

## Configuración

- En `Escaner.ino`, reemplaza `YOUR_WIFI_SSID`, `YOUR_WIFI_PASSWORD`, `YOUR_LAMBDA_FUNCTION_URL` y `YOUR_LAMBDA_TOKEN` por valores locales antes de compilar. No publiques valores reales.
- En `index.html`, configura `API_URL` con la Function URL. Vacía, muestra datos de ejemplo.
- En Lambda, configura `TABLA`, `TOKEN`, `RSSI_1M`, `N_ENTORNO`, `VENTANA_SEG`, `TTL_SEG` y `BUSCAR_FABRICANTE` según el entorno. La función necesita permisos IAM para DynamoDB y CORS apropiado en la Function URL.
- La Lambda comprueba `x-token` en POST solo si `TOKEN` está definida; GET no valida ese token en el código.
- El firmware usa `setInsecure()`, que no valida el certificado TLS. Revisar antes de usar fuera de una demostración.

El informe PDF de referencia se mantiene fuera de este repositorio porque contiene datos personales.
