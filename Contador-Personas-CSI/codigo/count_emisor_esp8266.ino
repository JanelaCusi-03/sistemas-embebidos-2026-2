
#include <ESP8266WiFi.h>
#include <WiFiUdp.h>
extern "C" {
  #include "user_interface.h"                         // ★
}

const char* ssid     = "CSI_PERSONAS";
const char* password = "CAMBIAR_CLAVE_WIFI";
const uint16_t PUERTO = 8888;

WiFiUDP udp;
IPAddress ipReceptor;
bool receptorConocido = false;

unsigned long ultimoEnvio = 0;
unsigned long ultimoReporte = 0;
unsigned long paquetesEnviados = 0;

void setup() {
  Serial.begin(115200);
  delay(200);
  Serial.println("\nIniciando Emisor ESP8266...");

  WiFi.mode(WIFI_AP);
  WiFi.setPhyMode(WIFI_PHY_MODE_11N);
  WiFi.setSleepMode(WIFI_NONE_SLEEP);
  WiFi.softAP(ssid, password, 1, 0, 4);

  // ★ Fijar la velocidad de datos a 12 Mbps (802.11g, onda OFDM => genera CSI)
  wifi_set_user_fixed_rate(FIXED_RATE_MASK_AP, PHY_RATE_12);

  udp.begin(PUERTO);

  Serial.print("Red creada: ");
  Serial.println(ssid);
  Serial.print("IP del emisor: ");
  Serial.println(WiFi.softAPIP());
}

void loop() {
  int tam = udp.parsePacket();
  if (tam) {
    char buf[16];
    udp.read(buf, sizeof(buf));
    if (!receptorConocido || udp.remoteIP() != ipReceptor) {
      ipReceptor = udp.remoteIP();
      receptorConocido = true;
      Serial.print("Receptor detectado en: ");
      Serial.println(ipReceptor);
    }
  }

  if (receptorConocido && millis() - ultimoEnvio >= 20) {
    ultimoEnvio = millis();
    udp.beginPacket(ipReceptor, PUERTO);
    udp.write((const uint8_t*)"csi", 3);
    udp.endPacket();
    paquetesEnviados++;
  }

  if (millis() - ultimoReporte >= 5000) {
    ultimoReporte = millis();
    Serial.printf("Dispositivos conectados: %d | Paquetes enviados: %lu\n",
                  WiFi.softAPgetStationNum(), paquetesEnviados);
  }
}
RECEPTOR
#include <WiFi.h>
#include <WiFiUdp.h>
#include <WebServer.h>
#include <ESPmDNS.h>
#include <esp_wifi.h>
#include <math.h>

// ---------- Red del emisor (NodeMCU) ----------
const char* ssid     = "CSI_PERSONAS";
const char* password = "CAMBIAR_CLAVE_WIFI";
const IPAddress ipEmisor(192, 168, 4, 1);
const uint16_t PUERTO = 8888;

// ---------- Ajustes del detector ----------
float K = 5.0;                        // sensibilidad: más alto = menos sensible
const uint32_t TIEMPO_FIN_MS   = 600; // tiempo en calma para dar por terminado un cruce
const uint32_t DURACION_MIN_MS = 250; // ignora perturbaciones más cortas que esto
const int MUESTRAS_CALIBRACION = 300; // ~5 s de ambiente vacío

WiFiUDP udp;
WebServer server(80);

// ---------- Estado compartido ----------
volatile uint32_t conteo = 0;
volatile float nivel = 0, umbralAlto = 0, umbralBajo = 0;
volatile bool calibrado = false, pedirCalibracion = true, enCruce = false;
volatile uint32_t paquetesCSI = 0;
float calMedia = 0, calDesv = 0;

uint8_t macEmisor[6];
const int NSC = 64;                   // subportadoras del LLTF
float prevNorm[2][NSC];
bool hayPrev[2] = {false, false};
int nCal = 0; double sumaCal = 0, suma2Cal = 0;
uint32_t inicioCruce = 0, inicioCalma = 0;

static inline bool esNula(int i) { return i == 0 || (i >= 27 && i <= 37); }

void recalcularUmbrales() {
  float alto = calMedia + K * calDesv;
  if (alto < calMedia * 1.8f) alto = calMedia * 1.8f;
  umbralAlto = alto;
  umbralBajo = calMedia + (alto - calMedia) * 0.4f;
}

