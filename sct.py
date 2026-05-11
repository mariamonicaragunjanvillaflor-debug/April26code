"""
SCT-013-000 Arduino Uno Example

This repository contains a simple Arduino Uno sketch for reading an SCT-013-000 current transformer with a 33 Ω burden resistor.

WIRING:
- SCT-013-000 secondary across 33 Ω burden resistor
- Node to A0
- 10kΩ (5V to A0)
- 10kΩ (A0 to GND)
- 10µF capacitor (A0 to GND)

Sensor Values:
- Ratio: 100A : 50mA
- CT ratio: 2000:1
- Burden: 33Ω
- Supply: 5V

Upload:
Use Arduino IDE and open Serial Monitor at 115200 baud.
"""
/*
  SCT-013-000 (100 A : 50 mA) current sensor example
  for Arduino Uno using a 33 ohm burden resistor.

  Wiring summary:
  - SCT-013-000 secondary across the 33 ohm burden resistor
  - Burden/sensor node -> A0
  - A0 biased to mid-supply with two 10k resistors
  - 10 uF capacitor from A0 to GND for a stable midpoint

  Serial output: RMS current in amps.
*/

const byte CURRENT_INPUT_PIN = A0;

const float SUPPLY_VOLTAGE = 5.0;          // Arduino Uno supply/reference voltage
const float ADC_COUNTS = 1024.0;           // 10-bit ADC has 1024 steps (0 to 1023)
const float CT_PRIMARY_A = 100.0;          // SCT-013-000 rated primary current
const float CT_SECONDARY_A = 0.05;         // SCT-013-000 rated secondary current (50 mA)
const float BURDEN_RESISTOR_OHMS = 33.0;   // Burden resistor value

const float CT_RATIO = CT_PRIMARY_A / CT_SECONDARY_A;   // 2000:1
const float AMPS_PER_COUNT = (SUPPLY_VOLTAGE / ADC_COUNTS) *
                             (CT_RATIO / BURDEN_RESISTOR_OHMS);

const unsigned long SAMPLE_WINDOW_MS = 300;  // Long enough for several 50/60 Hz cycles

void setup() {
  Serial.begin(115200);
  delay(1000);

  Serial.println(F("SCT-013-000 current monitor"));
  Serial.print(F("Burden resistor: "));
  Serial.print(BURDEN_RESISTOR_OHMS);
  Serial.println(F(" ohms"));
  Serial.println(F("Reading RMS current..."));
}

float readIrms(unsigned long windowMs) {
  unsigned long startMs = millis();
  float offset = 512.0;   // Start near midpoint of 10-bit ADC
  double sumSquared = 0.0;
  unsigned long sampleCount = 0;

  while ((millis() - startMs) < windowMs) {
    int raw = analogRead(CURRENT_INPUT_PIN);

    // Track the DC bias (midpoint) using a simple low-pass filter
    offset += (raw - offset) * 0.01;

    float centered = raw - offset;
    sumSquared += centered * centered;
    sampleCount++;
  }

  if (sampleCount == 0) {
    return 0.0;
  }

  float countsRms = sqrt(sumSquared / sampleCount);
  float currentRms = countsRms * AMPS_PER_COUNT;

  // Prevent tiny noise values from appearing as real current
  if (currentRms < 0.05) {
    currentRms = 0.0;
  }

  return currentRms;
}

void loop() {
  float currentRms = readIrms(SAMPLE_WINDOW_MS);

  Serial.print(F("Irms: "));
  Serial.print(currentRms, 2);
  Serial.println(F(" A"));

  delay(500);
}/*
  SCT-013-000 (100 A : 50 mA) current sensor example
  for Arduino Uno using a 33 ohm burden resistor.

  Wiring summary:
  - SCT-013-000 secondary across the 33 ohm burden resistor
  - Burden/sensor node -> A0
  - A0 biased to mid-supply with two 10k resistors
  - 10 uF capacitor from A0 to GND for a stable midpoint

  Serial output: RMS current in amps.
*/

const byte CURRENT_INPUT_PIN = A0;

const float SUPPLY_VOLTAGE = 5.0;          // Arduino Uno supply/reference voltage
const float ADC_COUNTS = 1024.0;           // 10-bit ADC has 1024 steps (0 to 1023)
const float CT_PRIMARY_A = 100.0;          // SCT-013-000 rated primary current
const float CT_SECONDARY_A = 0.05;         // SCT-013-000 rated secondary current (50 mA)
const float BURDEN_RESISTOR_OHMS = 33.0;   // Burden resistor value

const float CT_RATIO = CT_PRIMARY_A / CT_SECONDARY_A;   // 2000:1
const float AMPS_PER_COUNT = (SUPPLY_VOLTAGE / ADC_COUNTS) *
                             (CT_RATIO / BURDEN_RESISTOR_OHMS);

const unsigned long SAMPLE_WINDOW_MS = 300;  // Long enough for several 50/60 Hz cycles

void setup() {
  Serial.begin(115200);
  delay(1000);

  Serial.println(F("SCT-013-000 current monitor"));
  Serial.print(F("Burden resistor: "));
  Serial.print(BURDEN_RESISTOR_OHMS);
  Serial.println(F(" ohms"));
  Serial.println(F("Reading RMS current..."));
}

float readIrms(unsigned long windowMs) {
  unsigned long startMs = millis();
  float offset = 512.0;   // Start near midpoint of 10-bit ADC
  double sumSquared = 0.0;
  unsigned long sampleCount = 0;

  while ((millis() - startMs) < windowMs) {
    int raw = analogRead(CURRENT_INPUT_PIN);

    // Track the DC bias (midpoint) using a simple low-pass filter
    offset += (raw - offset) * 0.01;

    float centered = raw - offset;
    sumSquared += centered * centered;
    sampleCount++;
  }

  if (sampleCount == 0) {
    return 0.0;
  }

  float countsRms = sqrt(sumSquared / sampleCount);
  float currentRms = countsRms * AMPS_PER_COUNT;

  // Prevent tiny noise values from appearing as real current
  if (currentRms < 0.05) {
    currentRms = 0.0;
  }

  return currentRms;
}

void loop() {
  float currentRms = readIrms(SAMPLE_WINDOW_MS);

  Serial.print(F("Irms: "));
  Serial.print(currentRms, 2);
  Serial.println(F(" A"));

  delay(500);
}