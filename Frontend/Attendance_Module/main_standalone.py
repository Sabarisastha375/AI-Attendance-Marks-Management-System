import cv2
import face_recognition
import os
import pickle
import numpy as np
from datetime import datetime

# ---------------- MySQL Setup ---------------- #
import mysql.connector
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Abishek27",  # Updated to match backends
    database="kcet"   
)
cursor = db.cursor(dictionary=True)

# ---------------- Load Encodings & Names ---------------- #
def load_mysql_names():
    global rollno_to_name, cursor
    rollno_to_name = {}
    try:
        cursor.execute("SELECT rollno, name FROM users WHERE profession='student'")
        for row in cursor.fetchall():
            rollno_to_name[row['rollno']] = row['name']
        print(f"✅ Loaded {len(rollno_to_name)} student names from DB")
    except Exception as e:
        print(f"⚠ DB names load error: {e}")

PICKLE_PATH = "encodings.pickle"
if os.path.exists(PICKLE_PATH) and os.stat(PICKLE_PATH).st_size > 0:
    with open(PICKLE_PATH, "rb") as f:
        data = pickle.load(f)
        encodeListKnown = list(data.values())
        classNames = list(data.keys())
        print("✅ Loaded encodings from pickle")
else:
    print("⚠ No pickle found - run python app.py /train first")
    encodeListKnown = []
    classNames = []

load_mysql_names()

# ---------------- Encoding Functions ---------------- #
def findEncodings(images):
    encodeList = []
    for img in images:
        rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        enc = face_recognition.face_encodings(rgb)
        if enc:
            encodeList.append(enc[0])
        else:
            print("⚠ No face found in image")
    return encodeList


def encode():
    encodeListKnown = findEncodings(images)
    data = dict(zip(classNames, encodeListKnown))

    with open("encodings.pickle", "wb") as f:  # New pickle name consistent
        pickle.dump(data, f, protocol=pickle.HIGHEST_PROTOCOL)

    return encodeListKnown


# ---------------- Load Encodings ---------------- #
PICKLE_PATH = "encodings.pickle"
if os.path.exists(PICKLE_PATH) and os.stat(PICKLE_PATH).st_size > 0:
    with open(PICKLE_PATH, "rb") as f:
        data = pickle.load(f)
        encodeListKnown = list(data.values())
        classNames = list(data.keys())
else:
    encodeListKnown = encode()

# ---------------- Attendance ---------------- #
def markAttendance(rollno):
    csv_path = "Attendance.csv"
    if not os.path.exists(csv_path):
        with open(csv_path, "w") as f:
            f.write("Rollno,Time\n")

    with open(csv_path, "r+") as f:
        lines = f.readlines()
        rollnos = [line.split(",")[0] for line in lines if line.strip()]

        if rollno not in rollnos:
            now = datetime.now().strftime("%H:%M:%S")
            f.write(f"{rollno},{now}\n")
            print(f"✅ {rollno_to_name.get(rollno, rollno)} marked at {now}")

# ---------------- Camera Loop (Standalone) ---------------- #
def run_camera():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Camera not accessible. Check if in use.")
        return

    print("👁 Live detection started. Press 'q' to quit.")
    
    while True:
        success, img = cap.read()
        if not success:
            continue

        imgS = cv2.resize(img, (0, 0), fx=0.25, fy=0.25)
        imgS = cv2.cvtColor(imgS, cv2.COLOR_BGR2RGB)

        facesCurFrame = face_recognition.face_locations(imgS)
        encodesCurFrame = face_recognition.face_encodings(imgS, facesCurFrame)

        for encodeFace, faceLoc in zip(encodesCurFrame, facesCurFrame):
            faceDis = face_recognition.face_distance(encodeListKnown, encodeFace)
            if len(faceDis) == 0:
                continue

            matchIndex = np.argmin(faceDis)

            if face_recognition.compare_faces(encodeListKnown, encodeFace)[matchIndex]:
                rollno = classNames[matchIndex]
                name = rollno_to_name.get(rollno, rollno)

                markAttendance(rollno)

                y1, x2, y2, x1 = [v * 4 for v in faceLoc]
                cv2.rectangle(img, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.rectangle(img, (x1, y2 - 35), (x2, y2), (0, 255, 0), cv2.FILLED)
                cv2.putText(img, name, (x1 + 6, y2 - 6), cv2.FONT_HERSHEY_COMPLEX, 1, (255, 255, 255), 2)

        cv2.imshow("AI Attendance - Standalone (Press Q to Exit)", img)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()

# ---------------- Run ---------------- #
if __name__ == "__main__":
    print("🖥️ Standalone camera attendance marker")
    print("Note: Use Flask app.py for web/React integration")
    run_camera()

