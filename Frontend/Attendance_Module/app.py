from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import cv2
import numpy as np
from datetime import datetime
import mysql.connector

# Try importing face_recognition, fallback gracefully
try:
    import face_recognition
    FACE_RECOGNITION_AVAILABLE = True
    print("✅ face_recognition library loaded successfully")
except ImportError:
    FACE_RECOGNITION_AVAILABLE = False
    print("⚠ face_recognition not available, using OpenCV fallback only")

app = Flask(__name__)
app.secret_key = "any_secret_key"

# CORS for React Vite dev server
CORS(app)

# MySQL Setup - consistent password with Node backend
db_config = {
    'host': "localhost",
    'user': "root",
    'password': "Abishek27",  # Consistent with Node.js
    'database': "kcet"
}
db = mysql.connector.connect(**db_config)
cursor = db.cursor(dictionary=True)
print("✅ MySQL connected")

# Paths
TRAINING_PATH = "./Training_images"
PICKLE_PATH = "./encodings.pickle"
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

# Global state
encodeListKnown = []
classNames = []
rollno_to_name = {}

def load_mysql_names():
    """Load rollno to name mapping from DB"""
    global rollno_to_name
    rollno_to_name = {}
    try:
        cursor.execute("SELECT rollno, name FROM users WHERE profession='student'")
        for row in cursor.fetchall():
            rollno_to_name[row['rollno']] = row['name']
        print(f"✅ Loaded {len(rollno_to_name)} student names from DB")
    except Exception as e:
        print(f"⚠ DB names load error: {e}")

def load_face_recognition_encodings():
    """Load proper face_recognition 128D encodings if library available"""
    global encodeListKnown, classNames
    encodeListKnown = []
    classNames = []
    
    if not os.path.exists(TRAINING_PATH):
        print(f"⚠ Training path not found: {TRAINING_PATH}")
        return []
    
    image_files = [f for f in os.listdir(TRAINING_PATH) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
    print(f"📸 Found {len(image_files)} training images")
    
    for filename in image_files:
        rollno = os.path.splitext(filename)[0]
        img_path = os.path.join(TRAINING_PATH, filename)
        
        # Use OpenCV for more robust reading of images instead of PIL
        image = cv2.imread(img_path)
        if image is not None:
            image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            try:
                face_encodings = face_recognition.face_encodings(image)
                
                if len(face_encodings) > 0:
                    encodeListKnown.append(face_encodings[0])
                    classNames.append(rollno)
                    print(f"✅ Encoded {rollno}")
                else:
                    print(f"⚠ No face found in {filename}")
            except Exception as e:
                print(f"⚠ Error encoding {filename}: {e}")
        else:
            print(f"⚠ Failed to read image: {filename}")
    
    print(f"✅ Loaded {len(encodeListKnown)} face_recognition encodings")
    return len(encodeListKnown) > 0

def load_opencv_encodings():
    """Fallback: OpenCV histogram encodings"""
    global encodeListKnown, classNames
    images = []
    classNames = []
    
    for file in os.listdir(TRAINING_PATH):
        rollno = os.path.splitext(file)[0]
        img_path = os.path.join(TRAINING_PATH, file)
        img = cv2.imread(img_path)
        if img is not None:
            images.append(img)
            classNames.append(rollno)
    
    encodeListKnown = []
    for img in images:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.1, 4)
        if len(faces) > 0:
            x, y, w, h = faces[0]
            face_roi = gray[y:y+h, x:x+w]
            face_resized = cv2.resize(face_roi, (100, 100))
            encodeListKnown.append(face_resized.flatten())
    
    print(f"📊 Loaded {len(encodeListKnown)} OpenCV histogram encodings")
    return len(encodeListKnown) > 0

