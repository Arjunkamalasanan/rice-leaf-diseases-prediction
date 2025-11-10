#define ARDUINOJSON_ENABLE_ARDUINO_STRING 1
#include <ArduinoJson.h>
#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include "DHT.h"
#include <ESP8266WiFi.h>
#include <FirebaseESP8266.h>

// WiFi credentials
#define WIFI_SSID "moto"
#define WIFI_PASSWORD "88888888"

// Firebase credentials
#define FIREBASE_HOST "realtime-iot-3315a-default-rtdb.asia-southeast1.firebasedatabase.app"
#define FIREBASE_AUTH "AIzaSyAakdAY3nJ84OZU0mFiQfzawq4_VOz378Q"

// DHT sensor setup
#define DHTPIN D4          // GPIO2
#define DHTTYPE DHT11

// Soil moisture sensor setup
const int sensorPin = A0;
const int dryValue = 1024;
const int wetValue = 455;

// Relay setup
const int relayPin = D3;   // GPIO0

// LCD setup
const int LCD_COLS = 16;
const int LCD_ROWS = 2;
LiquidCrystal_I2C lcd(0x27, LCD_COLS, LCD_ROWS);

DHT dht(DHTPIN, DHTTYPE);

// Firebase object
FirebaseData firebaseData;

void setup() {
  Serial.begin(115200);
  delay(1000);

  // Initialize DHT sensor
  dht.begin();

  // Initialize LCD
  lcd.init();
  lcd.backlight();
  lcd.setCursor(0, 0);
  lcd.print("System Starting");
  delay(2000);

  // Initialize relay
  pinMode(relayPin, OUTPUT);
  digitalWrite(relayPin, HIGH); // Start with relay OFF

  // Connect to Wi-Fi
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.print("Connecting to WiFi");
  lcd.clear();
  lcd.print("Connecting WiFi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nConnected to WiFi");

  // Connect to Firebase
  Firebase.begin(FIREBASE_HOST, FIREBASE_AUTH);
  Firebase.reconnectWiFi(true);
  Serial.println("Firebase connected");
}

void loop() {
  float humidity = dht.readHumidity();
  float temperature = dht.readTemperature();
  int sensorValue = analogRead(sensorPin);
  int moisturePercent = map(sensorValue, wetValue, dryValue, 100, 0);
  moisturePercent = constrain(moisturePercent, 0, 100);

  if (isnan(humidity) || isnan(temperature)) {
    Serial.println("Failed to read from DHT sensor!");
    lcd.clear();
    lcd.setCursor(0, 0);
    lcd.print("DHT Error!");
    delay(2000);
    return;
  }

  // Serial monitor
  Serial.print("Temperature: ");
  Serial.print(temperature);
  Serial.print(" *C\tHumidity: ");
  Serial.print(humidity);
  Serial.print(" %\tSoil Moisture: ");
  Serial.print(moisturePercent);
  Serial.println(" %");

  // Control Relay
  if (moisturePercent < 60) {
    digitalWrite(relayPin, LOW);
    Serial.println("Pump ON: Soil too dry!");
  } else {
    digitalWrite(relayPin, HIGH);
    Serial.println("Pump OFF: Soil OK!");
  }

  // Update LCD
  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.print("T:");
  lcd.print(temperature);
  lcd.print((char)223); // Degree symbol
  lcd.print("C H:");
  lcd.print(humidity);
  lcd.print("%");

  lcd.setCursor(0, 1);
  lcd.print("Soil:");
  lcd.print(moisturePercent);
  lcd.print("%");

  // Push to Firebase
  Firebase.setFloat(firebaseData, "/Temperature", temperature * 100); // 3500-style value
  Firebase.setFloat(firebaseData, "/Humidity", humidity * 10);        // 900-style value
  Firebase.setFloat(firebaseData, "/SoilMoisture", moisturePercent); // 120-style value

  delay(3000);
}
