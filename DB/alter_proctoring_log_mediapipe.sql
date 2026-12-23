-- ALTER TABLE script to add MediaPipe FaceMesh proctoring columns
-- Run this SQL to update the proctoring_log table schema

-- Add face_count column
ALTER TABLE `proctoring_log` 
ADD COLUMN `face_count` INT DEFAULT 1 AFTER `person_status`;

-- Add gaze_direction column
ALTER TABLE `proctoring_log` 
ADD COLUMN `gaze_direction` VARCHAR(20) DEFAULT 'forward' AFTER `face_count`;

-- Add head_pose column
ALTER TABLE `proctoring_log` 
ADD COLUMN `head_pose` VARCHAR(20) DEFAULT 'straight' AFTER `gaze_direction`;

-- Optional: Add index for faster queries on face detection violations
ALTER TABLE `proctoring_log` 
ADD INDEX `idx_face_count` (`face_count`),
ADD INDEX `idx_gaze_direction` (`gaze_direction`);

-- Verify the changes
DESCRIBE proctoring_log;
