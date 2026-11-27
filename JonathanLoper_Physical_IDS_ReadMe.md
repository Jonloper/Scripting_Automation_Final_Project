# Physical IDS Monitor and Alert System User Manual

## Purpose
This system is designed to monitor the desired area for movement. If movement is detected by a sensor controlled by the ESP, an alarm is triggered, a timestamp is added to a log file, and surveillance images are taken and sent to a remote server by a PC connected via a serial interface. Once the images are sent successfully, the PC sends a confirmation back to the ESP which temporarily puts the motion sensor on a timed cooldown. The ESP also hosts a web interface that can be used to disable, and re-enable the system.

## ESP Architecture

### Back-End:
* MicroPython `socket` server on ESP handles http requests over TCP/IPv4
* PIR motion detection
* Buzzer Control
* Oled Output
* Bidi Serial Communication with PC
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


## Instructions
* INSTALL NECESSARY LIBRARIES (check the headers in code to see what you are missing )
1. Change Credentials in netcred.py to match -YOUR Wi-Fi SSID and Password-
2. Flash netcred.py to ESP
3. Flash 'esp.py' to ESP as main.py
4. Close Thonny or chosen IDE so can Listen on Serial
5. Update REDACTEDcred.py to match -YOUR Email Username and Password (if using gmail need to generate an apppassword)
6. Rename REDACTEDcred.py to cred.py
7. On PC in Powershell in the Dir containing the .py run: py 'pc.py'
8. If Desired Visit and Interact with Web-Interface.
9. Check logs and email for proof of motion.

