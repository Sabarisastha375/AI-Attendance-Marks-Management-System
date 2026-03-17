# Face Recognition Fix Plan
## Information Gathered
- **Problem**: OpenCV fallback active, threshold=8M too strict (dists 15M-90M)
- **Files analyzed**: app.py (main), facerecog.py, requirements.txt, main_standalone.py
- **Training images**: 6 students (22ucs032,036,083,114,129,151) exist ✓
- **face_recognition**: Installed but not triggering matches
- **Current encodings**: Mixed 128D vectors vs 10k-dim histograms → mismatch

## Detailed Plan
### 1. app.py Changes (Primary)
```
- Increase OpenCV threshold: 8000000 → 25000000 (covers log min_dists)
- Add debug prints: method used, encoding dims, sample dists
- Remove early return from face_recognition block (force both modes)
- Add tolerance=0.5 → 0.7 testing for face_recognition
- Normalize image preprocessing (resize/equalize consistent)
```
### 2. Re-train Encodings
```
- Add /retrain endpoint: force face_recognition encodings
- Save dim info in pickle metadata
```
### 3. requirements.txt (Verified)
```
✓ face_recognition>=1.3.0, dlib, cmake present
```

## Dependent Files
- **Primary**: `Frontend/Attendance_Module/app.py`
- **Secondary**: `Frontend/Attendance_Module/encodings.pickle` (regenerate)
- **Test**: `Frontend/Attendance_Module/requirements.txt`

## Follow-up Steps
1. Edit app.py with threshold=25M, tolerance=0.7
2. Run `cd Frontend/Attendance_Module && python app.py` → POST /train
3. Test `/detect-faces` with same image → expect matches
4. If face_recognition fails → check dlib build
5. Update TODO_attendance.md with progress
6. Command: `curl -X POST -F "image=@test_image.jpg" http://localhost:5001/detect-faces`

**Approve plan?** Shall I proceed with edits?

