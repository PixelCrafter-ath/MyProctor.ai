-- Add violation tracking columns to proctoring_log table
-- This supports the Anti-Screenshot & Screen Recording Detection system

ALTER TABLE proctoring_log 
ADD COLUMN IF NOT EXISTS violation_type VARCHAR(50) DEFAULT NULL AFTER head_pose,
ADD COLUMN IF NOT EXISTS violation_detail VARCHAR(200) DEFAULT NULL AFTER violation_type;

-- Add index for faster violation queries
CREATE INDEX IF NOT EXISTS idx_violation_type ON proctoring_log(violation_type);
CREATE INDEX IF NOT EXISTS idx_violation_email ON proctoring_log(email, violation_type);

-- Verify the changes
DESCRIBE proctoring_log;
