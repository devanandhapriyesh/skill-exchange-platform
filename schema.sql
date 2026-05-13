-- ==========================================================
--   SKILL EXCHANGE PLATFORM - MySQL Database Schema
--   Normalized to 3NF
--   Author: CS Mini Project
-- ==========================================================

-- Create and select the database
CREATE DATABASE IF NOT EXISTS skill_exchange_db;
USE skill_exchange_db;

-- ----------------------------------------------------------
-- TABLE 1: Users
-- Stores all registered user accounts
-- ----------------------------------------------------------
CREATE TABLE Users (
    user_id     INT AUTO_INCREMENT PRIMARY KEY,
    full_name   VARCHAR(100)  NOT NULL,
    email       VARCHAR(150)  NOT NULL UNIQUE,        -- No two accounts with same email
    password    VARCHAR(255)  NOT NULL,               -- Stored as bcrypt hash
    bio         TEXT,                                  -- Optional profile description
    location    VARCHAR(100),
    created_at  DATETIME      DEFAULT CURRENT_TIMESTAMP
);

-- ----------------------------------------------------------
-- TABLE 2: Skills
-- A global catalog of all skill types available
-- ----------------------------------------------------------
CREATE TABLE Skills (
    skill_id    INT AUTO_INCREMENT PRIMARY KEY,
    skill_name  VARCHAR(100)  NOT NULL UNIQUE,        -- No duplicate skill names
    category    VARCHAR(100)  NOT NULL                -- e.g. Programming, Music, Design
);

-- ----------------------------------------------------------
-- TABLE 3: User_Skills (Bridge/Junction Table)
-- Resolves Many-to-Many between Users and Skills
-- One user can offer many skills; one skill can be offered by many users
-- ----------------------------------------------------------
CREATE TABLE User_Skills (
    user_skill_id   INT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT          NOT NULL,
    skill_id        INT          NOT NULL,
    proficiency     ENUM('Beginner', 'Intermediate', 'Advanced') DEFAULT 'Intermediate',
    description     TEXT,                             -- Personal description of the skill
    posted_at       DATETIME     DEFAULT CURRENT_TIMESTAMP,

    -- Foreign Key Constraints
    FOREIGN KEY (user_id)  REFERENCES Users(user_id)  ON DELETE CASCADE,
    FOREIGN KEY (skill_id) REFERENCES Skills(skill_id) ON DELETE CASCADE,

    -- A user cannot add the same skill twice
    UNIQUE KEY unique_user_skill (user_id, skill_id)
);

-- ----------------------------------------------------------
-- TABLE 4: Skill_Requests
-- Stores all exchange requests between two users
-- ----------------------------------------------------------
CREATE TABLE Skill_Requests (
    request_id          INT AUTO_INCREMENT PRIMARY KEY,
    sender_id           INT          NOT NULL,         -- User initiating the request
    receiver_id         INT          NOT NULL,         -- User receiving the request
    skill_offered_id    INT          NOT NULL,         -- Skill sender offers to teach
    skill_wanted_id     INT          NOT NULL,         -- Skill sender wants to learn
    status              ENUM('Pending', 'Accepted', 'Rejected') DEFAULT 'Pending',
    message             TEXT,                          -- Optional message from sender
    created_at          DATETIME     DEFAULT CURRENT_TIMESTAMP,

    -- Foreign Key Constraints
    FOREIGN KEY (sender_id)        REFERENCES Users(user_id),
    FOREIGN KEY (receiver_id)      REFERENCES Users(user_id),
    FOREIGN KEY (skill_offered_id) REFERENCES Skills(skill_id),
    FOREIGN KEY (skill_wanted_id)  REFERENCES Skills(skill_id),

    -- A user cannot send a request to themselves
    CHECK (sender_id <> receiver_id)
);

-- ----------------------------------------------------------
-- TABLE 5: Reviews
-- Stores ratings and feedback after accepted exchanges
-- ----------------------------------------------------------
CREATE TABLE Reviews (
    review_id     INT AUTO_INCREMENT PRIMARY KEY,
    request_id    INT   NOT NULL,                     -- Links to the accepted exchange
    reviewer_id   INT   NOT NULL,                     -- User writing the review
    reviewee_id   INT   NOT NULL,                     -- User being reviewed
    rating        INT   NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comments      TEXT,
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,

    -- Foreign Key Constraints
    FOREIGN KEY (request_id)  REFERENCES Skill_Requests(request_id),
    FOREIGN KEY (reviewer_id) REFERENCES Users(user_id),
    FOREIGN KEY (reviewee_id) REFERENCES Users(user_id)
);

