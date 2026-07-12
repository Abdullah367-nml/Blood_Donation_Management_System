-- ============================================================
-- Blood Donation Management System
-- Database Schema
-- ============================================================

CREATE DATABASE IF NOT EXISTS blood_donation_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE blood_donation_db;

-- ============================================================
-- TABLE: users (Login / Authentication)
-- ============================================================
CREATE TABLE IF NOT EXISTS users (
    user_id         INT AUTO_INCREMENT PRIMARY KEY,
    username        VARCHAR(50)  NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL,
    full_name       VARCHAR(100) NOT NULL,
    email           VARCHAR(100) NOT NULL UNIQUE,
    role            ENUM('admin', 'staff') NOT NULL DEFAULT 'staff',
    is_active       TINYINT(1)   NOT NULL DEFAULT 1,
    last_login      DATETIME     NULL,
    created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT chk_email CHECK (email LIKE '%@%.%')
);

-- ============================================================
-- TABLE: donors
-- ============================================================
CREATE TABLE IF NOT EXISTS donors (
    donor_id            INT AUTO_INCREMENT PRIMARY KEY,
    donor_code          VARCHAR(20)  NOT NULL UNIQUE,
    full_name           VARCHAR(100) NOT NULL,
    cnic                VARCHAR(15)  NOT NULL UNIQUE,
    age                 INT          NOT NULL,
    gender              ENUM('Male','Female','Other') NOT NULL,
    blood_group         ENUM('A+','A-','B+','B-','AB+','AB-','O+','O-') NOT NULL,
    phone               VARCHAR(15)  NOT NULL,
    email               VARCHAR(100) NULL,
    address             TEXT         NULL,
    last_donation_date  DATE         NULL,
    medical_history     TEXT         NULL,
    is_eligible         TINYINT(1)   NOT NULL DEFAULT 1,
    created_at          DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT chk_age CHECK (age BETWEEN 18 AND 65),
    CONSTRAINT chk_cnic CHECK (LENGTH(cnic) >= 13)
);

-- ============================================================
-- TABLE: blood_inventory
-- ============================================================
CREATE TABLE IF NOT EXISTS blood_inventory (
    inventory_id    INT AUTO_INCREMENT PRIMARY KEY,
    blood_group     ENUM('A+','A-','B+','B-','AB+','AB-','O+','O-') NOT NULL UNIQUE,
    units_available INT          NOT NULL DEFAULT 0,
    last_updated    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    min_threshold   INT          NOT NULL DEFAULT 5,
    CONSTRAINT chk_units CHECK (units_available >= 0)
);

-- ============================================================
-- TABLE: donations
-- ============================================================
CREATE TABLE IF NOT EXISTS donations (
    donation_id     INT AUTO_INCREMENT PRIMARY KEY,
    donor_id        INT          NOT NULL,
    donation_date   DATE         NOT NULL,
    units_donated   INT          NOT NULL DEFAULT 1,
    blood_group     ENUM('A+','A-','B+','B-','AB+','AB-','O+','O-') NOT NULL,
    expiry_date     DATE         NOT NULL,
    status          ENUM('available','used','expired') NOT NULL DEFAULT 'available',
    recorded_by     INT          NULL,
    notes           TEXT         NULL,
    created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (donor_id)    REFERENCES donors(donor_id)  ON DELETE RESTRICT,
    FOREIGN KEY (recorded_by) REFERENCES users(user_id)    ON DELETE SET NULL,
    CONSTRAINT chk_expiry CHECK (expiry_date > donation_date)
);