// Se ejecuta con cada paquete Wi-Fi recibido
void csiCallback(void* ctx, wifi_csi_info_t* info) {
  if (!info || !info->buf || info->len < 128) return;
  if (memcmp(info->mac, macEmisor, 6) != 0) return;   // solo ondas del emisor

  int modo = info->rx_ctrl.sig_mode ? 1 : 0;          // compara paquetes del mismo tipo
  int8_t* d = (int8_t*)info->buf;

  // 1. Amplitud de cada subportadora (el ESP32 entrega pares imaginario, real)
  float amp[NSC], suma = 0; int n = 0;
  for (int i = 0; i < NSC; i++) {
    if (esNula(i)) continue;
    float im = d[2 * i], re = d[2 * i + 1];
    amp[i] = sqrtf(im * im + re * re);
    suma += amp[i]; n++;
  }
  if (suma <= 0) return;
  float media = suma / n;

  // 2. Cambio de la "forma" de la onda respecto al paquete anterior
  float dif = 0;
  for (int i = 0; i < NSC; i++) {
    if (esNula(i)) continue;
    float norm = amp[i] / media;       // normalizar elimina cambios de ganancia
    dif += fabsf(norm - prevNorm[modo][i]);
    prevNorm[modo][i] = norm;
  }
  if (!hayPrev[modo]) { hayPrev[modo] = true; return; }
  dif /= n;
  paquetesCSI++;

  float nv = nivel * 0.85f + dif * 0.15f;   // suavizado
  nivel = nv;

  // 3. Calibración en vacío
  if (pedirCalibracion) {
    pedirCalibracion = false; calibrado = false; enCruce = false;
    nCal = 0; sumaCal = 0; suma2Cal = 0;
  }
  if (!calibrado) {
    nCal++; sumaCal += nv; suma2Cal += (double)nv * nv;
    if (nCal >= MUESTRAS_CALIBRACION) {
      calMedia = sumaCal / nCal;
      calDesv  = sqrt(fmax(suma2Cal / nCal - (double)calMedia * calMedia, 0.0));
      recalcularUmbrales();
      calibrado = true;
    }
    return;
  }

  // 4. Detección de cruces con histéresis
  uint32_t ahora = millis();
  if (!enCruce) {
    if (nv > umbralAlto) { enCruce = true; inicioCruce = ahora; inicioCalma = 0; }
  } else {
    if (nv < umbralBajo) {
      if (inicioCalma == 0) inicioCalma = ahora;
      else if (ahora - inicioCalma >= TIEMPO_FIN_MS) {
        enCruce = false;
        if (inicioCalma - inicioCruce >= DURACION_MIN_MS) conteo++;
      }
    } else {
      inicioCalma = 0;
    }
  }
}

