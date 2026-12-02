import time
import json
import serial
import cv2
import smtplib #Connect to email server, send email
from datetime import datetime
from pathlib import Path
from email.message import EmailMessage # email structure (body, attachments )
from cred import email_user, email_pass

#INIT VARIABLES 
projectdir = Path(__file__).resolve().parent #Sets current dir containing file as path for log n recording 
# Get path, __file__ pathname of the file, Resolve Absolute path Of the Parent of the File (AKA the Current Dir)
photobasedir = projectdir / "proof" #Sets photo dir
logfile = projectdir / "when" / "caughtlog.log" #set log file name/path
photobasedir.mkdir(parents=True, exist_ok=True) # any missing parents of this path are created as needed, FileExistsError will not be raised 
logfile.parent.mkdir(parents=True, exist_ok=True)
cool_down = 30 #How long rest after pics sent b4 start re-monitor
COM_PORT = "COM6"
BAUD_RATE = 115200
camera = cv2.VideoCapture(0) #Initialize Camera (Opens a video using data stream)
recording_time = 7 #SECONDS DURATION (# of pics)
print(f"Connecting to esp32")

#FUNction to take and save pics to their own dir when motion activates
def lognpic (photodir):
    timeof = datetime.now().strftime(   # Return date and time as a string
        "%Y-%m-%d_%H-%M-%S"
    )
    # TAKE PICTURE WITH WEBCAM save to thier own dir
    filename = photodir / f"photo_{timeof}.jpg" # name with timestamp (PATH: dirpath, do 'dirpath / name.)
    success, frame = camera.read() # camera.read outputs 2 vars success/false bool and frame (Grabs, decodes and returns the next video frame.) 
    if success:
        cv2.imwrite(str(filename), frame) #save the frame to the filename(typecast name as string) (Saves an image to a specified file. )
    time.sleep(1)    # 1 FPS

def startnlog(): #Log initial time and create unique folder for each set of pics for sending
    init_timeof = datetime.now().strftime(
        "%Y-%m-%d_%H-%M-%S"
        )
    with open (logfile, "a") as f: # WRITE TO LOG
        f.write(f"Time: {init_timeof}\n")
    photodir = photobasedir / f"{init_timeof}"#Create dir for this set of photos
    photodir.mkdir(parents=True, exist_ok=True)
    return photodir

def sendmail(photodir):
    msg = EmailMessage()#make email message container object w/ default policy
    msg["From"] = email_user
    msg["To"] = email_user
    msg["Subject"] = "Motion Alert Near PC"
    msg.set_content("Motion Detected, Surveilance Attached!") #Text body
    photos = list(photodir.glob("*.jpg")) #make list of all the pics in their unique dir
    if not photos:
        return False
    try:
        for photo in photos:
            with open(photo, "rb") as f: #open jpg as binary data
                msg.add_attachment(
                    f.read(),
                    maintype="image",
                    subtype="jpeg",
                    filename=photo.name
                )
        print("Connecting Email")
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp: #Use smtp on port 465 for implicit tls (587 is starttls)
            print("Email Active")
            try:
                smtp.login(email_user, email_pass)
                print("Account Readied")
            except:
                print("login failed")
            smtp.send_message(msg)
            print("Sent!")
        return True
    except Exception as e:
        print(f"Error: {e}")
        return False

#MAIN
try:
    with serial.Serial( # Open the serial port and ensure it closes automatically
        port=COM_PORT,
        baudrate=BAUD_RATE,
        timeout=1
    ) as ser: # Bind the open serial connection object to the variable `ser`
        print("Connected!")
        while True:    # Check the Serial wire for incoming data
            incoming_data = ser.readline().decode("utf-8", errors = "ignore").strip()
            if not incoming_data: #IF NO DATA CONTINUE LOOP
                continue
            if not incoming_data.startswith("{"): #DISREGARD BOOT DATA ONLY LOOK FOR JSON
                continue
            try: #get json data to py dictionary
                jdiction = json.loads(incoming_data)
                pictru = jdiction.get("Status", 0)
                srvadd = jdiction.get("Portal")
            except Exception as e:
                print(f"Error: {e}")
                continue
            if pictru > 0: #IF motion detected (esp data tru)
                if not camera.isOpened(): # if !(Returns true if video capturing has been initialized already.)
                    camera = cv2.VideoCapture(0)
                photodir = startnlog()            
                for i in range (recording_time):
                    lognpic(photodir) # take(log) pics (picturelog)
                if sendmail(photodir): # send pic via email / SEND "COMPLETED" TO ESP
                    ser.write(b"1\n")
                print(f"Cooldown set for {cool_down}seconds, visit {srvadd} to disable monitoring.") # SLEEP x Secs
                time.sleep(cool_down)
                ser.reset_input_buffer() #ignore data sent during cooldown                   
            else:
                continue
except Exception as e:
    print(f"Error: {e}")
    time.sleep(0.1) # Small delay to prevent locking the CPU
finally:
    camera.release() #Closes video file or capturing device. 