-- ============================================================
-- TABLE: hospitals
-- ============================================================
CREATE TABLE IF NOT EXISTS hospitals (
    hospital_id     INT AUTO_INCREMENT PRIMARY KEY,
    hospital_code   VARCHAR(20)  NOT NULL UNIQUE,
    hospital_name   VARCHAR(150) NOT NULL,
    contact_person  VARCHAR(100) NULL,
    phone           VARCHAR(15)  NOT NULL,
    email           VARCHAR(100) NULL,
    address         TEXT         NOT NULL,
    city            VARCHAR(50)  NOT NULL,
    is_active       TINYINT(1)   NOT NULL DEFAULT 1,
    created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- TABLE: blood_requests
-- ============================================================
CREATE TABLE IF NOT EXISTS blood_requests (
    request_id      INT AUTO_INCREMENT PRIMARY KEY,
    request_code    VARCHAR(20)  NOT NULL UNIQUE,
    hospital_id     INT          NOT NULL,
    blood_group     ENUM('A+','A-','B+','B-','AB+','AB-','O+','O-') NOT NULL,
    units_required  INT          NOT NULL,
    priority        ENUM('normal','urgent','emergency') NOT NULL DEFAULT 'normal',
    status          ENUM('pending','approved','rejected','fulfilled') NOT NULL DEFAULT 'pending',
    requested_by    VARCHAR(100) NOT NULL,
    approved_by     INT          NULL,
    request_date    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    required_date   DATE         NOT NULL,
    notes           TEXT         NULL,
    FOREIGN KEY (hospital_id) REFERENCES hospitals(hospital_id) ON DELETE RESTRICT,
    FOREIGN KEY (approved_by) REFERENCES users(user_id) ON DELETE SET NULL
);

-- ============================================================
-- TABLE: appointments
-- ============================================================
CREATE TABLE IF NOT EXISTS appointments (
    appointment_id  INT AUTO_INCREMENT PRIMARY KEY,
    donor_id        INT          NOT NULL,
    scheduled_date  DATE         NOT NULL,
    scheduled_time  TIME         NOT NULL,
    status          ENUM('scheduled','completed','cancelled','no_show') NOT NULL DEFAULT 'scheduled',
    notes           TEXT         NULL,
    created_by      INT          NULL,
    created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (donor_id)   REFERENCES donors(donor_id) ON DELETE CASCADE,
    FOREIGN KEY (created_by) REFERENCES users(user_id)   ON DELETE SET NULL
);

-- ============================================================
-- TABLE: notifications
-- ============================================================
CREATE TABLE IF NOT EXISTS notifications (
    notification_id INT AUTO_INCREMENT PRIMARY KEY,
    title           VARCHAR(150) NOT NULL,
    message         TEXT         NOT NULL,
    type            ENUM('info','warning','danger','success') NOT NULL DEFAULT 'info',
    is_read         TINYINT(1)   NOT NULL DEFAULT 0,
    user_id         INT          NULL,
    created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- ============================================================
-- TABLE: activity_logs
-- ============================================================
CREATE TABLE IF NOT EXISTS activity_logs (
    log_id          INT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT          NULL,
    action          VARCHAR(100) NOT NULL,
    module          VARCHAR(50)  NOT NULL,
    description     TEXT         NULL,
    ip_address      VARCHAR(45)  NULL,
    created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE SET NULL
);

-- ============================================================
-- TRIGGER: Update inventory after donation insert
-- ============================================================
DELIMITER $$
CREATE TRIGGER IF NOT EXISTS trg_after_donation_insert
AFTER INSERT ON donations
FOR EACH ROW
BEGIN
    INSERT INTO blood_inventory (blood_group, units_available)
    VALUES (NEW.blood_group, NEW.units_donated)
    ON DUPLICATE KEY UPDATE
        units_available = units_available + NEW.units_donated,
        last_updated = NOW();
END$$
DELIMITER ;

-- ============================================================
-- TRIGGER: Log blood_requests status changes
-- ============================================================
DELIMITER $$
CREATE TRIGGER IF NOT EXISTS trg_after_request_update
AFTER UPDATE ON blood_requests
FOR EACH ROW
BEGIN
    IF OLD.status <> NEW.status THEN
        INSERT INTO activity_logs (action, module, description)
        VALUES (
            'STATUS_CHANGE',
            'blood_requests',
            CONCAT('Request ', NEW.request_code, ' changed from ', OLD.status, ' to ', NEW.status)
        );
    END IF;
END$$
DELIMITER ;

-- ============================================================
-- SEED: Default blood inventory groups
-- ============================================================
INSERT IGNORE INTO blood_inventory (blood_group, units_available, min_threshold) VALUES
    ('A+',  0, 5), ('A-',  0, 3),
    ('B+',  0, 5), ('B-',  0, 3),
    ('AB+', 0, 3), ('AB-', 0, 2),
    ('O+',  0, 5), ('O-',  0, 3);

-- ============================================================
-- SEED: Default admin user  (password: Admin@123)
-- Run utils/hash_password.py to regenerate hash if needed
-- ============================================================
INSERT IGNORE INTO users (username, password_hash, full_name, email, role) VALUES
    ('admin', '$2b$12$Kix4xhNBvLq/pTU6RLpLSOFXJZJq0G4eVLN/qQWq7l7/6dPMI4WAm',
     'System Administrator', 'admin@bloodbank.com', 'admin'),
    ('staff1', '$2b$12$Kix4xhNBvLq/pTU6RLpLSOFXJZJq0G4eVLN/qQWq7l7/6dPMI4WAm',
     'Staff Member', 'staff@bloodbank.com', 'staff');
