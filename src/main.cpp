#include <Arduino.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include "max6675.h"

// --- CONFIGURACIÓN DE RED ---
const char* ssid = "ASUS_50_2G";     // Pon el nombre exacto de tu WiFi
const char* password = "charity_6442";   // Pon tu contraseña
const char* mqtt_server = "192.168.50.116";    // La IPv4 de Windows que anotaste

// --- PINES DEL MAX6675 ---
int thermoDO = 19;  // MISO original
int thermoCS = 5;   // CS original
int thermoCLK = 18; // SCK original
MAX6675 thermocouple(thermoCLK, thermoCS, thermoDO);

// --- OBJETOS DE RED ---
WiFiClient espClient;
PubSubClient client(espClient);

// Función para conectar al router WiFi
void setup_wifi() {
  delay(10);
  Serial.println();
  Serial.print("Conectando a ");
  Serial.println(ssid);

  WiFi.begin(ssid, password);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("");
  Serial.println("¡WiFi conectado, pana!");
  Serial.print("Dirección IP de la ESP32: ");
  Serial.println(WiFi.localIP());
}

// Función para reconectar al Broker si se cae la red
void reconnect() {
  while (!client.connected()) {
    Serial.print("Intentando conexión al Broker MQTT...");
    // Generar un ID de cliente aleatorio para evitar conflictos
    String clientId = "ESP32Client-";
    clientId += String(random(0xffff), HEX);
    
    if (client.connect(clientId.c_str())) {
      Serial.println("¡Conectado exitosamente!");
    } else {
      Serial.print("Falló, código de error: ");
      Serial.print(client.state());
      Serial.println(". Intentando de nuevo en 5 segundos...");
      delay(5000);
    }
  }
}

void setup() {
  Serial.begin(115200);
  setup_wifi();
  
  // Configurar el destino MQTT (Servidor y Puerto)
  client.setServer(mqtt_server, 1883); 
  
  delay(500); // Darle tiempo al MAX6675 para estabilizarse
}

void loop() {
  // Mantener viva la conexión MQTT
  if (!client.connected()) {
    reconnect();
  }
  client.loop();

  // Leer el termopar
  float tempC = thermocouple.readCelsius();

  Serial.print("Temperatura local: ");
  Serial.print(tempC);
  Serial.println(" °C");

  // Convertir el float a texto (String) para transmitirlo
  String tempString = String(tempC);

  // ¡La magia! Publicar el dato en el "tema" (topic) elegido
  client.publish("estacion/temperatura", tempString.c_str());

  // Mandar un dato cada 2 segundos para no saturar el servidor
  delay(2000);
}