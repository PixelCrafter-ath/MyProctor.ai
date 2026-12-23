"""Fix camera.py to handle corrupted landmark model gracefully"""

# Read the file
with open('camera.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Replace the problematic line
old_line = "landmark_model = get_landmark_model()"
new_lines = """try:
    landmark_model = get_landmark_model()
except Exception as e:
    print(f"[WARNING] Failed to load landmark model: {e}")
    print("[INFO] Face landmark detection disabled, MediaPipe FaceMesh will handle detection")
    landmark_model = None"""

if old_line in content:
    content = content.replace(old_line, new_lines)
    
    # Write back
    with open('camera.py', 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("✅ camera.py fixed successfully!")
    print("   Added try-except block for landmark model loading")
else:
    print("⚠️  Line not found or already fixed")
    print("   Checking if fix is already applied...")
    
    if "try:" in content and "landmark_model = get_landmark_model()" in content:
        print("✅ Fix already applied!")
    else:
        print("❌ Could not find the line to fix")
