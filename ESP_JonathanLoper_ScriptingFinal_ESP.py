import json
import sys
import network
import socket
import select
import time
from machine import Pin, SoftI2C
import ssd1306
from netcred import SSID, PASSWORD

# 1st chair Vars
buzzer = Pin(14, Pin.OUT) #Audio alarm
buzzer.value(0) #Off by default
monitoring_enabled = True #tru (default) on #false off 
m_sensor = Pin(27, Pin.IN) #MotionSensor init pin for data
i2c = SoftI2C(scl=Pin(22), sda=Pin(21)) # Init I2C + pins
display = ssd1306.SSD1306_I2C(128, 64, i2c) #  (Width, Height, I2C bus)
wlan = network.WLAN(network.STA_IF)
alarm_on = True
cooldown_start = None

def net_config(): #CONNECT TO WIFI AND GET IP
    wlan.active(True)
    wlan.connect(SSID, PASSWORD)
    while not wlan.isconnected():
        time.sleep(0.5)
    portal = wlan.ifconfig()[0]
    return portal

#2nd chair Vars
portal = net_config() #WEBPORTAL IP
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM) #SET UP SOCKET ON HTTP
s.bind(('', 80))
s.listen(5) # up to 5 clients
# set up pollers to prvent blocking
poller = select.poll() 
poller.register(sys.stdin, select.POLLIN)
web_poller = select.poll()
web_poller.register(s, select.POLLIN)

def printscrn():
    display.fill(0)
    display.text("Motion Alert", 0, 0)
    display.show()
    time.sleep(0.5)
    display.text("Say Cheese!", 0, 10)
    display.show()
    time.sleep(0.5)
    display.text("Pics Sent To", 0, 20)
    display.text("Remote Server!", 0, 30)
    display.show()

def email_alert(): #IF RECEIVE 1 from pc display to oled
    if poller.poll(0): #wait 0 sec
        try:
            incoming_data = sys.stdin.readline().strip()
            if incoming_data == "1": #IF Get message email has been sent
                printscrn() #Print warning to oled
                return True
            return False
        except Exception as e:
            print(f"Error: {e}")
        time.sleep(0.1)

def motion():#NEED TO MAKE FUNCTION (detect motion)
    #detect
    if m_sensor.value() == 1:
        return True
    return False

def alarm(): #ADD FUNCTION
    if alarm_on == True:
        buzzer.value(1)
        time.sleep(1)
        buzzer.value(0)

def send_motion(portal): #NEED MAKE FUNCITON (SENd "1" AND WEB PORTAL IP TO pc)
    #USE JSON DICT WITH KEYS
    payload ={
        "Status": 1, "Portal": portal
    }
    #SEND
    sendme = json.dumps(payload)
    print(sendme)

def web_page():
    if monitoring_enabled:
        monitor_state = "ONLINE"
        button_state = "btn-on"
        button_msg = "Alert ON -click to disable"
        button_swurl = "/?monitor=off"
        led = "led1"
        glo_txt = "glo-g"
    else:
        monitor_state = "OFFLINE"
        button_state = "btn-off"
        button_msg = "Alert OFF"
        button_swurl = "/?monitor=on"
        led = "led0"
        glo_txt = "glo-r"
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

def websrv_pause(web_poller): #NEED MAKE FUNCITON (Host WebServer Button to pause motion detection)
    global monitoring_enabled, alarm_on
    try:
        if web_poller.poll(0):
            conn, addr = s.accept()
            conn.settimeout(0.2)
            try:
                request = conn.recv(1024).decode('utf-8')
                if not request:
                    return
                if '/?monitor=on' in request:
                    monitoring_enabled = True
                    alarm_on = True
                if '/?monitor=off' in request:
                    monitoring_enabled = False
                    alarm_on = False
                conn.send('HTTP/1.1 200 OK\n')
                conn.send('Content-Type: text/html\n')
                conn.send('Connection: close\n\n')
                conn.sendall(web_page())
            except Exception as e:
                print(f"Error: {e}")
            finally:
                conn.close()
    except Exception as e:
        print(f"Error: {e}")
    # Web button changes monitoring_enabled
    # True = armed, False = paused
    
def scrn_init():
    display.fill(0) #(clear screen)
    display.text("System Online", 10, 25) # text, x_coord, y_coord
    display.show()

def cooled_down(): #Implement the cooldown timer from pc IF CHANGE FROM 30 SEC UPDATE MS BELOW TO MATCH
    if cooldown_start is None:
        return True
    if time.ticks_diff(time.ticks_ms(), cooldown_start) >= 30000:
        return True
    else:
        return False
#MAIN
scrn_init()
while True:
    if email_alert():# Monitor for feedback from PC / poll for incoming serial
        cooldown_start = time.ticks_ms()
    websrv_pause(web_poller) # Host WebServer Button to pause motion detection
    if monitoring_enabled: # Detect Motion 
        if cooled_down():        
            detected = motion()
            if detected == True:
                send_motion(portal)#Send "1" to PC if detect motion (and turned web button on)
                alarm()
    time.sleep(0.5)
