import json
import sys
import network
import socket
import select
import time
from machine import Pin, SoftI2C, RTC
import ssd1306
from netcred import SSID, PASSWORD
import ntptime


# 1st chair Vars]
rtc = RTC()
buzzer = Pin(14, Pin.OUT) # Audio alarm
buzzer.value(0) # Off by default
monitoring_enabled = True # tru (default) system=on # false off 
m_sensor = Pin(27, Pin.IN) # MotionSensor init pin for data
i2c = SoftI2C(scl=Pin(22), sda=Pin(21)) # Init I2C + pins
display = ssd1306.SSD1306_I2C(128, 64, i2c) #  (Width, Height, I2C bus)
wlan = network.WLAN(network.STA_IF) # Set as Wifi Client
alarm_on = True # Init alarm set
cooldown_start = None # Init system to run on startup immediatley (w/o wait for cooldown)

def net_config(): # CONNECT TO WIFI AND GET IP to SEND
    wlan.active(True)
    wlan.connect(SSID, PASSWORD) # From netcred.py
    while not wlan.isconnected():
        time.sleep(0.5)
    portal = wlan.ifconfig()[0]
    return portal # return the esp's ip to send to pc

#2nd chair Vars
portal = net_config() #WEB-INTERFACE('PORTAL') - IP
ntp = False
try:
    ntptime.settime() # "Fetch the current time using time() and set the on-board RTC accordingly via machine.RTC."
    ntp = True
except Exception as e:
    print(f"Unable to Verify NTP, ERROR: {e}")
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM) #SET UP SOCKET ON HTTP
s.bind(('', 80)) # Bind all interfaces to Port 80 (HTTP)
s.listen(5) # up to 5 clients
# set up pollers to prvent blocking (ser and web)
poller = select.poll() 
poller.register(sys.stdin, select.POLLIN)
web_poller = select.poll()
web_poller.register(s, select.POLLIN)

def printscrn(): # When Receive 'Confirmation' FROM PC, Print Following to OLED SCREEN
    display.fill(0)
    display.text("Motion Alert", 0, 0) # Text, X, Y
    display.show()
    time.sleep(0.5)
    display.text("Say Cheese!", 0, 10)
    display.show()
    time.sleep(0.5)
    display.text("Pics Sent To", 0, 20)
    display.text("Remote Server!", 0, 30)
    display.show()
    time.sleep(3)
    display.fill(0)
    display.text("System Online", 10, 25) # text, x, y coord.
    display.show() # Print to Display    

def email_alert(): #IF RECEIVE 1 from pc display to oled
    if poller.poll(0): #wait 0 sec
        try:
            incoming_data = sys.stdin.readline().strip()
            if incoming_data == "1": #IF Get 'Confirmation' Message Email Has Been Sent
                printscrn() #Print warning to OLED
                return True # Set Bool here, So Can Call With IF in Main
            return False # Else
        except Exception as e:
            print(f"Error: {e}")
            logerr(e) # Log Error
        time.sleep(0.1)

def motion():# Detect Motion
    if m_sensor.value() == 1:
        return True
    return False

def alarm(): # Sound Buzzer for 1 Second
    if alarm_on == True:
        buzzer.value(1)
        time.sleep(1)
        buzzer.value(0)

def send_motion(portal): # Send "1" (Motion) AND Web-Portal-Ip TO pc)
    # SET JSON DICT (KEYS+VALUES)
    payload ={
        "Status": 1, "Portal": portal
    }
    #SENDME
    sendme = json.dumps(payload)
    print(sendme) #send via serial

def web_page():     # Web-Button Changes monitoring_enabled  --(True = armed, False = paused)--
    if monitoring_enabled:
        monitor_state = "ONLINE" #System ON
        button_state = "btn-on" #On Button
        button_msg = "Alert ON -click to disable" 
        button_swurl = "/?monitor=off" # HTML Click to Toggle ('Switch URL')
        led = "led1" # Indicator 'led' ON
        glo_txt = "glo-g" # Glow Effect Green
    else:
        monitor_state = "OFFLINE" #System OFF
        button_state = "btn-off" #OFF Button
        button_msg = "Alert OFF"
        button_swurl = "/?monitor=on" # HTML Click to Toggle ('Switch URL')
        led = "led0" # Indicator 'led' OFF
        glo_txt = "glo-r" # Glow Effect Red
