import subprocess
import time
import socket
import sys
import os

def is_port_open(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('localhost', port)) == 0

def launch():
    print("Starting MyProctor.ai Integrated Environment...")

    # 1. Start Flask Backend
    print("Launching Flask Backend...")
    flask_proc = subprocess.Popen([sys.executable, "app.py"], 
                                  stdout=subprocess.PIPE, 
                                  stderr=subprocess.STDOUT,
                                  text=True)

    # 2. Wait for Backend to be ready
    print("Waiting for backend to initialize on port 5000...")
    attempts = 0
    while not is_port_open(5000) and attempts < 30:
        time.sleep(1)
        attempts += 1
    
    if not is_port_open(5000):
        print("Error: Flask failed to start in time.")
        flask_proc.terminate()
        return

    print("Backend is LIVE.")

    # 3. Start Electron Secure Browser
    print("Launching Secure Anti-Cheat Browser...")
    try:
        # Move to electron directory and run npm start
        os.chdir("electron_app")
        npm_cmd = "npm.cmd" if os.name == 'nt' else "npm"
        subprocess.run([npm_cmd, "start"], check=True)
    except Exception as e:
        print(f"Error launching Electron: {e}")
    finally:
        print("Shutting down backend...")
        flask_proc.terminate()

if __name__ == "__main__":
    launch()
