<div align="center">

# MyProctor.ai

### AI-Based Smart Online Examination & Proctoring System

An AI-powered examination platform integrating computer vision,
identity verification, intelligent monitoring and examination management.

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![AI](https://img.shields.io/badge/Artificial_Intelligence-8A2BE2?style=for-the-badge)
![YOLO](https://img.shields.io/badge/YOLOv3-00FFFF?style=for-the-badge&logoColor=black)
![Security](https://img.shields.io/badge/Security-Enhanced-success?style=for-the-badge)

**Project Completion & Security Enhancements by**
### [Atharva Kiran Randive](https://github.com/PixelCrafter-ath)

[GitHub Repository](https://github.com/PixelCrafter-ath/MyProctor.ai) •
[Report Issue](https://github.com/PixelCrafter-ath/MyProctor.ai/issues)

</div>

---

## 📖 About the Project

MyProctor.ai is an AI-powered online examination and remote
proctoring platform designed to improve academic integrity,
automate examination management and identify potentially
suspicious activities during online assessments.

The platform integrates facial recognition, object detection,
gaze estimation, audio monitoring and browser activity tracking
to support examination supervision.

It provides dedicated interfaces for professors and students,
covering the complete examination lifecycle from question
generation to result publication.

---

## 🚀 My Contributions

This project builds upon an existing incomplete implementation
originally developed by narender-rk10.

I continued its development, completed unfinished functionality
and introduced additional security features to strengthen
examination integrity.

### Development Contributions

- Completed previously unfinished project functionality.
- Extended the existing examination platform.
- Introduced additional security mechanisms.
- Continued development of the original implementation.

**Developer:** Atharva Kiran Randive  
**GitHub:** [@PixelCrafter-ath](https://github.com/PixelCrafter-ath)

---

## ✨ Key Features

### 🔐 Authentication & Security

- User registration and authentication
- Facial identity verification
- Single active login session per user
- Password recovery and management
- Identity verification during examinations
- Browser activity monitoring
- Clipboard restrictions

### 🤖 AI-Powered Proctoring

| Feature | Description |
|---------|-------------|
| Face Recognition | Verifies candidate identity |
| Mobile Detection | Identifies mobile phones using object detection |
| Multiple Person Detection | Detects additional individuals |
| Gaze Estimation | Estimates eye movement and viewing direction |
| Audio Monitoring | Records audio frequency readings |
| Tab Switching Detection | Logs browser tab changes |
| Image Logging | Captures periodic webcam snapshots |
| Live Monitoring | Enables remote examination supervision |
| VM Detection | Desktop application support |
| Screen Sharing Detection | Desktop application support |

Proctoring flags are intended for human review and do not
independently establish examination misconduct.

---

## 👨‍🏫 Professor Dashboard

- AI-based question and answer generation
- Objective and subjective question generation
- Examination creation and management
- Question bank management
- Examination history
- Live student monitoring
- Student activity and proctoring logs
- Manual evaluation and marks allocation
- Result generation and publication
- Exam wallet management
- Issue reporting

---

## 👨‍🎓 Student Dashboard

- Secure examination access
- Identity verification
- Online examination participation
- Question navigation and bookmarking
- Examination history
- Result viewing
- Problem reporting

---

## 📝 Examination Management

### Supported Examination Types

| Examination Type | Functionality |
|------------------|---------------|
| Objective | Multiple-choice questions |
| Subjective | Descriptive answer submission |
| Practical | Programming and coding assessments |

### Examination Features

- Persistent examination timer
- Negative marking support
- Randomized question ordering
- Integrated mathematical calculator
- Support for 20 compilers and interpreters
- Question bookmarking
- Interactive question navigation
- Previous and next question controls
- Submission confirmation
- Answer statistics before submission
- Question modification restrictions during and after exams

---

## 🛡️ Security & Monitoring

The platform combines multiple layers of examination
monitoring and identity verification.

- Facial authentication
- Concurrent login restrictions
- Continuous examination supervision
- Browser event logging
- Unauthorized device detection
- Multiple-person detection
- Periodic image capture
- Audio activity monitoring
- Copy, cut and paste restrictions
- Desktop-specific environment monitoring

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    A[User] --> B[Authentication]
    B --> C[Face Verification]
    C --> D{User Role}

    D --> E[Professor Dashboard]
    D --> F[Student Dashboard]

    E --> G[Exam Management]
    E --> H[Live Monitoring]
    E --> I[Result Management]

    F --> J[Examination Interface]
    J --> K[AI Proctoring Engine]

    K --> L[Face Recognition]
    K --> M[YOLOv3 Object Detection]
    K --> N[Gaze Estimation]
    K --> O[Audio Monitoring]
    K --> P[Browser Event Tracking]

    L --> Q[Proctoring Logs]
    M --> Q
    N --> Q
    O --> Q
    P --> Q

    Q --> H
    J --> R[Exam Submission]
    R --> I