// ---------- Página para el celular ----------
const char PAGINA[] PROGMEM = R"rawliteral(
<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Radar CSI</title>
<style>
body{font-family:system-ui,sans-serif;background:#0f172a;color:#e2e8f0;margin:0;padding:24px;text-align:center}
h1{font-size:18px;font-weight:600;color:#94a3b8;margin:0 0 8px}
#n{font-size:110px;font-weight:700;line-height:1;margin:16px 0}
.chip{display:inline-block;padding:8px 16px;border-radius:999px;font-weight:600}
.off{background:#14532d;color:#86efac}.on{background:#7c2d12;color:#fdba74}.cal{background:#1e3a8a;color:#93c5fd}
.barra{height:14px;background:#1e293b;border-radius:7px;margin:24px 0 6px;overflow:hidden}
#b{height:100%;width:0;background:#38bdf8;transition:width .3s}
#i{font-size:12px;color:#64748b;margin-bottom:24px}
button{background:#1e293b;color:#e2e8f0;border:1px solid #334155;border-radius:10px;padding:12px;margin:4px;font-size:15px;width:46%}
</style></head><body>
<h1>Personas contadas</h1>
<div id="n">0</div>
<span id="e" class="chip cal">Conectando…</span>
<div class="barra"><div id="b"></div></div>
<div id="i"></div>
<button onclick="cmd('/reset')">Reiniciar conteo</button>
<button onclick="cmd('/calibrar')">Recalibrar</button>
<button onclick="cmd('/sens?d=-1')">Más sensible</button>
<button onclick="cmd('/sens?d=1')">Menos sensible</button>
<script>
const e=document.getElementById('e');
async function act(){try{
 const d=await (await fetch('/datos')).json();
 document.getElementById('n').textContent=d.conteo;
 if(!d.cal){e.textContent='Calibrando… no te muevas';e.className='chip cal';}
 else if(d.cruce){e.textContent='Persona cruzando';e.className='chip on';}
 else{e.textContent='Zona libre';e.className='chip off';}
 document.getElementById('b').style.width=(d.alto>0?Math.min(100,d.nivel/d.alto*100):0)+'%';
 document.getElementById('i').textContent=`Paquetes/s: ${d.pps} · Nivel: ${d.nivel.toFixed(3)} · Umbral: ${d.alto.toFixed(3)} · K: ${d.k}`;
}catch(x){e.textContent='Sin conexión';e.className='chip cal';}}
function cmd(u){fetch(u).then(act);}
setInterval(act,400);act();
</script></body></html>
)rawliteral";

uint32_t pps = 0, ultimoConteoPaq = 0;

void enviarDatos() {
  char json[200];
  snprintf(json, sizeof(json),
    "{\"conteo\":%u,\"nivel\":%.4f,\"alto\":%.4f,\"cal\":%s,\"cruce\":%s,\"pps\":%u,\"k\":%.0f}",
    (unsigned)conteo, (float)nivel, (float)umbralAlto,
    calibrado ? "true" : "false", enCruce ? "true" : "false", (unsigned)pps, K);
  server.send(200, "application/json", json);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial.println("\nIniciando Receptor ESP32-C3...");

  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);                 // sin ahorro de energía: CSI continuo
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) { delay(500); Serial.print("."); }
  memcpy(macEmisor, WiFi.BSSID(), 6);

  Serial.println("\nConectado al emisor.");
  Serial.print("Abre en el celular: http://");
  Serial.println(WiFi.localIP());

  wifi_csi_config_t cfg = {};
  cfg.lltf_en = true;
  cfg.htltf_en = false;
  cfg.stbc_htltf2_en = false;
  cfg.ltf_merge_en = false;
  cfg.channel_filter_en = false;
  cfg.manu_scale = false;
  cfg.shift = 0;
  esp_wifi_set_csi_config(&cfg);
  esp_wifi_set_csi_rx_cb(csiCallback, NULL);
  esp_wifi_set_csi(true);

  udp.begin(PUERTO);
  if (MDNS.begin("radar")) Serial.println("También: http://radar.local");

  server.on("/", []() { server.send_P(200, "text/html", PAGINA); });
  server.on("/datos", enviarDatos);
  server.on("/reset", []() { conteo = 0; server.send(200, "text/plain", "ok"); });
  server.on("/calibrar", []() { pedirCalibracion = true; server.send(200, "text/plain", "ok"); });
  server.on("/sens", []() {
    K += server.arg("d").toInt();
    if (K < 2) K = 2; if (K > 12) K = 12;
    if (calibrado) recalcularUmbrales();
    server.send(200, "text/plain", "ok");
  });
  server.begin();
  Serial.println("Calibrando... despeja el area entre las placas.");
}

uint32_t ultimoSaludo = 0, ultimoReporte = 0;

void loop() {
  server.handleClient();

  // Vaciar los paquetes que llegan del emisor
  while (udp.parsePacket() > 0) { uint8_t b[16]; udp.read(b, sizeof(b)); }

  // Avisar al emisor cada segundo dónde estamos (por si se reinicia)
  if (millis() - ultimoSaludo >= 1000) {
    ultimoSaludo = millis();
    udp.beginPacket(ipEmisor, PUERTO);
    udp.write((const uint8_t*)"hola", 4);
    udp.endPacket();
  }

  // Reporte por Monitor Serie cada segundo
  if (millis() - ultimoReporte >= 1000) {
    ultimoReporte = millis();
    uint32_t p = paquetesCSI;
    pps = p - ultimoConteoPaq; ultimoConteoPaq = p;
    Serial.printf("CSI/s: %u | nivel: %.3f | umbral: %.3f | %s | conteo: %u\n",
                  (unsigned)pps, (float)nivel, (float)umbralAlto,
                  !calibrado ? "CALIBRANDO" : (enCruce ? "CRUCE" : "libre"),
                  (unsigned)conteo);
  }
  delay(2);
}