#include <Arduino.h>
#include <Servo.h>

// ==========================================
// 1. HARDWARE PIN DEFINITIONS
// ==========================================
// Lasers (Driven via 2N2222A BJTs)
const int laserPins[] = {9, 10, 11, 12}; 
const int numLasers = 4;

// Servos
const int panPin = 8;
const int tiltPin = 7;

// Sensors and Audio/Visual
const int irSensorPin = 6;
const int buzzerPin = 5;
const int ledPins[] = {A0, A1, A2, A3};
const int numLeds = 4;

// ==========================================
// 2. SYSTEM VARIABLES
// ==========================================
Servo panServo;
Servo tiltServo;

bool isArmed = false; // Tracks if the cube password has been received
int currentPanPos = 97;
int sweepDirection = 1; // 1 for right, -1 for left

int currentTiltPos = 90; // Starts at bottom of new scan range
int tiltDirection = 1;   // 1 for up, -1 for down

// Non-blocking timer variables for the idle animation
unsigned long previousIdleMillis = 0;
const long idleCycleTime = 1500; // Extended to 1.5s for the double-chirp timing

// ==========================================
// 3. FUNCTION PROTOTYPES (Required for PlatformIO / strict C++)
// ==========================================
void runIdleState();
void triggerActivationSequence();
void runSearchAndDestroy();
void executeFireSequence();
void setAllLeds(int state);
void setAllLasers(int state);

void setup() {
  // Start Serial communication at 9600 baud to match the Python scanner
  Serial.begin(9600);

  // Configure Laser BJT base pins as outputs and ensure they are OFF
  for (int i = 0; i < numLasers; i++) {
    pinMode(laserPins[i], OUTPUT);
    digitalWrite(laserPins[i], LOW); // Actively drives the base to 0V
  }
  
  // Clear any garbage data out of the serial buffer on boot
  while (Serial.available() > 0) {
    Serial.read();
  }

  // Configure LED pins as outputs
  for (int i = 0; i < numLeds; i++) {
    pinMode(ledPins[i], OUTPUT);
    digitalWrite(ledPins[i], LOW);
  }

  // Configure Buzzer and IR Sensor
  pinMode(buzzerPin, OUTPUT);
  pinMode(irSensorPin, INPUT); // IR sensor usually outputs LOW when object detected

  // Attach servos and set initial Idle positions
  panServo.attach(panPin);
  tiltServo.attach(tiltPin);
  
  // Initial Idle State: Pan centered (90), Tilt looking upward (130 degrees)
  panServo.write(97);
  tiltServo.write(90);
  
  // Brief delay to let servos reach home position before starting
  delay(500);
}

void loop() {
  // 1. Check for incoming Decrypted Password from Python/Node.js
  if (Serial.available() > 0) {
    String incomingKey = Serial.readStringUntil('\n');
    incomingKey.trim(); // Remove any stray whitespace or carriage returns
    
    // If we receive the EXACT password "Shoot", transition from Idle to Armed state
    if (incomingKey == "Shoot" && !isArmed) {
      triggerActivationSequence();
    }
  }

  // 2. State Machine Execution
  if (!isArmed) {
    runIdleState();
  } else {
    runSearchAndDestroy();
  }
}

void runIdleState() {
  // We use millis() instead of delay() here so the Arduino can instantly 
  // read the Serial port if the password comes in during an animation.
  unsigned long currentMillis = millis();
  unsigned long timeInCycle = currentMillis - previousIdleMillis;
  
  if (timeInCycle >= idleCycleTime) {
    previousIdleMillis = currentMillis; // Reset cycle
    timeInCycle = 0;
  }

  // Phase 1: First Beep & LED Flash (0 - 80ms)
  if (timeInCycle >= 0 && timeInCycle < 80) {
    tone(buzzerPin, 800); // Safe mid-range network tone for passive buzzer
    setAllLeds(HIGH);
  }
  // Phase 2: Short Break (80 - 160ms)
  else if (timeInCycle >= 80 && timeInCycle < 160) {
    noTone(buzzerPin);
    setAllLeds(LOW);
  }
  // Phase 3: Second Beep & LED Flash (160 - 240ms)
  else if (timeInCycle >= 160 && timeInCycle < 240) {
    tone(buzzerPin, 1200); // Slightly higher network tone
    setAllLeds(HIGH);
  }
  // Phase 4: Long Silence until cycle restarts (240 - 1500ms)
  else if (timeInCycle >= 240) {
    noTone(buzzerPin);
    setAllLeds(LOW);
  }
}

void triggerActivationSequence() {
  isArmed = true;
  
  // Turn all indicator LEDs ON solid
  setAllLeds(HIGH);
  
  // Play the loud, continuous activation alarm for 1.5 seconds (Safe max tone)
  tone(buzzerPin, 2000); 
  delay(1500);
  noTone(buzzerPin);
  
  // Bring the tilt servo down to the start of the scan level (70 degrees)
  tiltServo.write(70);
  delay(500);
}

void runSearchAndDestroy() {
  // Keep LEDs ON while in search mode
  setAllLeds(HIGH);

  // Sweep the Pan servo left and right between 30 and 150 degrees
  currentPanPos += sweepDirection;
  panServo.write(currentPanPos);
  
  // Reverse direction if we hit the boundaries
  if (currentPanPos >= 150) sweepDirection = -1;
  if (currentPanPos <= 30) sweepDirection = 1;

  // Sweep the Tilt servo up and down between 70 and 100 degrees
  currentTiltPos += tiltDirection;
  tiltServo.write(currentTiltPos);
  
  // Reverse tilt direction if we hit the new boundaries
  if (currentTiltPos >= 100) tiltDirection = -1;
  if (currentTiltPos <= 70) tiltDirection = 1;

  // Small delay controls the sweep speed. 
  // Lower number = faster sweep, Higher number = slower sweep.
  delay(25); 

  // Check the IR Proximity Sensor. 
  // Most 3-pin IR obstacle sensors output LOW (0V) when an object is detected.
  if (digitalRead(irSensorPin) == LOW) {
    // Object detected! Stop sweeping and fire.
    executeFireSequence();
  }
}

void executeFireSequence() {
  // Fire the lasers 3 times intermittently
  for (int blast = 0; blast < 3; blast++) {
    
    // 1. Fire Lasers & Play High Pitch Pew (Safe frequency)
    setAllLasers(HIGH);
    tone(buzzerPin, 2500); 
    delay(150); // Duration of the laser blast
    
    // 2. Lasers OFF & Silence (Short Break)
    setAllLasers(LOW);
    noTone(buzzerPin);
    delay(100); // Cool down between blasts
  }
  
  // Wait half a second after firing before resuming the sweep
  // This prevents the turret from getting stuck firing endlessly at the same target
  delay(500); 
}

// Helper function to turn all LEDs on or off at once
void setAllLeds(int state) {
  for (int i = 0; i < numLeds; i++) {
    digitalWrite(ledPins[i], state);
  }
}

// Helper function to turn all 4 Lasers on or off at once
void setAllLasers(int state) {
  for (int i = 0; i < numLasers; i++) {
    digitalWrite(laserPins[i], state);
  }
}