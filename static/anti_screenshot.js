/**
 * Anti-Screenshot & Screen Recording Detection System
 * for MyProctor.ai
 * 
 * Features:
 * - Visibility blur on tab switch/window minimize
 * - Canvas watermark with email + timestamp
 * - Keyboard lockdown (PrintScreen, Ctrl+S, etc.)
 * - Fullscreen enforcement with 3-strike rule
 * - Violation logging to backend
 */

class AntiScreenshotProtection {
    constructor(config) {
        this.testId = config.testId;
        this.studentEmail = config.studentEmail;
        this.examContentSelector = config.examContentSelector || '#exam-content';
        this.formSelector = config.formSelector || '#exam-form';
        this.maxFullscreenExits = config.maxFullscreenExits || 3;
        
        // State
        this.fullscreenExitCount = 0;
        this.isFullscreen = false;
        this.canvasWatermark = null;
        this.watermarkInterval = null;
        this.blurOverlay = null;
        
        // Bind methods
        this.handleVisibilityChange = this.handleVisibilityChange.bind(this);
        this.handleKeyDown = this.handleKeyDown.bind(this);
        this.handleContextMenu = this.handleContextMenu.bind(this);
        this.handleFullscreenChange = this.handleFullscreenChange.bind(this);
        
        console.log('[AntiScreenshot] Protection initialized for test:', this.testId);
    }
    
    /**
     * Initialize all protection features
     */
    init() {
        console.log('[AntiScreenshot] Starting protection system...');
        
        // 1. Create blur overlay
        this.createBlurOverlay();
        
        // 2. Create canvas watermark
        this.createCanvasWatermark();
        
        // 3. Setup visibility API listener
        document.addEventListener('visibilitychange', this.handleVisibilityChange);
        
        // 4. Setup keyboard lockdown
        document.addEventListener('keydown', this.handleKeyDown, true);
        
        // 5. Disable right-click context menu
        document.addEventListener('contextmenu', this.handleContextMenu);
        
        // 6. Disable text selection on exam content
        this.disableTextSelection();
        
        console.log('[AntiScreenshot] All protection features activated');
    }
    
    /**
     * Create blur overlay for tab switch protection
     */
    createBlurOverlay() {
        this.blurOverlay = document.createElement('div');
        this.blurOverlay.id = 'exam-blur-overlay';
        this.blurOverlay.style.cssText = `
            display: none;
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.85);
            z-index: 10000;
            justify-content: center;
            align-items: center;
            flex-direction: column;
        `;
        
        this.blurOverlay.innerHTML = `
            <div style="text-align: center; color: white;">
                <div style="font-size: 80px; margin-bottom: 20px;">⚠️</div>
                <h1 style="font-size: 36px; margin-bottom: 15px; font-weight: bold;">Return to Exam Window</h1>
                <p style="font-size: 18px; opacity: 0.9;">Your exam content is hidden for security.</p>
                <p style="font-size: 16px; opacity: 0.7; margin-top: 10px;">Please return to continue your exam.</p>
            </div>
        `;
        
        document.body.appendChild(this.blurOverlay);
        console.log('[AntiScreenshot] Blur overlay created');
    }
    
    /**
     * Handle visibility change (tab switch, Alt+Tab, minimize)
     */
    handleVisibilityChange() {
        if (document.hidden) {
            console.log('[AntiScreenshot] Page hidden - applying blur');
            
            // Blur exam content
            const examContent = document.querySelector(this.examContentSelector);
            if (examContent) {
                examContent.style.filter = 'blur(12px)';
                examContent.style.pointerEvents = 'none';
            }
            
            // Show blur overlay
            this.blurOverlay.style.display = 'flex';
            
            // Log violation
            this.logViolation('tab_switch', 'User switched away from exam window');
        } else {
            console.log('[AntiScreenshot] Page visible - removing blur');
            
            // Unblur exam content
            const examContent = document.querySelector(this.examContentSelector);
            if (examContent) {
                examContent.style.filter = 'none';
                examContent.style.pointerEvents = 'auto';
            }
            
            // Hide blur overlay
            this.blurOverlay.style.display = 'none';
            
            // Log return
            this.logViolation('tab_return', 'User returned to exam window');
        }
    }
    
