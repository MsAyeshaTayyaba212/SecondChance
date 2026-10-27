
CREATE DATABASE IF NOT EXISTS secondchance;
USE secondchance;

CREATE TABLE IF NOT EXISTS items (
    item_id INT AUTO_INCREMENT PRIMARY KEY,
    item_name VARCHAR(100) NOT NULL,
    category VARCHAR(50) NOT NULL,
    item_condition VARCHAR(30) NOT NULL,
    description VARCHAR(500),
    donor_name VARCHAR(100) NOT NULL,
    status VARCHAR(20) DEFAULT 'Available',
    date_listed TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS requests (
    request_id INT AUTO_INCREMENT PRIMARY KEY,
    item_id INT NOT NULL,
    requester_name VARCHAR(100) NOT NULL,
    message VARCHAR(300),
    status VARCHAR(20) DEFAULT 'Pending',
    request_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (item_id) REFERENCES items(item_id)
);

CREATE TABLE IF NOT EXISTS exchanges (
    exchange_id INT AUTO_INCREMENT PRIMARY KEY,
    item_id INT NOT NULL,
    donor_name VARCHAR(100) NOT NULL,
    receiver_name VARCHAR(100) NOT NULL,
    exchange_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (item_id) REFERENCES items(item_id)
);

INSERT INTO items
(item_name, category, item_condition, description, donor_name)
VALUES
('Class 12 Chemistry Book', 'Books', 'Good',
 'Useful chemistry textbook for another student.', 'Aarav'),
('School Backpack', 'School Supplies', 'Very Good',
 'Clean backpack with working zips.', 'Priya'),
('Winter Jacket', 'Clothes', 'Good',
 'Warm jacket in usable condition.', 'Rohan'),
('Study Table Lamp', 'Household', 'Good',
 'Working lamp suitable for a study desk.', 'Ananya');