def load_encodings():
    """Main loader: prefer face_recognition, fallback CV2"""
    global encodeListKnown, classNames
    
    # Try pickle first if face_recognition available
    if FACE_RECOGNITION_AVAILABLE and os.path.exists(PICKLE_PATH):
        try:
            import pickle
            with open(PICKLE_PATH, 'rb') as f:
                data = pickle.load(f)
                encodeListKnown = list(data.values())
                classNames = list(data.keys())
                print(f"✅ Loaded {len(encodeListKnown)} from pickle")
                return True
        except:
            print("⚠ Pickle load failed")
    
    # Live encoding
    success = False
    if FACE_RECOGNITION_AVAILABLE:
        success = load_face_recognition_encodings()
    if not success:
        success = load_opencv_encodings()
    
    # Save pickle if face_recognition used
    if FACE_RECOGNITION_AVAILABLE and success:
        try:
            import pickle
            data = dict(zip(classNames, encodeListKnown))
            with open(PICKLE_PATH, 'wb') as f:
                pickle.dump(data, f)
            print("💾 Encodings saved to pickle")
        except Exception as e:
            print(f"⚠ Pickle save error: {e}")
    
    return success

@app.route('/health', methods=['GET'])
def health():
    return jsonify({
        "status": "healthy",
        "face_recognition": FACE_RECOGNITION_AVAILABLE,
        "encodings_loaded": len(encodeListKnown),
        "students_known": len(rollno_to_name),
        "training_images": len(os.listdir(TRAINING_PATH)) if os.path.exists(TRAINING_PATH) else 0
    })

@app.route("/students", methods=["GET"])
def get_students():
    year = request.args.get("year")
    dept = request.args.get("dept")
    section = request.args.get("section")
    if not all([year, dept, section]):
        return jsonify([])
    try:
        year = int(year)
    except:
        return jsonify([])
    sql = """
        SELECT rollno, name FROM users 
        WHERE year=%s AND dept=%s AND section=%s AND profession='student'
    """
    cursor.execute(sql, (year, dept, section))
    return jsonify(cursor.fetchall())

