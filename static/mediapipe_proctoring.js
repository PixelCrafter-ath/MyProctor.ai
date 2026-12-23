/**
 * MediaPipe FaceMesh Proctoring Module
 * Provides head pose estimation, multi-face detection, and gaze direction tracking
 */

class MediaPipeProctoring {
    constructor() {
        this.faceMesh = null;
        this.camera = null;
        this.videoElement = null;
        this.canvasElement = null;
        this.canvasCtx = null;
        this.isInitialized = false;
        
        // Tracking state
        this.consecutiveOffGaze = 0;
        this.lastGazeDirection = 'forward';
        this.warningThreshold = 3; // frames
        
        // Callbacks
        this.onDetectionResult = null;
        
        console.log('[MediaPipeProctoring] Module loaded');
    }

    /**
     * Initialize MediaPipe FaceMesh
     */
    async initialize() {
        if (this.isInitialized) {
            console.log('[MediaPipeProctoring] Already initialized');
            return true;
        }

        try {
            console.log('[MediaPipeProctoring] Loading MediaPipe FaceMesh...');
            
            // Create hidden video element for processing
            this.videoElement = document.createElement('video');
            this.videoElement.style.display = 'none';
            document.body.appendChild(this.videoElement);

            // Create canvas for processing
            this.canvasElement = document.createElement('canvas');
            this.canvasElement.style.display = 'none';
            document.body.appendChild(this.canvasElement);
            this.canvasCtx = this.canvasElement.getContext('2d');

            // Initialize FaceMesh
            this.faceMesh = new FaceMesh({
                locateFile: (file) => {
                    return `https://cdn.jsdelivr.net/npm/@mediapipe/face_mesh/${file}`;
                }
            });

            this.faceMesh.setOptions({
                maxNumFaces: 3,
                refineLandmarks: true,
                minDetectionConfidence: 0.5,
                minTrackingConfidence: 0.5
            });

            this.faceMesh.onResults(this.onResults.bind(this));

            this.isInitialized = true;
            console.log('[MediaPipeProctoring] FaceMesh initialized successfully');
            return true;

        } catch (error) {
            console.error('[MediaPipeProctoring] Initialization error:', error);
            return false;
        }
    }

    /**
     * Process a frame from the main camera stream
     * @param {HTMLVideoElement} mainStream - The main camera video element
     */
    async processFrame(mainStream) {
        if (!this.isInitialized) {
            console.warn('[MediaPipeProctoring] Not initialized');
            return null;
        }

        try {
            // Copy frame from main stream to processing video
            if (mainStream.readyState >= 2) {
                this.videoElement.width = mainStream.videoWidth;
                this.videoElement.height = mainStream.videoHeight;
                this.canvasElement.width = mainStream.videoWidth;
                this.canvasElement.height = mainStream.videoHeight;
                
                this.canvasCtx.drawImage(mainStream, 0, 0);
                
                // Send to FaceMesh for processing
                await this.faceMesh.send({ image: this.canvasElement });
            }
        } catch (error) {
            console.error('[MediaPipeProctoring] Error processing frame:', error);
            return null;
        }
    }

    /**
     * Handle FaceMesh results
     */
    onResults(results) {
        const faceCount = results.multiFaceLandmarks ? results.multiFaceLandmarks.length : 0;
        
        let gazeDirection = 'forward';
        let headPose = 'straight';

        if (faceCount > 0 && faceCount <= 3) {
            // Analyze the first face (primary user)
            const landmarks = results.multiFaceLandmarks[0];
            gazeDirection = this.calculateGazeDirection(landmarks);
            headPose = this.calculateHeadPose(landmarks);
        }

        // Update consecutive off-gaze counter
        if (gazeDirection !== 'forward') {
            this.consecutiveOffGaze++;
        } else {
            this.consecutiveOffGaze = 0;
        }

        this.lastGazeDirection = gazeDirection;

        const result = {
            face_count: faceCount,
            gaze_direction: gazeDirection,
            head_pose: headPose,
            consecutive_off_gaze: this.consecutiveOffGaze,
            show_warning: this.consecutiveOffGaze >= this.warningThreshold
        };

        // Call callback if set
        if (this.onDetectionResult) {
            this.onDetectionResult(result);
        }

        return result;
    }

    /**
     * Calculate gaze direction from landmarks
     * Uses nose tip relative to eye landmarks
     */
    calculateGazeDirection(landmarks) {
        // Key landmarks
        const noseTip = landmarks[1];           // Nose tip
        const leftEyeInner = landmarks[133];    // Left eye inner corner
        const leftEyeOuter = landmarks[33];     // Left eye outer corner
        const rightEyeInner = landmarks[362];   // Right eye inner corner
        const rightEyeOuter = landmarks[263];   // Right eye outer corner
        const topLip = landmarks[13];           // Top of head reference
        const chin = landmarks[152];            // Chin

        // Calculate face center (midpoint between eyes)
        const faceCenterX = (leftEyeInner.x + rightEyeInner.x) / 2;
        const faceCenterY = (leftEyeInner.y + rightEyeInner.y) / 2;

        // Nose offset from center
        const noseOffsetX = noseTip.x - faceCenterX;
        const noseOffsetY = noseTip.y - faceCenterY;

        // Eye width for normalization
        const eyeWidth = Math.abs(leftEyeOuter.x - rightEyeOuter.x);
        const faceHeight = Math.abs(topLip.y - chin.y);

        // Thresholds (normalized)
        const horizontalThreshold = eyeWidth * 0.15;
        const verticalThreshold = faceHeight * 0.1;

        // Determine horizontal gaze
        if (noseOffsetX < -horizontalThreshold) {
            return 'left';
        } else if (noseOffsetX > horizontalThreshold) {
            return 'right';
        }

        // Determine vertical gaze
        if (noseOffsetY < -verticalThreshold) {
            return 'up';
        } else if (noseOffsetY > verticalThreshold) {
            return 'down';
        }

        return 'forward';
    }

    /**
     * Calculate head pose from landmarks
     * Based on face orientation and landmark positions
     */
    calculateHeadPose(landmarks) {
        // Use multiple reference points for head pose
        const noseTip = landmarks[1];
        const leftCheek = landmarks[234];
        const rightCheek = landmarks[454];
        const forehead = landmarks[10];
        const chin = landmarks[152];
        const leftEar = landmarks[234];
        const rightEar = landmarks[454];

        // Calculate face width and height
        const faceWidth = Math.abs(leftCheek.x - rightCheek.x);
        const faceHeight = Math.abs(forehead.y - chin.y);

        // Nose position relative to face
        const noseXPos = (noseTip.x - leftCheek.x) / faceWidth;
        const noseYPos = (noseTip.y - forehead.y) / faceHeight;

        // Head pose thresholds
        const leftThreshold = 0.42;
        const rightThreshold = 0.58;
        const downThreshold = 0.55;

        if (noseXPos < leftThreshold) {
            return 'left';
        } else if (noseXPos > rightThreshold) {
            return 'right';
        } else if (noseYPos > downThreshold) {
            return 'down';
        }

        return 'straight';
    }

    /**
     * Set callback for detection results
     */
    setCallback(callback) {
        this.onDetectionResult = callback;
    }

    /**
     * Cleanup resources
     */
    destroy() {
        if (this.videoElement) {
            document.body.removeChild(this.videoElement);
        }
        if (this.canvasElement) {
            document.body.removeChild(this.canvasElement);
        }
        this.isInitialized = false;
        console.log('[MediaPipeProctoring] Destroyed');
    }
}

// Export for use in app.js
window.MediaPipeProctoring = MediaPipeProctoring;
