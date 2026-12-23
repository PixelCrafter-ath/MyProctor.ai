@echo off
echo =========================================
echo Installing dlib for Windows
echo =========================================
echo.

echo Step 1: Installing CMake (required for dlib)...
pip install cmake

echo.
echo Step 2: Installing dlib...
echo NOTE: This may take a few minutes to compile...
pip install dlib

echo.
echo =========================================
echo Installation Complete!
echo =========================================
echo.
echo If you encountered errors, you may need to:
echo 1. Install Visual Studio C++ Build Tools
echo 2. Or use: pip install dlib==19.24.0 --only-binary=all
echo.
pause
