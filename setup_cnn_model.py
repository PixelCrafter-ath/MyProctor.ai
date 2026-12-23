"""
Setup CNN Facial Landmark Model
This script helps you set up the downloaded model
"""

import os
import shutil
from pathlib import Path

print("=" * 70)
print("🔧 CNN Facial Landmark Model Setup")
print("=" * 70)

# Check current model location
current_model = "models/pose_model/saved_model.pb"
print(f"\n📁 Current model location: {current_model}")

if os.path.exists(current_model):
    size = os.path.getsize(current_model)
    print(f"   File size: {size / 1024:.1f} KB")
    
    if size < 1000000:  # Less than 1MB
        print("   Status:  CORRUPTED (too small)")
    else:
        print("   Status: Looks good")
else:
    print("   Status: File not found")

print("\n" + "=" * 70)
print(" Instructions:")
print("=" * 70)

print("""
1. Locate the downloaded model files from GitHub
   - The repository: https://github.com/yinguobing/cnn-facial-landmark
   
2. Look for these files:
   - saved_model.pb (TensorFlow SavedModel format)
   - OR .h5 file (Keras HDF5 format)
   - OR checkpoint files (.ckpt)
   
3. The model should be in one of these formats:
   a) SavedModel directory with:
      - saved_model.pb
      - variables/
   b) Single .h5 file
   c) Checkpoint files

4. Copy the model to: models/pose_model/
""")

print("=" * 70)
print(" Question: What format is your downloaded model?")
print("=" * 70)

print("""
Option A: SavedModel directory (saved_model.pb + variables folder)
Option B: Single .h5 file
Option C: Checkpoint files (.ckpt, .meta, .index, .data)
Option D: Python training scripts (need to train first)
""")

print("=" * 70)
print(" IMPORTANT NOTE:")
print("=" * 70)

print("""
Before you proceed, consider this:

 MediaPipe FaceMesh is ALREADY WORKING in your project!
   - 468 facial landmarks (7x more than CNN model's 68)
   - Faster processing (browser-side)
   - No server load
   - Better accuracy
   - Already integrated and tested

 The CNN model you downloaded:
   - Only 68 landmarks
   - Requires server processing
   - Slower (200-300ms per frame)
   - Needs additional setup
   - May have compatibility issues

RECOMMENDATION: Keep using MediaPipe FaceMesh!
It's superior in every way and already working! 🎉
""")

print("\n" + "=" * 70)
print("What do you want to do?")
print("=" * 70)

print("""
1. Set up the CNN model anyway (I'll help you)
2. Skip it and use MediaPipe (recommended)
3. Show me what files you downloaded
""")

# Check if user has the files
print("\n" + "=" * 70)
print(" Checking for model files in common locations...")
print("=" * 70)

common_locations = [
    "cnn-facial-landmark",
    "cnn_facial_landmark",
    "Downloads/cnn-facial-landmark",
    "../cnn-facial-landmark"
]

for location in common_locations:
    if os.path.exists(location):
        print(f"\n Found: {location}")
        print("   Contents:")
        for item in os.listdir(location)[:10]:
            print(f"   - {item}")
    else:
        print(f" Not found: {location}")

print("\n" + "=" * 70)
print("Next Step:")
print("=" * 70)
print("\nPlease tell me:")
print("1. Where did you save the downloaded files?")
print("2. What format are they in? (.pb, .h5, .ckpt, or Python scripts?)")
print("\nThen I'll help you set it up!")