-- ----------------------------------------------------------
-- TABLE 6: Messages
-- Stores direct messages exchanged between users
-- Messaging is only allowed after a Skill_Request is Accepted
-- ----------------------------------------------------------
CREATE TABLE Messages (
    message_id      INT AUTO_INCREMENT PRIMARY KEY,
    sender_id       INT          NOT NULL,               -- User who sent the message
    receiver_id     INT          NOT NULL,               -- User who receives the message
    request_id      INT          NOT NULL,               -- The accepted exchange this chat belongs to
    message_text    TEXT         NOT NULL,               -- Message body
    is_read         TINYINT(1)   DEFAULT 0,              -- 0 = unread, 1 = read
    sent_at         DATETIME     DEFAULT CURRENT_TIMESTAMP,

    -- Foreign Key Constraints
    FOREIGN KEY (sender_id)   REFERENCES Users(user_id)         ON DELETE CASCADE,
    FOREIGN KEY (receiver_id) REFERENCES Users(user_id)         ON DELETE CASCADE,
    FOREIGN KEY (request_id)  REFERENCES Skill_Requests(request_id) ON DELETE CASCADE,

    -- A user cannot message themselves
    CHECK (sender_id <> receiver_id)
);

-- ==========================================================
-- SAMPLE TEST DATA
-- ==========================================================

-- Sample Users (passwords are bcrypt hashes of 'password123')
INSERT INTO Users (full_name, email, password, bio, location) VALUES
('Alice Johnson',  'alice@example.com',  '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW', 'I love teaching Python and learning music!', 'Bangalore'),
('Bob Smith',      'bob@example.com',    '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW', 'Graphic designer who wants to learn coding.', 'Mumbai'),
('Carol Davis',    'carol@example.com',  '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW', 'Classical guitarist and language teacher.', 'Chennai');

-- Sample Skills
INSERT INTO Skills (skill_name, category) VALUES
('Python Programming', 'Programming'),
('Graphic Design',     'Design'),
('Guitar Playing',     'Music'),
('Spanish Language',   'Language'),
('Data Analysis',      'Programming'),
('Photography',        'Art');

-- Sample User_Skills (who can teach what)
INSERT INTO User_Skills (user_id, skill_id, proficiency, description) VALUES
(1, 1, 'Advanced',      'I can teach Python from basics to OOP and Flask.'),
(1, 5, 'Intermediate',  'Comfortable with Pandas, NumPy and data visualization.'),
(2, 2, 'Advanced',      'Adobe Illustrator, Photoshop and Figma expert.'),
(2, 6, 'Intermediate',  'Portrait and landscape photography.'),
(3, 3, 'Advanced',      'Classical and fingerstyle guitar, 10 years experience.'),
(3, 4, 'Advanced',      'Native Spanish speaker, can teach from scratch.');

-- Sample Skill Request
INSERT INTO Skill_Requests (sender_id, receiver_id, skill_offered_id, skill_wanted_id, status, message) VALUES
(1, 2, 1, 2, 'Pending',  'Hi Bob! I can teach you Python if you teach me Graphic Design.'),
(2, 3, 2, 3, 'Accepted', 'Hey Carol, would love to trade Design skills for Guitar!');

-- Sample Review (for the accepted request)
INSERT INTO Reviews (request_id, reviewer_id, reviewee_id, rating, comments) VALUES
(2, 2, 3, 5, 'Carol was an amazing guitar teacher! Highly recommended.');

-- Sample Messages (for the accepted request_id=2 between Bob and Carol)
INSERT INTO Messages (sender_id, receiver_id, request_id, message_text) VALUES
(2, 3, 2, 'Hi Carol! Really excited to start our skill exchange. When are you free for a guitar session?'),
(3, 2, 2, 'Hey Bob! I am free this weekend. How about Saturday at 3 PM? We can do Guitar first then Design!'),
(2, 3, 2, 'Saturday works perfectly! Should we meet online or in person?'),
(3, 2, 2, 'Let''s do a video call — I will send you a link closer to the time. See you then!');
