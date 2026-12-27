-- ========================================================================
-- Community Food Rescue - Complete MySQL Database Schema & Seed Data
-- Architecture Tables: Users, Food_Donations, Requests, Transactions, Feedback
-- Compatible with MySQL 8.0+ / MariaDB 10.5+
-- ========================================================================

CREATE DATABASE IF NOT EXISTS `community_food_rescue`
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

USE `community_food_rescue`;

-- ------------------------------------------------------------------------
-- 1. Table: Users
-- Role-based accounts for Donors, NGOs, Volunteers, and Admins
-- ------------------------------------------------------------------------
DROP TABLE IF EXISTS `Feedback`;
DROP TABLE IF EXISTS `Transactions`;
DROP TABLE IF EXISTS `Requests`;
DROP TABLE IF EXISTS `Food_Donations`;
DROP TABLE IF EXISTS `Users`;

CREATE TABLE `Users` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `email` VARCHAR(120) NOT NULL UNIQUE,
    `password_hash` VARCHAR(256) NOT NULL,
    `name` VARCHAR(100) NOT NULL,
    `role` ENUM('DONOR', 'NGO', 'VOLUNTEER', 'ADMIN') NOT NULL DEFAULT 'DONOR',
    `phone` VARCHAR(25) NULL,
    `address` VARCHAR(255) NULL,
    `city` VARCHAR(100) NULL,
    `latitude` DECIMAL(10, 6) NULL,
    `longitude` DECIMAL(10, 6) NULL,
    `organization_name` VARCHAR(150) NULL,
    `registration_number` VARCHAR(100) NULL,
    `capacity_beneficiaries` INT NULL COMMENT 'Daily meals served (for NGOs)',
    `vehicle_type` VARCHAR(50) NULL COMMENT 'Transport vehicle (for Volunteers)',
    `is_active` TINYINT(1) NOT NULL DEFAULT 1,
    `is_verified` TINYINT(1) NOT NULL DEFAULT 0,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX `idx_users_role` (`role`),
    INDEX `idx_users_email` (`email`),
    INDEX `idx_users_city` (`city`),
    INDEX `idx_users_coords` (`latitude`, `longitude`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------
-- 2. Table: Food_Donations
-- Surplus food listings posted by Food Donors
-- ------------------------------------------------------------------------
CREATE TABLE `Food_Donations` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `donor_id` INT NOT NULL,
    `title` VARCHAR(150) NOT NULL,
    `description` TEXT NULL,
    `category` VARCHAR(50) NOT NULL DEFAULT 'Cooked Meals',
    `quantity` DECIMAL(10, 2) NOT NULL,
    `unit` VARCHAR(20) NOT NULL DEFAULT 'kg',
    `expiry_time` DATETIME NOT NULL,
    `storage_requirement` VARCHAR(50) NOT NULL DEFAULT 'Ambient',
    `pickup_address` VARCHAR(255) NOT NULL,
    `city` VARCHAR(100) NULL,
    `latitude` DECIMAL(10, 6) NULL,
    `longitude` DECIMAL(10, 6) NULL,
    `contact_phone` VARCHAR(25) NULL,
    `status` ENUM('AVAILABLE', 'RESERVED', 'PICKED_UP', 'DELIVERED', 'EXPIRED', 'CANCELLED') NOT NULL DEFAULT 'AVAILABLE',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT `fk_donations_donor` FOREIGN KEY (`donor_id`) 
        REFERENCES `Users` (`id`) ON DELETE CASCADE,
    INDEX `idx_donations_status` (`status`),
    INDEX `idx_donations_expiry` (`expiry_time`),
    INDEX `idx_donations_category` (`category`),
    INDEX `idx_donations_coords` (`latitude`, `longitude`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------
-- 3. Table: Requests
-- Food claim requests submitted by NGOs for specific donations
-- ------------------------------------------------------------------------
CREATE TABLE `Requests` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `donation_id` INT NOT NULL,
    `ngo_id` INT NOT NULL,
    `requested_quantity` DECIMAL(10, 2) NOT NULL,
    `delivery_needed` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '1 = volunteer transport, 0 = direct self pickup',
    `notes` TEXT NULL,
    `status` ENUM('PENDING', 'APPROVED', 'REJECTED', 'COMPLETED', 'CANCELLED') NOT NULL DEFAULT 'PENDING',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT `fk_requests_donation` FOREIGN KEY (`donation_id`) 
        REFERENCES `Food_Donations` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_requests_ngo` FOREIGN KEY (`ngo_id`) 
        REFERENCES `Users` (`id`) ON DELETE CASCADE,
    INDEX `idx_requests_status` (`status`),
    INDEX `idx_requests_ngo` (`ngo_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------
-- 4. Table: Transactions (Delivery & Logistics Fulfillment)
-- Tracks the pickup, transit, and delivery execution by Volunteers
-- ------------------------------------------------------------------------
CREATE TABLE `Transactions` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `request_id` INT NOT NULL UNIQUE,
    `volunteer_id` INT NULL,
    `status` ENUM('PENDING', 'ACCEPTED', 'IN_TRANSIT', 'DELIVERED', 'CANCELLED') NOT NULL DEFAULT 'PENDING',
    `accepted_at` DATETIME NULL,
    `picked_up_at` DATETIME NULL,
    `delivered_at` DATETIME NULL,
    `delivery_notes` TEXT NULL,
    `verification_code` VARCHAR(20) NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT `fk_transactions_request` FOREIGN KEY (`request_id`) 
        REFERENCES `Requests` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_transactions_volunteer` FOREIGN KEY (`volunteer_id`) 
        REFERENCES `Users` (`id`) ON DELETE SET NULL,
    INDEX `idx_transactions_status` (`status`),
    INDEX `idx_transactions_volunteer` (`volunteer_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------------------
-- 5. Table: Feedback
-- Quality ratings and trust reviews between Donors, NGOs, and Volunteers
-- ------------------------------------------------------------------------
CREATE TABLE `Feedback` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `transaction_id` INT NOT NULL,
    `from_user_id` INT NOT NULL,
    `to_user_id` INT NOT NULL,
    `rating` TINYINT NOT NULL COMMENT '1 to 5 stars',
    `comment` TEXT NULL,
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_feedback_transaction` FOREIGN KEY (`transaction_id`) 
        REFERENCES `Transactions` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_feedback_from_user` FOREIGN KEY (`from_user_id`) 
        REFERENCES `Users` (`id`) ON DELETE CASCADE,
    CONSTRAINT `fk_feedback_to_user` FOREIGN KEY (`to_user_id`) 
        REFERENCES `Users` (`id`) ON DELETE CASCADE,
    CONSTRAINT `chk_feedback_rating` CHECK (`rating` BETWEEN 1 AND 5),
    INDEX `idx_feedback_transaction` (`transaction_id`),
    INDEX `idx_feedback_to_user` (`to_user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- ========================================================================
-- SAMPLE SEED DATA (Ready to Demo without manual row entry)
-- All user accounts use password: password123
-- Password hash: scrypt:32768:8:1$ZZv9GfxGTv5MNDaM$7d7a0c2295fd74263d41bbc0fd5206a4835f753d354c7e90e7e6d13357786f8b8ee29569734bbf06282ea3e6413ccbe985b631ca2a7f7feb757e5245f777c94c
-- ========================================================================

-- 1. Insert Users (Admin, 2 Donors, 2 NGOs, 2 Volunteers)
INSERT INTO `Users` (`id`, `email`, `password_hash`, `name`, `role`, `phone`, `address`, `city`, `latitude`, `longitude`, `organization_name`, `registration_number`, `capacity_beneficiaries`, `vehicle_type`, `is_active`, `is_verified`) VALUES
(1, 'admin@foodrescue.org', 'scrypt:32768:8:1$ZZv9GfxGTv5MNDaM$7d7a0c2295fd74263d41bbc0fd5206a4835f753d354c7e90e7e6d13357786f8b8ee29569734bbf06282ea3e6413ccbe985b631ca2a7f7feb757e5245f777c94c', 'Sarah Connor (Admin)', 'ADMIN', '555-0001', '100 Civic Center Plaza', 'Metro City', 40.712800, -74.006000, 'Community Food Rescue HQ', 'SYS-ADMIN-01', NULL, NULL, 1, 1),
(2, 'greenbakery@donor.org', 'scrypt:32768:8:1$ZZv9GfxGTv5MNDaM$7d7a0c2295fd74263d41bbc0fd5206a4835f753d354c7e90e7e6d13357786f8b8ee29569734bbf06282ea3e6413ccbe985b631ca2a7f7feb757e5245f777c94c', 'Elena Rostova', 'DONOR', '555-0101', '142 Bakery Way', 'Metro City', 40.712800, -74.006000, 'Green Earth Artisan Bakery', 'BAKE-8912', NULL, NULL, 1, 1),
(3, 'bistrodining@donor.org', 'scrypt:32768:8:1$ZZv9GfxGTv5MNDaM$7d7a0c2295fd74263d41bbc0fd5206a4835f753d354c7e90e7e6d13357786f8b8ee29569734bbf06282ea3e6413ccbe985b631ca2a7f7feb757e5245f777c94c', 'Chef Marco Rossi', 'DONOR', '555-0102', '88 Riverfront Ave', 'Metro City', 40.730600, -73.935200, 'Bistro Bella Cucina', 'REST-4401', NULL, NULL, 1, 1),
(4, 'hopehaven@ngo.org', 'scrypt:32768:8:1$ZZv9GfxGTv5MNDaM$7d7a0c2295fd74263d41bbc0fd5206a4835f753d354c7e90e7e6d13357786f8b8ee29569734bbf06282ea3e6413ccbe985b631ca2a7f7feb757e5245f777c94c', 'Pastor David Miller', 'NGO', '555-0201', '55 Hope Street', 'Metro City', 40.715000, -74.002000, 'Hope Haven Community Shelter', 'NGO-88214', 80, NULL, 1, 1),
(5, 'cityshelter@ngo.org', 'scrypt:32768:8:1$ZZv9GfxGTv5MNDaM$7d7a0c2295fd74263d41bbc0fd5206a4835f753d354c7e90e7e6d13357786f8b8ee29569734bbf06282ea3e6413ccbe985b631ca2a7f7feb757e5245f777c94c', 'Dr. Anita Roy', 'NGO', '555-0202', '400 Broadway Ave', 'Metro City', 40.758900, -73.985100, 'Metro Central Food Bank', 'NGO-55109', 250, NULL, 1, 1),
(6, 'alex.runner@volunteer.org', 'scrypt:32768:8:1$ZZv9GfxGTv5MNDaM$7d7a0c2295fd74263d41bbc0fd5206a4835f753d354c7e90e7e6d13357786f8b8ee29569734bbf06282ea3e6413ccbe985b631ca2a7f7feb757e5245f777c94c', 'Alex Rivera', 'VOLUNTEER', '555-0301', '220 Hudson Blvd', 'Metro City', 40.720000, -74.000000, NULL, NULL, NULL, 'Cargo Van (High Capacity)', 1, 1),
(7, 'samantha.bike@volunteer.org', 'scrypt:32768:8:1$ZZv9GfxGTv5MNDaM$7d7a0c2295fd74263d41bbc0fd5206a4835f753d354c7e90e7e6d13357786f8b8ee29569734bbf06282ea3e6413ccbe985b631ca2a7f7feb757e5245f777c94c', 'Samantha Lee', 'VOLUNTEER', '555-0302', '15 Spring St', 'Metro City', 40.730000, -73.990000, NULL, NULL, NULL, 'Electric Cargo Bike', 1, 1);

-- 2. Insert Food Donations (Varied categories, urgencies, and statuses)
INSERT INTO `Food_Donations` (`id`, `donor_id`, `title`, `description`, `category`, `quantity`, `unit`, `expiry_time`, `storage_requirement`, `pickup_address`, `city`, `latitude`, `longitude`, `contact_phone`, `status`, `created_at`) VALUES
(1, 2, 'Artisanal Sourdough, Baguettes & Croissants', 'Freshly baked this morning; unsliced sourdough loaves and butter croissants. Food-grade packed.', 'Bakery', 28.00, 'kg', DATE_ADD(NOW(), INTERVAL 3 HOUR), 'Ambient', '142 Bakery Way', 'Metro City', 40.712800, -74.006000, '555-0101', 'AVAILABLE', NOW()),
(2, 3, 'Warm Prepared Trays of Lasagna & Grilled Chicken', 'Hot buffet surplus from corporate luncheon. Maintained at safe holding temperatures. Contains dairy/gluten.', 'Cooked Meals', 45.00, 'portions', DATE_ADD(NOW(), INTERVAL 7 HOUR), 'Refrigerated', '88 Riverfront Ave', 'Metro City', 40.730600, -73.935200, '555-0102', 'AVAILABLE', NOW()),
(3, 2, 'Organic Crates of Carrots, Spinach & Vine Tomatoes', 'Farm-fresh surplus vegetables, unblemished, ready for cooking.', 'Raw Produce', 60.00, 'kg', DATE_ADD(NOW(), INTERVAL 36 HOUR), 'Ambient', '142 Bakery Way', 'Metro City', 40.712800, -74.006000, '555-0101', 'AVAILABLE', NOW()),
(4, 3, 'Chilled Whole Milk & Greek Yogurt Crates', 'Grade A pasteurized dairy products kept continuously refrigerated under 3 deg C.', 'Dairy', 35.00, 'packs', DATE_ADD(NOW(), INTERVAL 14 HOUR), 'Refrigerated', '88 Riverfront Ave', 'Metro City', 40.730600, -73.935200, '555-0102', 'PICKED_UP', NOW()),
(5, 2, 'Assorted Gourmet Deli Sandwiches & Wraps', 'Individually wrapped turkey, cheese, and veggie wraps from morning conference.', 'Cooked Meals', 75.00, 'portions', DATE_SUB(NOW(), INTERVAL 12 HOUR), 'Refrigerated', '142 Bakery Way', 'Metro City', 40.712800, -74.006000, '555-0101', 'DELIVERED', DATE_SUB(NOW(), INTERVAL 1 DAY)),
(6, 3, 'Canned Soups & Pantry Shelf Staples', 'High protein lentil soups and canned diced tomatoes with 6+ month shelf life.', 'Packaged Food', 50.00, 'kg', DATE_ADD(NOW(), INTERVAL 180 DAY), 'Ambient', '88 Riverfront Ave', 'Metro City', 40.730600, -73.935200, '555-0102', 'AVAILABLE', NOW());

-- 3. Insert Requests (NGO Claims)
INSERT INTO `Requests` (`id`, `donation_id`, `ngo_id`, `requested_quantity`, `delivery_needed`, `notes`, `status`, `created_at`) VALUES
(1, 4, 4, 35.00, 1, 'Urgent breakfast program support for 70 residents at Hope Haven.', 'APPROVED', DATE_SUB(NOW(), INTERVAL 2 HOUR)),
(2, 5, 5, 75.00, 1, 'Delivered to Metro Central Food Bank for afternoon distribution.', 'COMPLETED', DATE_SUB(NOW(), INTERVAL 26 HOUR)),
(3, 1, 4, 15.00, 1, 'Seeking 15 kg of bread for evening soup kitchen meal service.', 'PENDING', DATE_SUB(NOW(), INTERVAL 30 MINUTE));

-- 4. Insert Transactions (Logistics Fulfillment & Volunteer Missions)
INSERT INTO `Transactions` (`id`, `request_id`, `volunteer_id`, `status`, `accepted_at`, `picked_up_at`, `delivered_at`, `delivery_notes`, `verification_code`, `created_at`) VALUES
(1, 1, 6, 'IN_TRANSIT', DATE_SUB(NOW(), INTERVAL 45 MINUTE), DATE_SUB(NOW(), INTERVAL 15 MINUTE), NULL, 'Collected dairy packages in insulated cooler chests. Currently en route to Hope Haven.', 'RESCUE-8921', DATE_SUB(NOW(), INTERVAL 1 HOUR)),
(2, 2, 7, 'DELIVERED', DATE_SUB(NOW(), INTERVAL 25 HOUR), DATE_SUB(NOW(), INTERVAL 24 HOUR), DATE_SUB(NOW(), INTERVAL 23 HOUR), 'Safe temperature handoff completed with Metro Central Food Bank receiving dock.', 'RESCUE-5412', DATE_SUB(NOW(), INTERVAL 26 HOUR));

-- 5. Insert Feedback (Trust & Quality Ratings)
INSERT INTO `Feedback` (`id`, `transaction_id`, `from_user_id`, `to_user_id`, `rating`, `comment`, `created_at`) VALUES
(1, 2, 5, 2, 5, 'Exceptional quality sandwiches! Fresh and clean, feeding 75 vulnerable individuals. Thank you Green Earth Bakery!', DATE_SUB(NOW(), INTERVAL 22 HOUR)),
(2, 2, 5, 7, 5, 'Samantha arrived promptly with electric cargo bike. Very polite, clean handling, and professional coordination!', DATE_SUB(NOW(), INTERVAL 22 HOUR)),
(3, 2, 2, 7, 5, 'Volunteer Samantha arrived exactly at scheduled pickup window with food-safe boxes. Highly recommended courier!', DATE_SUB(NOW(), INTERVAL 21 HOUR));

-- Display confirmation of seeded records
SELECT 'Schema and seed data created successfully!' AS Result;
SELECT 'Users' AS `Table`, COUNT(*) AS `Total_Rows` FROM `Users`
UNION ALL
SELECT 'Food_Donations', COUNT(*) FROM `Food_Donations`
UNION ALL
SELECT 'Requests', COUNT(*) FROM `Requests`
UNION ALL
SELECT 'Transactions', COUNT(*) FROM `Transactions`
UNION ALL
SELECT 'Feedback', COUNT(*) FROM `Feedback`;
