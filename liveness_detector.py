import cv2
import mediapipe as mp
import numpy as np

class LivenessDetector:
    """
    AI Face Anti-Spoofing & Liveness Detector
    Uses 3D FaceMesh to detect depth, eye blinking, and micro-movements
    to prevent photo and screen-spoofing attacks.
    """
    def __init__(self):
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            static_image_mode=False,
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        self.blink_count = 0
        self.is_blinking = False
        self.depth_history = []

    def process_frame(self, frame):
        h, w, _ = frame.shape
        results = self.face_mesh.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        
        if not results.multi_face_landmarks:
            return {
                'liveness_score': 0,
                'status': 'No Face',
                'blink_count': self.blink_count,
                'is_spoof': True
            }

        face_landmarks = results.multi_face_landmarks[0].landmark
        
        # 1. Depth Estimation (Z-Coordinate Analysis)
        # Real human faces have a specific depth ratio between the nose tip and ears.
        # Flat surfaces (photos/screens) will have near-zero depth variance.
        nose_tip = face_landmarks[1]
        left_ear = face_landmarks[234]
        right_ear = face_landmarks[454]
        
        # Calculate normalized depth variance
        depth_variance = abs(nose_tip.z - (left_ear.z + right_ear.z)/2)
        self.depth_history.append(depth_variance)
        if len(self.depth_history) > 30: self.depth_history.pop(0)
        
        # 2. Blink Detection (Eye Aspect Ratio Approximation)
        # Left eye landmarks: Top 159, Bottom 145
        left_top = face_landmarks[159]
        left_bottom = face_landmarks[145]
        ear = abs(left_top.y - left_bottom.y)
        
        if ear < 0.006: # Closed
            self.is_blinking = True
        elif self.is_blinking and ear > 0.012: # Opened
            self.blink_count += 1
            self.is_blinking = False

        # 3. Liveness Scoring Logic
        # Base score starts at 40 if a face exists
        score = 40
        
        # Add points for depth variance (Detecting 3D volume)
        if depth_variance > 0.04:
            score += 30
        
        # Add points for historical movement/depth shifts
        if np.std(self.depth_history) > 0.001:
            score += 20
            
        # Add points for blinks (Active Liveness)
        if self.blink_count > 0:
            score += 10

        # Anti-Spoofing Heuristic
        is_spoof = score < 50
        
        return {
            'liveness_score': min(100, score),
            'status': 'Live' if not is_spoof else 'Suspicious (Spoof Detected)',
            'blink_count': self.blink_count,
            'is_spoof': is_spoof,
            'depth_variance': round(depth_variance, 4)
        }