@app.route("/train", methods=["POST"])
def train():
    try:
        load_encodings()
        load_mysql_names()
        return jsonify({
            "message": f"Training completed!", 
            "encodings": len(encodeListKnown),
            "method": "face_recognition" if FACE_RECOGNITION_AVAILABLE and len(encodeListKnown) > 0 else "opencv"
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/detect-faces", methods=["POST"])
def detect_faces():
    if "image" not in request.files:
        return jsonify({"error": "No image"}), 400

    file = request.files["image"]
    npimg = np.frombuffer(file.read(), np.uint8)
    img = cv2.imdecode(npimg, cv2.IMREAD_COLOR)
    if img is None:
        return jsonify({"error": "Invalid image"}), 400

    # ── face_recognition path (accurate 128D encodings) ──
    if FACE_RECOGNITION_AVAILABLE and len(encodeListKnown) > 0:
        rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

        # Resize large images for speed while keeping accuracy
        h, w = rgb_img.shape[:2]
        scale = 1.0
        if max(h, w) > 1200:
            scale = 800 / max(h, w)
            rgb_img = cv2.resize(rgb_img, (int(w * scale), int(h * scale)))
            
        rgb_img = np.ascontiguousarray(rgb_img, dtype=np.uint8)

        face_locations = face_recognition.face_locations(rgb_img, model="hog")
        face_encodings = face_recognition.face_encodings(rgb_img, face_locations)

        print(f"🎯 face_recognition mode — detected {len(face_locations)} faces")

        detected_faces = []
        for encoding, (top, right, bottom, left) in zip(face_encodings, face_locations):
            # Scale bounding box back to original image size
            if scale != 1.0:
                top    = int(top    / scale)
                right  = int(right  / scale)
                bottom = int(bottom / scale)
                left   = int(left   / scale)

            matches = face_recognition.compare_faces(encodeListKnown, encoding, tolerance=0.5)
            face_distances = face_recognition.face_distance(encodeListKnown, encoding)

            rollno, name, confidence = "Unknown", "Unknown", 0.0
            if len(face_distances) > 0:
                best_idx = np.argmin(face_distances)
                if matches[best_idx]:
                    rollno = classNames[best_idx]
                    name = rollno_to_name.get(rollno, rollno)
                    confidence = round(1.0 - float(face_distances[best_idx]), 2)
                    print(f"  ✅ {rollno} — {name}  (dist={face_distances[best_idx]:.3f})")
                else:
                    print(f"  ❌ Unknown (min dist={float(np.min(face_distances)):.3f})")

            detected_faces.append({
                "rollno": rollno,
                "name": name,
                "confidence": confidence,
                "box": {"top": int(top), "right": int(right), "bottom": int(bottom), "left": int(left)},
                "color": "green" if rollno != "Unknown" else "pink"
            })

        print(f"🔍 Returning {len(detected_faces)} faces (face_recognition)")
        return jsonify({
            "faces": detected_faces,
            "total_faces": len(detected_faces),
            "method": "face_recognition"
        })

    # ── OpenCV Haar-cascade fallback ──
    print("🔄 Using OpenCV fallback mode")
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.equalizeHist(gray)

    # Resize large images for better detection
    h, w = img.shape[:2]
    cv_scale = 1.0
    if max(w, h) > 1000:
        cv_scale = 800 / max(w, h)
        new_w, new_h = int(w * cv_scale), int(h * cv_scale)
        img = cv2.resize(img, (new_w, new_h))
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        gray = cv2.equalizeHist(gray)
        print(f"📏 Image resized to {new_w}x{new_h}")

    faces = face_cascade.detectMultiScale(
        gray, scaleFactor=1.05, minNeighbors=3,
        minSize=(30, 30), maxSize=(400, 400)
    )

    # Try profile cascade if frontal didn't find anything
    if len(faces) == 0:
        profile_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_profileface.xml')
        faces = profile_cascade.detectMultiScale(
            gray, scaleFactor=1.05, minNeighbors=3,
            minSize=(30, 30), maxSize=(400, 400)
        )
        print("🔄 Used profile cascade")

    print(f"🔍 Raw faces detected: {len(faces)}")

    detected_faces = []
    threshold = 25000000
    for i, (x, y, fw, fh) in enumerate(faces):
        # Scale box back to original coords
        ox, oy = int(x / cv_scale), int(y / cv_scale)
        ow, oh = int(fw / cv_scale), int(fh / cv_scale)

        face_roi = gray[y:y+fh, x:x+fw]
        if face_roi.size == 0:
            continue
        face_resized = cv2.resize(face_roi, (100, 100))
        face_encoding = face_resized.flatten()

        rollno, confidence = "Unknown", 0.0
        name = "Unknown"

        if len(encodeListKnown) > 0:
            min_dist = float('inf')
            match_idx = -1
            for idx, known_enc in enumerate(encodeListKnown):
                dist = np.sum((known_enc.astype(float) - face_encoding.astype(float)) ** 2)
                if dist < min_dist:
                    min_dist = dist
                    match_idx = idx

            if match_idx >= 0 and min_dist < threshold:
                rollno = classNames[match_idx]
                confidence = round(max(0, 1 - (min_dist / threshold)), 2)
                print(f"  MATCH: {rollno} conf={confidence}")
            else:
                print(f"  NO MATCH (min_dist={min_dist:.0f})")

        name = rollno_to_name.get(rollno, rollno)

        detected_faces.append({
            "rollno": rollno,
            "name": name,
            "confidence": confidence,
            "box": {"top": oy, "right": ox + ow, "bottom": oy + oh, "left": ox},
            "color": "pink"
        })

    print(f"🔍 Final detected faces: {len(detected_faces)}")
    return jsonify({
        "faces": detected_faces,
        "total_faces": len(detected_faces),
        "method": "opencv",
        "debug": f"raw_faces={len(faces)}, threshold={threshold}"
    })

if __name__ == "__main__":
    load_encodings()
    load_mysql_names()
    print("🚀 Starting improved Flask face detection server on http://localhost:5001")
    print(f"Method: {'face_recognition' if FACE_RECOGNITION_AVAILABLE else 'opencv'}")
    app.run(host="0.0.0.0", port=5001, debug=True, use_reloader=False)

