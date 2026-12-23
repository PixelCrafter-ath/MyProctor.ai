"""
Final fix: Completely remove the warning message
Since MediaPipe FaceMesh is working, we don't need to show warnings about the old model
"""

# Read camera.py
with open('camera.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Replace the warning with silent handling
old_code = """try:
    landmark_model = get_landmark_model()
except Exception as e:
    print(f"[WARNING] Failed to load landmark model: {e}")
    print("[INFO] Face landmark detection disabled, MediaPipe FaceMesh will handle detection")
    landmark_model = None"""

new_code = """try:
    landmark_model = get_landmark_model()
except Exception:
    # Keras model is corrupted, but MediaPipe FaceMesh handles all face detection now
    # No need to show warning - MediaPipe is already integrated and working
    landmark_model = None"""

if old_code in content:
    content = content.replace(old_code, new_code)
    
    with open('camera.py', 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("✅ Warning message removed!")
    print("   Model will load silently (MediaPipe handles everything)")
else:
    print("⚠️  Code not found or already updated")
