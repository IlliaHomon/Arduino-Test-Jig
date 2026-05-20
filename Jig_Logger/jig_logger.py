import serial
import time
import subprocess
import os
import serial.tools.list_ports
from datetime import datetime

BAUD_RATE = 19200
LOG_FILE = "jig_test_result.txt"
REQUIRED_SAMPLES = 10  

# Dynamic Dual-Hex Target Names
HEX_NANO = "Target.ino.eightanaloginputs.hex"
HEX_MEGA = "Target.ino.mega.hex"

# Core Arduino IDE background utility paths
AVRDUDE_PATH = r"C:\Program Files (x86)\Arduino\hardware\tools\avr\bin\avrdude.exe"
AVRDUDE_CONF = r"C:\Program Files (x86)\Arduino\hardware\tools\avr\etc\avrdude.conf"

def find_arduino_port():
    ports = list(serial.tools.list_ports.comports())
    for p in ports:
        if "Arduino" in p.description or "CH340" in p.description or "Mega" in p.description:
            return p.device
    return ports[0].device if ports else None

def identify_and_upload_target(com_port):
    print("\n[PROGRAMMER] ⚡ Blank board suspected! Probing chip signature...")
    probe_cmd = [
        AVRDUDE_PATH, "-C", AVRDUDE_CONF,
        "-p", "m328p", "-c", "stk500v1", "-P", com_port, "-b", str(BAUD_RATE), "-F"
    ]
    try:
        result = subprocess.run(probe_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=10)
        output = result.stderr + result.stdout
        chip_type = None
        hex_file = None
        
        if "0x1e950f" in output.lower():
            chip_type = "m328p"         
            hex_file = HEX_NANO
            print("[PROGRAMMER] 🔍 Identified Docked Board: ARDUINO NANO (ATmega328P)")
        elif "0x1e9801" in output.lower() or "0x1e9802" in output.lower():
            chip_type = "m2560"
            hex_file = HEX_MEGA
            print("[PROGRAMMER] 🔍 Identified Docked Board: ARDUINO MEGA (ATmega2560)")
        else:
            print("[PROGRAMMER] ❌ Unknown signature or bad connection! Cannot execute flash profile.")
            return False
        
        if not os.path.exists(hex_file):
            print(f"[PROGRAMMER] ❌ Error: Missing flash payload file '{hex_file}' in directory!")
            return False

        print(f"[PROGRAMMER] ⚡ Uploading {hex_file} to hardware profile {chip_type}...")
        flash_cmd = [
            AVRDUDE_PATH, "-C", AVRDUDE_CONF,
            "-p", chip_type, "-c", "stk500v1", "-P", com_port, "-b", str(BAUD_RATE),
            "-U", f"flash:w:{hex_file}:i"
        ]
        flash_result = subprocess.run(flash_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=30)
        if flash_result.returncode == 0:
            print("[PROGRAMMER] ✅ Dual-Upload Structural Step Complete! Forcing Master Reset...")
            return True
        else:
            print("[PROGRAMMER] ❌ Flashing process rejected by device protocol.")
            return False
    except Exception as e:
        print(f"[PROGRAMMER] ❌ Automation Exception: {e}")
        return False

COM_PORT = find_arduino_port()
if not COM_PORT:
    print("Error: No plugged-in devices found!")
    time.sleep(5)
    exit()

try:
    arduino = serial.Serial(COM_PORT, BAUD_RATE, timeout=1)
    time.sleep(2) 
    print(f"Tracking active. Test history log: {LOG_FILE}.\n")

    collected_samples = []
    already_decided_this_test = False
    last_data_time = time.time() 

    while True:
        if not already_decided_this_test and (time.time() - last_data_time > 10.0) and len(collected_samples) == 0:
            arduino.close()
            time.sleep(0.5)
            identify_and_upload_target(COM_PORT)
            arduino.open()
            arduino.setDTR(False)
            time.sleep(0.1)
            arduino.setDTR(True) 
            print("[System] Master Reset Complete. Resuming active test mode...\n")
            time.sleep(2) 
            last_data_time = time.time() 
            continue

        if arduino.in_waiting > 0:
            line = arduino.readline().decode('utf-8', errors='ignore').strip()
            if not line:
                continue
                
            print(f"[Incoming Raw]: {line}")
            
            # Reset countdown safety timer on actual test milestones
            if any(k in line.upper() for k in ["PASS", "FAIL"]):
                last_data_time = time.time() 
                
            if ("PASS" in line.upper() or "FAIL" in line.upper()) and not already_decided_this_test:
                
                collected_samples.append("PASS" if "PASS" in line.upper() else "FAIL")
                print(f"   Sample {len(collected_samples)}/10 captured successfully.")
                
                if len(collected_samples) >= REQUIRED_SAMPLES:
                    pass_count = collected_samples.count("PASS")
                    verdict = f"BOARD PASSED ({pass_count}/10 PASS)" if pass_count >= 8 else f"BOARD FAILED ({10-pass_count}/10 FAIL)"
                    
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    log_entry = f"[{timestamp}] FINAL DECISION: {verdict}"
                    
                    print(f"\n--> {verdict}")
                    print(f"--> HISTORY LOG UPDATED.\n")
                    print("==========================================================")
                    
                    with open(LOG_FILE, "a") as f:
                        f.write(log_entry + "\n")
                    
                    already_decided_this_test = True

except serial.SerialException:
    print(f"\nError: Could not open port {COM_PORT}.")
except KeyboardInterrupt:
    print("\nLogging stopped.")