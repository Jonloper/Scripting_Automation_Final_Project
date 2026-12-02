# Physical IDS Monitor and Alert System User Manual

## Purpose
This system is designed to monitor the desired area for movement. If movement is detected by a sensor controlled by the ESP, an alarm is triggered, a timestamp is added to a log file, and surveillance images are taken and sent to a remote server by a PC connected via a serial interface. Once the images are sent successfully, the PC sends a confirmation back to the ESP which temporarily puts the motion sensor on a timed cooldown. The ESP also hosts a web interface that can be used to disable, and re-enable the system.

## Required Hardware
* ESP32
* USB-C Cable
* Two Breadboards
* Breadboard Jumper Wires (regular)
* F2M Jumper Wires, an Active Buzzer
* OLED Display Module
* HC-SR501 PIR Motion Sensor Module
* Webcam (Integrated or External)
* Separate Computer 

## ESP Architecture

### Back-End:
* MicroPython `socket` server on ESP handles http requests over TCP/IPv4
* System Cooldown
* NTP Time-Sync
* Success Logging
* Error Logging
* PIR motion detection
* Buzzer Control
* Oled Output
* Bidirectional Serial Communication with PC
### Front-End:
* HTML System Control Interface
### Control Flow:
* **Motion Detection:** PIR Sensor -> ESP Script -> JSON over Serial -> PC Python Script -> Receive Confirmation Response -> Oled Display -> Cooldown
* **Web Interface:** Web Browser -> GET `/?monitor=off(or on)` -> ESP Socket -> Updated HTML Response -> ESP Script Uses Update

## PC Architecture 
### Back-End:
* Bidi USB Serial Communication with ESP
* Webcam Image Capture with OpenCV
* Event Logging Mechanism
* smtplib for Email Delivery
* Automated Cooldown Timer System
### Front-End:
* Server IP Prints in Terminal; Copy to Browser to Interface
### Control Flow:
* **Motion Event:** ESP -> JSON over Serial -> Parse JSON -> Detect Status and Print Server Address
* **Image Capture:** Receive Trigger -> Capture Images -> Save Log -> Send Pictures -> Send Confirmation to ESP -> Initiate Cooldown 

## Hardware Setup:
1. Wire Buzzer to Pin 14 and ground
2. Wire PIR Sensor to Pin 27, power, and ground
3. Wire OLED Display to  power, ground, Pin 22 for SCL and Pin 21 for SDA
4. Connect ESP to PC via USB-C

## Instructions
* INSTALL NECESSARY LIBRARIES (check the headers in code to see what you are missing )
* Check which COM port your ESP is on, update in `pc.py` if needed.
1. Change Credentials in netcred.py to match -YOUR Wi-Fi SSID and Password-
2. Flash netcred.py to ESP
3. Flash 'esp.py' to ESP **RENAME TO** main.py
4. Close Thonny (or chosen IDE) so ESP can communicate on Serial
5. Update REDACTEDcred.py to match -YOUR Email Username and Password (if using gmail need to generate an apppassword)
6. **Rename** REDACTEDcred.py **to** cred.py
7. On PC in Powershell **Traverse to the Dir containing pc.py**
8. Run: `py pc.py`
9. If Desired Visit and Interact with Web-Interface.
10. Check logs and email for proof of motion, and any errors (on PC log in same Dir, on ESP check IDS.log)

