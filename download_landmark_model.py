import os
import requests
import bz2
import sys

def main():
    print("=== Face Landmark Model Setup ===")
    
    # Target directory
    model_dir = "models"
    if not os.path.exists(model_dir):
        os.makedirs(model_dir)
        print(f"Created directory: {model_dir}")
    
    # Model URL (Dlib 68-point landmarks)
    # This is a public URL for the pre-trained model
    url = "https://github.com/davisking/dlib-models/raw/master/shape_predictor_68_face_landmarks.dat.bz2"
    target_path = os.path.join(model_dir, "shape_predictor_68_face_landmarks.dat.bz2")
    final_path = os.path.join(model_dir, "shape_predictor_68_face_landmarks.dat")
    
    if os.path.exists(final_path):
        print("Face landmark model already exists. Skipping download.")
        return
    
    print("Downloading Face Landmark Model (approx. 64MB)...")
    try:
        response = requests.get(url, stream=True)
        response.raise_for_status()
        
        with open(target_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
                
        print("Download complete. Extracting...")
        
        with bz2.BZ2File(target_path) as fr, open(final_path, 'wb') as fw:
            fw.write(fr.read())
            
        print("Extraction complete. Cleaning up...")
        os.remove(target_path)
        print("Setup successful! Face detection security is now enabled.")
        
    except Exception as e:
        print(f"Error during setup: {str(e)}")
        print("Please download manually from: http://dlib.net/files/shape_predictor_68_face_landmarks.dat.bz2")

if __name__ == "__main__":
    main()