# Multi-Line Py-String HTML Setting of Following: (COMMENTING IN PY CAUSE HTML COMMENTS ARE UGLY)
# Site Text, One Button to Toggle System's State, an Indicator 'LED' to Reflect state, along with Glowing, Colored Text, and Animated Keyframes...
# ... 'Rythmic-Light' Effect for On State
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Motion Sensor Detection System</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body {{ font-family: Arial; text-align: left; margin-top: 65px; background-color: #121212; color: #E0E0E0; }}
            .btn {{ padding: 15px 40px; font-size: 24px; margin: 10px; cursor: pointer; border: none; border-radius: 15px; }}
            .btn-on {{ background-color: #00FF00; color: black; }}
            .btn-off {{ background-color: #FF00FF; color: black; }}
            .status {{ font-size: 40px; font-weight: bold; margin-bottom: 35px; }}
            .indicator {{ display: inline-block; width: 28px; height: 33px; border-radius: 93%; margin-left: 75px; vertical-align: bottom; }}
            .led1 {{ background-color: #00FF00; animation: glow 2s ease-in-out infinite; }}
            .led0 {{ background-color: #150000; box-shadow: 0 0 12px #800000, 0 0 25px #121212; }}
            h1 {{ font-family: Impact, 'Arial Narrow', sans-serif; }}
            .glo-g {{ font-family: 'Courier New'; color: #00FF00; animation: g-tglow 2s ease-in-out infinite; }}
            .glo-r {{ font-family: 'Courier New'; color: #FF4B4B; animation: r-tglow 2s ease-in-out infinite; }}
            .purpose {{ font-family: Arial; color: #E0E0E0; text-shadow: 0 0 10px black; text-align: center; margin-top: 40px;}}
            @keyframes glow {{ 0% {{ box-shadow: 0 0 5px #00FF00; opacity: 0.5; }} 50% {{ box-shadow: 0 0 25px #00FF00; opacity: 1; }} 100% {{ box-shadow: 0 0 5px #00FF00; opacity: 0.5; }} }}
            @keyframes g-tglow {{ 0% {{ text-shadow: 0 0 10px black, 0 0 5px #00FF00; opacity: 0.5; }} 50% {{ text-shadow: 0 0 10px black, 0 0 20px #00FF00; opacity: 1; }} 100% {{ text-shadow: 0 0 10px black, 0 0 10px #00FF00; opacity: 0.5; }} }}
            @keyframes r-tglow {{ 0% {{ text-shadow: 0 0 10px black,  0 0 5px red; letter-spacing: 1.5px; opacity: 0.5; }} 50% {{ text-shadow: 0 0 10px black, 0 0 25px red; letter-spacing: 1.5px; opacity: 1; }} 100% {{ text-shadow: 0 0 10px black, 0 0 10px red; letter-spacing: 1.5px; opacity: 0.5; }} }}             
        </style>
    </head>
    <body>
        <h1>Click to Toggle <span class="indicator {led}"></span></h1>
        <div class="status">
            Current Alarm Status: <span class="{glo_txt}">{monitor_state}</span>
        </div>
        <a href="{button_swurl}"><button class="btn {button_state}">{button_msg}</button></a>
        <div class="purpose">
            Interface to Disable Motion Detection System
        </div>
    </body>
    </html>
    """
    return html

def websrv_pause(web_poller): #(Host WebServer Button to Pause IDS)
    global monitoring_enabled, alarm_on #TOGGLED by HTML Above GLOBAL LETS MODIFY AS NON LOCAL
    try:
        if web_poller.poll(0): #Poll without blocking 0 sec wait
            conn, addr = s.accept() # Accept Client Connections
            conn.settimeout(0.2)
            try:
                request = conn.recv(1024).decode('utf-8') # Check for Requests and Decode
                if not request:
                    return
                if '/?monitor=on' in request: # If Button Toggled ON, Set System ON
                    monitoring_enabled = True
                    alarm_on = True
                if '/?monitor=off' in request: # If Button Toggled OFF, Set System OFF
                    monitoring_enabled = False
                    alarm_on = False
                conn.send('HTTP/1.1 200 OK\n')
                conn.send('Content-Type: text/html\n')
                conn.send('Connection: close\n\n')
                conn.sendall(web_page()) # Display Updated Webpage 
            except Exception as e:
                print(f"Error: {e}")
                logerr(e)
            finally:
                conn.close()  # Close Connection to Free Resources
    except Exception as e:
        print(f"Error: {e}")
        logerr(e)

    
def scrn_init():
    display.fill(0) #(blank screen)
    display.text("System Online", 10, 25) # text, x, y coord.
    display.show() # Print to Display

def cooled_down(): #Implement Cooldown-Timer FROM PC -- IF CHANGE FROM 30 SEC -on pc- UPDATE MS BELOW TO MATCH --
    if cooldown_start is None: #SYS Armed On Start
        return True
    if time.ticks_diff(time.ticks_ms(), cooldown_start) >= 30000: #Sys Armed AFTER Timer
        return True
    else:
        return False # Sys Temp Disabled (Currently On Cooldown)

def esplog():
    if ntp == True: #IF NTP SYNCED
        ctime = rtc.datetime() # get date and time
        with open("IDS.log", "a") as f: # auto close file when done with 'with'
            f.write(f"Motion Detect Success at {ctime}\n") # create timestamp-log
    else:
        with open("IDS.log", "a") as f:
            f.write("Motion Detected!\nNTP Not Synced Unable to Generate Time-Stamp\n")

def logerr(e):
    try:
        if ntp == True: #IF NTP SYNCED
            ctime = rtc.datetime() # get date and time
            with open("IDS.log", "a") as f: #auto close file when done with 'with'
                f.write(f"Error: {e} at {ctime}\n") # create timestamp-log
        else:
            with open("IDS.log", "a") as f:
                f.write(f"Error {e} NTP Not Synced Unable to Generate Time-Stamp\n")
    except Exception as f:
        print(f"Error {f} unable to log error") # catch-all

def scrnpaus():
    display.fill(0)
    display.text("System Disarmed", 0, 0) # text, x, y coord.
    display.text("To Arm Visit", 0, 15)
    display.text("Web-Page", 0, 25)
    display.show() # Print to Display    
#MAIN
scrn_init()
while True:
    if email_alert():# Monitor for feedback from PC / poll for incoming serial
        cooldown_start = time.ticks_ms()
    websrv_pause(web_poller) # Host WebServer Button to pause motion detection
    if monitoring_enabled: # Detect Motion
        scrn_init() 
        if cooled_down():        
            detected = motion()
            if detected == True:
                send_motion(portal)#Send "1" to PC if detect motion (and turned web button on)
                alarm() # Buzzer
                try:
                    esplog() # Log Success With Timestamp
                except Exception as e:
                    logerr(e)
    else:
        scrnpaus()
    time.sleep(0.5)

