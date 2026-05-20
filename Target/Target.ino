
bool testPair(int a, int b){
        
  pinMode(a,INPUT_PULLUP);
  pinMode(b,OUTPUT);
  
  digitalWrite(b,LOW);
  delay(5); 
  if(digitalRead(a) != LOW) return false;

  pinMode(a, OUTPUT);
  digitalWrite(a, LOW);
  delay(1);
  pinMode(a,INPUT);
  
  digitalWrite(b,HIGH);
  delay(5);
  if(digitalRead(a) != HIGH) return false;

  pinMode(a,OUTPUT);
  pinMode(b,INPUT_PULLUP);  

  digitalWrite(a,LOW);
  delay(5);
  if(digitalRead(b) != LOW) return false;

  pinMode(b, OUTPUT); 
  digitalWrite(b, LOW);
  delay(1);
  pinMode(b,INPUT);
  
  digitalWrite(a,HIGH);
  delay(5);
  if(digitalRead(b) != HIGH) return false;

  pinMode(a,INPUT);
  pinMode(b,INPUT);

  return true;
}

void setup() {
  delay(5000);
  Serial.begin(19200);
}

void loop() { 
  
  String result = "";
  String resultAnalog = "";

  #if defined(__AVR_ATmega328P__)
    // --- NANO TEST CONFIG ---
    int numPairs = 9;
    int pairs[][2] = {{2,3}, {4,5}, {6,7}, {8,9}, {10,11}, {12,14}, {13,15}, {16,17}, {18,19}};
    
    // Check Nano-specific pins A6/A7
    if(analogRead(A6) < 575 || analogRead(A6) > 775) resultAnalog += " A6";
    if(analogRead(A7) < 575 || analogRead(A7) > 775) resultAnalog += " A7";

  #elif defined(__AVR_ATmega2560__)
    // --- MEGA TEST CONFIG ---
    int numPairs = 26; // Mega has 54 pins, so we can have many more pairs
    int pairs[][2] = {
      {2,3}, {4,5}, {6,7}, {8,9}, {10,11}, {12,13}, 
      {22,23}, {24,25}, {26,27}, {28,29}, {30,31}, {32,33}, {34,35}, {36,37}, {38,39},
      {40,41}, {42,43}, {44,45}, {46,47}, {48,49}, {50,51}, {52,53},
      {A0,A1}, {A2,A3}, {A4,A5}, {A8,A9} // Mega A6/A7 are usually part of the main group
    };
    // Mega doesn't have the "Analog only" A6/A7 limitation like Nano
  #endif

  // --- RUN THE ACTUAL TESTS ---
  for (int i = 0; i < numPairs; i++) {
    if (!testPair(pairs[i][0], pairs[i][1])) { 
      result += "Pair " + String(pairs[i][0]) + "-" + String(pairs[i][1]) + " ";
    }
  }

  // --- REPORTING (STREAM-ALIGNED VERSION) ---
  if(result == "" && resultAnalog == "") {
    // Clean, isolated line ending with a newline
    Serial.println("PASS"); 
  } else {
    // Combine everything into a single layout line before sending!
    String faultMessage = "FAIL! FAULTY: " + result + resultAnalog;
    faultMessage.trim(); // Clean up trailing spaces
    
    // Print the entire message out at once with a clean newline \n
    Serial.println(faultMessage);
  }
  
  delay(2000);
}
