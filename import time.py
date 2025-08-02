import time
import cv2
import dlib
import pyttsx3
from scipy.spatial import distance
import serial
import os
import requests

# Constants
EYE_ASPECT_RATIO_THRESHOLD = 0.25
DROWSINESS_TIME = 3  # seconds
ALERT_DURATION = 8  # seconds
RELAY_REACTIVATION_TIME = 10  # seconds after which relay should turn back on

# Initialize text-to-speech engine
audiogen = pyttsx3.init()

# Setting up the camera
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("Error: Camera not accessible. Exiting...")
    exit()

# Initialize face detector and facial landmark predictor
shape_predictor_path = "shape_predictor_68_face_landmarks.dat"
if not os.path.exists(shape_predictor_path):
    print("Error: shape_predictor_68_face_landmarks.dat file not found.")
    exit()

try:
    face_detector = dlib.get_frontal_face_detector()
    dlib_facelandmark = dlib.shape_predictor(shape_predictor_path)
except Exception as e:
    print(f"Error: {e}")
    exit()

# Initialize serial communication with Arduino (Adjust COM port as necessary)
try:
    ser = serial.Serial('COM6', 9600)  # Change COM6 to your correct serial port
except serial.SerialException:
    print("Error: Could not open serial port. Exiting...")
    exit()

# Function to calculate eye aspect ratio
def detect_eye(eye):
    poi_A = distance.euclidean(eye[1], eye[5])
    poi_B = distance.euclidean(eye[2], eye[4])
    poi_C = distance.euclidean(eye[0], eye[3])
    aspect_ratio_eye = (poi_A + poi_B) / (2 * poi_C)
    return aspect_ratio_eye

# Function to get GPS location
def get_gps_location():
    try:
        response = requests.get("https://ipinfo.io/json")
        data = response.json()
        location = data.get("loc", "Unknown")
        return location  # Returns "latitude,longitude"
    except Exception as e:
        return "Error"

# Start time for drowsiness detection
start_time = None
relay_off_time = None  # Track when relay was turned off

# Main loop to process video frames
while True:
    ret, frame = cap.read()
    if not ret:
        print("Error: Unable to read from camera. Exiting...")
        break

    # Resize frame for better performance
    frame = cv2.resize(frame, (640, 480))
    gray_scale = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = face_detector(gray_scale)

    for face in faces:
        face_landmarks = dlib_facelandmark(gray_scale, face)
        left_eye, right_eye = [], []

        # Get coordinates for eyes
        for n in range(36, 42):
            left_eye.append((face_landmarks.part(n).x, face_landmarks.part(n).y))
        for n in range(42, 48):
            right_eye.append((face_landmarks.part(n).x, face_landmarks.part(n).y))

        # Calculate aspect ratios for eyes
        right_eye_ratio = detect_eye(right_eye)
        left_eye_ratio = detect_eye(left_eye)
        eye_ratio = (left_eye_ratio + right_eye_ratio) / 2

        # Check for drowsiness
        if eye_ratio < EYE_ASPECT_RATIO_THRESHOLD:
            if start_time is None:
                start_time = time.time()
            elif time.time() - start_time >= DROWSINESS_TIME:
                cv2.putText(frame, "DROWSINESS DETECTED", (50, 100),
                            cv2.FONT_HERSHEY_PLAIN, 2, (21, 56, 210), 3)
                audiogen.say("Please wake up")
                audiogen.runAndWait()

                # Send relay deactivation command and GPS location to Arduino
                location = get_gps_location()
                if location != "Error":
                    # Trigger relay activation and send SMS + Call commands
                    ser.write(f"RELAY\n".encode())  # Relay ON command
                    time.sleep(2)  # Give Arduino time to react
                    ser.write(f"SMS:+918247615947:Drowsiness detected. Location: {location}\n".encode())  # Send SMS
                    time.sleep(2)  # Allow SMS to send
                    ser.write(f"CALL:+918247615947\n".encode())  # Make call
                    print(f"Relay activated. Location sent: {location}")
                else:
                    print("Error fetching GPS location.")
                
                start_time = None  # Reset after action
                time.sleep(ALERT_DURATION)  # Wait for alert duration
                ser.write(b"RELAY\n")  # Turn relay back off
                relay_off_time = time.time()  # Record the time when relay was turned off
        else:
            start_time = None

    # Check if relay has been off for 10 seconds and turn it back on
    if relay_off_time is not None and time.time() - relay_off_time >= RELAY_REACTIVATION_TIME:
        print("10 seconds passed, turning relay back on.")
        ser.write(b"RELAY\n")  # Trigger relay back on
        relay_off_time = None  # Reset the relay off time once it's turned on again

    # Display the frame with detection results
    cv2.imshow("Drowsiness Detector", frame)
    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'):
        break

# Release resources
cap.release()
cv2.destroyAllWindows()
    