-- AI Trust Score System Schema
-- Run this in your MySQL database

CREATE TABLE IF NOT EXISTS trust_scores (
    id INT AUTO_INCREMENT PRIMARY KEY,
    test_id VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL,
    integrity_score INT DEFAULT 100,
    risk_level ENUM('Low', 'Medium', 'High') DEFAULT 'Low',
    tab_switches INT DEFAULT 0,
    noise_violations INT DEFAULT 0,
    phone_detections INT DEFAULT 0,
    multiple_faces INT DEFAULT 0,
    looking_away INT DEFAULT 0,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY (test_id, email)
);

-- Ensure proctoring_log has timestamps if missing
-- ALTER TABLE proctoring_log ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP;