    /**
     * Create canvas watermark with email and timestamp
     */
    createCanvasWatermark() {
        this.canvasWatermark = document.createElement('canvas');
        this.canvasWatermark.id = 'exam-watermark-canvas';
        this.canvasWatermark.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            pointer-events: none;
            z-index: 9999;
            opacity: 0.07;
        `;
        
        document.body.appendChild(this.canvasWatermark);
        
        // Initial render
        this.renderWatermark();
        
        // Refresh every 30 seconds
        this.watermarkInterval = setInterval(() => {
            this.renderWatermark();
        }, 30000);
        
        console.log('[AntiScreenshot] Canvas watermark created');
    }
    
    /**
     * Render watermark tiles
     */
    renderWatermark() {
        const canvas = this.canvasWatermark;
        const ctx = canvas.getContext('2d');
        
        // Set canvas size
        canvas.width = window.innerWidth;
        canvas.height = window.innerHeight;
        
        // Clear canvas
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        
        // Watermark text
        const timestamp = new Date().toLocaleString();
        const text = `${this.studentEmail} | ${timestamp}`;
        
        // Text configuration
        ctx.fillStyle = '#000000';
        ctx.font = '16px Arial';
        ctx.textBaseline = 'middle';
        
        // Tile the watermark diagonally
        const textWidth = ctx.measureText(text).width;
        const spacingX = textWidth + 100;
        const spacingY = 80;
        
        ctx.save();
        ctx.rotate(-Math.PI / 6); // 30 degree angle
        
        for (let y = -canvas.height; y < canvas.height * 2; y += spacingY) {
            for (let x = -canvas.width; x < canvas.width * 2; x += spacingX) {
                ctx.fillText(text, x, y);
            }
        }
        
        ctx.restore();
    }
    
    /**
     * Handle keyboard events - block prohibited keys
     */
    handleKeyDown(e) {
        const key = e.key;
        const ctrlKey = e.ctrlKey || e.metaKey;
        const shiftKey = e.shiftKey;
        
        let blocked = false;
        let violationType = '';
        let violationDetail = '';
        
        // PrintScreen
        if (key === 'PrintScreen') {
            blocked = true;
            violationType = 'printscreen_blocked';
            violationDetail = 'PrintScreen key blocked';
            
            // Clear clipboard
            navigator.clipboard.writeText('').catch(() => {});
        }
        
        // Ctrl+S (Save)
        if (ctrlKey && key === 's') {
            blocked = true;
            violationType = 'save_blocked';
            violationDetail = 'Ctrl+S save blocked';
        }
        
        // Ctrl+P (Print)
        if (ctrlKey && key === 'p') {
            blocked = true;
            violationType = 'print_blocked';
            violationDetail = 'Ctrl+P print blocked';
        }
        
        // Ctrl+U (View Source)
        if (ctrlKey && key === 'u') {
            blocked = true;
            violationType = 'viewsource_blocked';
            violationDetail = 'Ctrl+U view source blocked';
        }
        
        // Ctrl+Shift+I (DevTools)
        if (ctrlKey && shiftKey && key === 'I') {
            blocked = true;
            violationType = 'devtools_blocked';
            violationDetail = 'Ctrl+Shift+I developer tools blocked';
        }
        
        // Ctrl+Shift+J (Console)
        if (ctrlKey && shiftKey && key === 'J') {
            blocked = true;
            violationType = 'console_blocked';
            violationDetail = 'Ctrl+Shift+J console blocked';
        }
        
        // F12 (DevTools)
        if (key === 'F12') {
            blocked = true;
            violationType = 'devtools_blocked';
            violationDetail = 'F12 developer tools blocked';
        }
        
        if (blocked) {
            e.preventDefault();
            e.stopPropagation();
            console.log(`[AntiScreenshot] Blocked: ${violationType}`);
            this.logViolation(violationType, violationDetail);
            return false;
        }
    }
    
    /**
     * Handle right-click context menu
     */
    handleContextMenu(e) {
        e.preventDefault();
        console.log('[AntiScreenshot] Right-click blocked');
        this.logViolation('rightclick_blocked', 'Right-click context menu disabled');
        return false;
    }
    
    /**
     * Disable text selection on exam content
     */
    disableTextSelection() {
        const examContent = document.querySelector(this.examContentSelector);
        if (examContent) {
            examContent.style.userSelect = 'none';
            examContent.style.webkitUserSelect = 'none';
            examContent.style.mozUserSelect = 'none';
            examContent.style.msUserSelect = 'none';
            console.log('[AntiScreenshot] Text selection disabled');
        }
    }
    
    /**
     * Enter fullscreen mode
     */
    async enterFullscreen() {
        try {
            const elem = document.documentElement;
            
            if (elem.requestFullscreen) {
                await elem.requestFullscreen();
            } else if (elem.webkitRequestFullscreen) {
                await elem.webkitRequestFullscreen();
            } else if (elem.msRequestFullscreen) {
                await elem.msRequestFullscreen();
            }
            
            this.isFullscreen = true;
            console.log('[AntiScreenshot] Fullscreen mode activated');
        } catch (err) {
            console.error('[AntiScreenshot] Fullscreen request failed:', err);
        }
    }
    
    /**
     * Handle fullscreen change events
     */
    handleFullscreenChange() {
        const isCurrentlyFullscreen = !!(
            document.fullscreenElement ||
            document.webkitFullscreenElement ||
            document.msFullscreenElement
        );
        
        if (this.isFullscreen && !isCurrentlyFullscreen) {
            // User exited fullscreen
            this.fullscreenExitCount++;
            console.log(`[AntiScreenshot] Fullscreen exit #${this.fullscreenExitCount}`);
            
            this.logViolation(
                'fullscreen_exit',
                `User exited fullscreen mode (${this.fullscreenExitCount}/${this.maxFullscreenExits})`
            );
            
            if (this.fullscreenExitCount >= this.maxFullscreenExits) {
                // Auto-submit exam
                this.autoSubmitExam();
            } else {
                // Show warning
                this.showFullscreenWarning();
                
                // Attempt to re-enter fullscreen
                setTimeout(() => {
                    this.enterFullscreen();
                }, 1000);
            }
        } else {
            this.isFullscreen = isCurrentlyFullscreen;
        }
    }
    
    /**
     * Show fullscreen exit warning
     */
    showFullscreenWarning() {
        const warning = document.createElement('div');
        warning.id = 'fullscreen-warning';
        warning.style.cssText = `
            position: fixed;
            top: 20px;
            left: 50%;
            transform: translateX(-50%);
            background: #ff4444;
            color: white;
            padding: 15px 30px;
            border-radius: 8px;
            font-size: 18px;
            font-weight: bold;
            z-index: 10001;
            box-shadow: 0 4px 12px rgba(0,0,0,0.3);
            animation: slideDown 0.3s ease-out;
        `;
        
        warning.textContent = `⚠️ Warning ${this.fullscreenExitCount}/${this.maxFullscreenExits}: Do not exit fullscreen!`;
        
        document.body.appendChild(warning);
        
        // Remove after 5 seconds
        setTimeout(() => {
            if (warning.parentNode) {
                warning.parentNode.removeChild(warning);
            }
        }, 5000);
    }
    
    /**
     * Auto-submit exam after max fullscreen exits
     */
    autoSubmitExam() {
        console.log('[AntiScreenshot] Auto-submitting exam - max fullscreen exits reached');
        
        const examForm = document.querySelector(this.formSelector);
        if (examForm) {
            // Show alert
            alert('⚠️ Exam auto-submitted: You exited fullscreen mode too many times.');
            
            // Submit form
            examForm.submit();
        } else {
            console.error('[AntiScreenshot] Exam form not found!');
        }
    }
    
    /**
     * Log violation to backend
     */
    async logViolation(violationType, detail) {
        try {
            const response = await fetch('/api/log_violation', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    testid: this.testId,
                    violation_type: violationType,
                    detail: detail
                })
            });
            
            const data = await response.json();
            console.log(`[AntiScreenshot] Violation logged: ${violationType}`, data);
            
            return data;
        } catch (error) {
            console.error('[AntiScreenshot] Failed to log violation:', error);
        }
    }
    
    /**
     * Cleanup resources
     */
    destroy() {
        document.removeEventListener('visibilitychange', this.handleVisibilityChange);
        document.removeEventListener('keydown', this.handleKeyDown, true);
        document.removeEventListener('contextmenu', this.handleContextMenu);
        
        if (this.watermarkInterval) {
            clearInterval(this.watermarkInterval);
        }
        
        if (this.canvasWatermark && this.canvasWatermark.parentNode) {
            this.canvasWatermark.parentNode.removeChild(this.canvasWatermark);
        }
        
        if (this.blurOverlay && this.blurOverlay.parentNode) {
            this.blurOverlay.parentNode.removeChild(this.blurOverlay);
        }
        
        console.log('[AntiScreenshot] Protection system destroyed');
    }
}

// Add CSS animation for warning
const style = document.createElement('style');
style.textContent = `
    @keyframes slideDown {
        from {
            top: -50px;
            opacity: 0;
        }
        to {
            top: 20px;
            opacity: 1;
        }
    }
`;
document.head.appendChild(style);

// Export for use in exam pages
window.AntiScreenshotProtection = AntiScreenshotProtection;
