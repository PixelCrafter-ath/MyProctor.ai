// Security Hardening for MyProctor.ai Exam Interface

(function() {
    // 1. Prevent DevTools & Keyboard Shortcuts
    document.addEventListener('contextmenu', event => event.preventDefault());
    
    document.addEventListener('keydown', function(e) {
        // Prevent F12, Ctrl+Shift+I, Ctrl+Shift+J, Ctrl+U, Ctrl+C, Ctrl+V, etc.
        if (e.keyCode === 123 || 
            (e.ctrlKey && e.shiftKey && (e.keyCode === 73 || e.keyCode === 74 || e.keyCode === 67)) ||
            (e.ctrlKey && (e.keyCode === 85 || e.keyCode === 67 || e.keyCode === 86 || e.keyCode === 80))) {
            e.preventDefault();
            logSecurityEvent('KEYBOARD_SHORTCUT_PREVENTED', e.keyCode);
            return false;
        }
    });

    // 2. Tab Visibility & Focus Monitoring
    document.addEventListener('visibilitychange', function() {
        if (document.visibilityState === 'hidden') {
            logSecurityEvent('TAB_SWITCH_OR_MINIMIZE');
            // Inform user via alert or modal when they return
            sessionStorage.setItem('tab_switched', 'true');
        }
    });

    window.addEventListener('blur', function() {
        logSecurityEvent('WINDOW_BLUR');
    });

    // 3. Fullscreen Monitoring
    document.addEventListener('fullscreenchange', function() {
        if (!document.fullscreenElement) {
            logSecurityEvent('FULLSCREEN_EXIT');
            forceFullscreen();
        }
    });

    // 4. Clipboard Manipulation Prevention
    document.addEventListener('copy', (e) => { e.preventDefault(); logSecurityEvent('COPY_ATTEMPT'); });
    document.addEventListener('cut', (e) => { e.preventDefault(); logSecurityEvent('CUT_ATTEMPT'); });
    document.addEventListener('paste', (e) => { e.preventDefault(); logSecurityEvent('PASTE_ATTEMPT'); });

    // 5. Secure Event Logger to Backend
    function logSecurityEvent(eventType, metadata = null) {
        console.warn(`Security Event: ${eventType}`);
        
        fetch('/api/proctor/log_event', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                // Add CSRF token if applicable
            },
            body: JSON.stringify({
                event_type: eventType,
                metadata: metadata,
                timestamp: Date.now()
            })
        }).catch(err => console.error("Failed to log security event", err));
    }

    // Utility: Force Fullscreen
    function forceFullscreen() {
        const elem = document.documentElement;
        if (elem.requestFullscreen) {
            elem.requestFullscreen().catch(err => {
                console.warn("Fullscreen request denied by browser.");
            });
        }
    }
    
    // Ensure critical scripts run
    console.log("Exam Security Hardening Initialized.");
})();
