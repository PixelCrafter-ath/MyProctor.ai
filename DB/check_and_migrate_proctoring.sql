-- Quick Database Check and Migration Script
-- Run this in MySQL to verify and update proctoring_log table

USE quizapp;

-- Check current table structure
SELECT 'Current proctoring_log structure:' AS info;
DESCRIBE proctoring_log;

-- Check if columns already exist
SELECT 
    COLUMN_NAME,
    DATA_TYPE,
    COLUMN_DEFAULT
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_SCHEMA = 'quizapp' 
  AND TABLE_NAME = 'proctoring_log'
  AND COLUMN_NAME IN ('face_count', 'gaze_direction', 'head_pose');

-- Add columns if they don't exist (safe to run multiple times)
-- Check and add face_count
SET @dbname = 'quizapp';
SET @tablename = 'proctoring_log';
SET @columnname = 'face_count';

SET @checkcolumn = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = @dbname 
    AND TABLE_NAME = @tablename 
    AND COLUMN_NAME = @columnname
);

SET @sql = IF(@checkcolumn = 0,
    CONCAT('ALTER TABLE `', @tablename, '` ADD COLUMN `', @columnname, '` INT DEFAULT 1 AFTER `person_status`'),
    'SELECT "Column face_count already exists" AS message'
);

PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- Check and add gaze_direction
SET @columnname = 'gaze_direction';

SET @checkcolumn = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = @dbname 
    AND TABLE_NAME = @tablename 
    AND COLUMN_NAME = @columnname
);

SET @sql = IF(@checkcolumn = 0,
    CONCAT('ALTER TABLE `', @tablename, '` ADD COLUMN `', @columnname, '` VARCHAR(20) DEFAULT ''forward'' AFTER `face_count`'),
    'SELECT "Column gaze_direction already exists" AS message'
);

PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- Check and add head_pose
SET @columnname = 'head_pose';

SET @checkcolumn = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_SCHEMA = @dbname 
    AND TABLE_NAME = @tablename 
    AND COLUMN_NAME = @columnname
);

SET @sql = IF(@checkcolumn = 0,
    CONCAT('ALTER TABLE `', @tablename, '` ADD COLUMN `', @columnname, '` VARCHAR(20) DEFAULT ''straight'' AFTER `gaze_direction`'),
    'SELECT "Column head_pose already exists" AS message'
);

PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- Add indexes (safe to run multiple times with IF NOT EXISTS check)
SET @indexname = 'idx_face_count';

SET @checkindex = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.STATISTICS 
    WHERE TABLE_SCHEMA = @dbname 
    AND TABLE_NAME = @tablename 
    AND INDEX_NAME = @indexname
);

SET @sql = IF(@checkindex = 0,
    CONCAT('ALTER TABLE `', @tablename, '` ADD INDEX `', @indexname, '` (`face_count`)'),
    'SELECT "Index idx_face_count already exists" AS message'
);

PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- Check and add idx_gaze_direction
SET @indexname = 'idx_gaze_direction';

SET @checkindex = (
    SELECT COUNT(*) 
    FROM INFORMATION_SCHEMA.STATISTICS 
    WHERE TABLE_SCHEMA = @dbname 
    AND TABLE_NAME = @tablename 
    AND INDEX_NAME = @indexname
);

SET @sql = IF(@checkindex = 0,
    CONCAT('ALTER TABLE `', @tablename, '` ADD INDEX `', @indexname, '` (`gaze_direction`)'),
    'SELECT "Index idx_gaze_direction already exists" AS message'
);

PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- Final verification
SELECT '\nUpdated proctoring_log structure:' AS info;
DESCRIBE proctoring_log;

SELECT '\nMigration completed successfully!' AS status;
