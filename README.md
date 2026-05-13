# SkillSwap — Skill Exchange Platform
## DBMS Mini Project | Python Flask + MySQL

---

## 📁 Folder Structure

```
skill_exchange/
│
├── app.py                  ← Main Flask backend (all routes & logic)
├── requirements.txt        ← Python dependencies
├── schema.sql              ← MySQL CREATE TABLE queries + sample data
│
├── templates/              ← HTML templates (Jinja2)
│   ├── base.html           ← Shared layout (navbar, footer, flash messages)
│   ├── index.html          ← Landing / home page
│   ├── login.html          ← Login form
│   ├── register.html       ← Registration form
│   ├── dashboard.html      ← User dashboard (skills, requests)
│   ├── add_skill.html      ← Add a skill form
│   ├── browse.html         ← Browse all skills
│   ├── send_request.html   ← Send exchange request form
│   ├── review.html         ← Leave a review form
│   └── profile.html        ← Public user profile
│
└── static/
    └── css/
        └── style.css       ← All CSS styles
```

---

## ⚙️ Step-by-Step Setup Instructions

### Step 1: Install Python & pip
Make sure Python 3.8+ is installed.
```bash
python --version
```

### Step 2: Install MySQL
- Download MySQL Community Server from https://dev.mysql.com/downloads/
- Note your root password during setup

### Step 3: Create the Database
Open MySQL command line or MySQL Workbench and run:
```sql
SOURCE /path/to/skill_exchange/schema.sql;
```
Or paste the entire contents of `schema.sql` into MySQL Workbench and execute.

### Step 4: Configure Database Credentials
Open `app.py` and update the DB_CONFIG section:
```python
DB_CONFIG = {
    'host':     'localhost',
    'user':     'root',         # your MySQL username
    'password': 'your_password', # your MySQL password
    'database': 'skill_exchange_db'
}
```

### Step 5: Create Python Virtual Environment (Recommended)
```bash
cd skill_exchange
python -m venv venv

# On Windows:
venv\Scripts\activate

# On Mac/Linux:
source venv/bin/activate
```

### Step 6: Install Python Dependencies
```bash
pip install -r requirements.txt
```

### Step 7: Run the Application
```bash
python app.py
```

### Step 8: Open in Browser
Visit: **http://127.0.0.1:5000**

### Demo Login Credentials (from sample data)
- **alice@example.com** / password123
- **bob@example.com** / password123
- **carol@example.com** / password123

---

## 🗃️ Database Schema Explanation

### Tables Overview

| Table | Purpose |
|---|---|
| Users | Stores all registered user accounts |
| Skills | Global catalog of all skill types |
| User_Skills | Bridge table (M:N between Users & Skills) |
| Skill_Requests | Exchange requests between users |
| Reviews | Ratings and feedback after exchanges |

---

## 🔗 Relationship Explanations

### One-to-Many Relationships

1. **Users → User_Skills** (1:M)
   - One user can offer many skills
   - Each User_Skills row belongs to exactly one user
   - `user_id` in User_Skills is a FK to Users

2. **Skills → User_Skills** (1:M)
   - One skill can be offered by many users
   - Each User_Skills row references one skill
   - `skill_id` in User_Skills is a FK to Skills

3. **Users → Skill_Requests** (1:M, twice)
   - One user can send many requests (as sender_id)
   - One user can receive many requests (as receiver_id)

4. **Skill_Requests → Reviews** (1:M)
   - One accepted exchange can generate reviews
   - Each review links back to one request

### Many-to-Many Relationship

**Users ←→ Skills (resolved through User_Skills)**

A user can teach many skills. A skill can be taught by many users.
This cannot be stored directly in SQL — so we use a **bridge table**:

```
Users ──(1:M)── User_Skills ──(M:1)── Skills
```

The `UNIQUE KEY (user_id, skill_id)` in User_Skills ensures a user
can't add the same skill twice.

---

## 🔄 Data Flow Explanation

### How Frontend Connects to Backend

```
Browser (HTML Form)
       ↓  HTTP POST request with form data
Flask Route in app.py
       ↓  Python processes the data
MySQL Database
       ↓  Returns query result
Flask renders HTML template with data
       ↓
Browser displays the response
```

### Detailed Flow Examples

#### User Registration
1. User fills form at `/register` (register.html)
2. Browser sends POST request to Flask `/register` route
3. Flask reads `request.form['email']`, `request.form['password']`, etc.
4. Werkzeug hashes the password: `generate_password_hash(password)`
5. Flask executes: `INSERT INTO Users (...) VALUES (...)`
6. MySQL stores the row; returns new `user_id`
7. Flask redirects browser to `/login`

#### Login & Sessions
1. User submits email + password at `/login`
2. Flask queries: `SELECT * FROM Users WHERE email = ?`
3. Werkzeug verifies hash: `check_password_hash(stored, entered)`
4. If valid: Flask stores `session['user_id'] = user_id`
5. Session is stored as a signed cookie in the browser
6. Every subsequent request, Flask reads `session['user_id']` to know who's logged in

#### Skill Exchange Request
1. User clicks "Request Exchange" on browse page
2. Browser navigates to `/request/send/<receiver_id>/<skill_id>`
3. User fills form (chooses which skill to offer, writes message)
4. Flask inserts: `INSERT INTO Skill_Requests (..., status='Pending')`
5. Receiver sees it in their dashboard via:
   `SELECT * FROM Skill_Requests WHERE receiver_id = ?`
6. Receiver clicks Accept → Flask runs:
   `UPDATE Skill_Requests SET status='Accepted' WHERE request_id = ?`

---

## 📊 ER Diagram (Text Representation)

```
┌─────────────┐     1:M      ┌──────────────┐     M:1      ┌──────────┐
│    Users    │──────────────│  User_Skills │──────────────│  Skills  │
│─────────────│              │──────────────│              │──────────│
│ user_id(PK) │              │user_skill(PK)│              │skill_id  │
│ full_name   │              │ user_id (FK) │              │skill_name│
│ email       │              │ skill_id (FK)│              │category  │
│ password    │              │ proficiency  │              └──────────┘
│ bio         │              │ description  │
│ location    │              └──────────────┘
│ created_at  │
└──────┬──────┘
       │                ┌──────────────────┐
       │ 1:M (sender)   │  Skill_Requests  │
       │───────────────▶│──────────────────│
       │ 1:M (receiver) │ request_id (PK)  │
       │───────────────▶│ sender_id (FK)   │
                        │ receiver_id (FK) │
                        │skill_offered(FK) │       ┌─────────┐
                        │skill_wanted (FK) │  1:M  │ Reviews │
                        │ status (ENUM)    │───────│─────────│
                        │ message          │       │review_id│
                        │ created_at       │       │req_id   │
                        └──────────────────┘       │reviewer │
                                                   │reviewee │
                                                   │ rating  │
                                                   │comments │
                                                   └─────────┘
```

---

## 🧠 Normalization (3NF) Explanation

### 1NF ✅
- All columns hold atomic (single) values
- No repeating groups — skills are in a separate table, not comma-separated

### 2NF ✅
- No partial dependencies on composite keys
- In User_Skills, `description` and `proficiency` describe the *combination*
  of user+skill — not just the user or just the skill alone

### 3NF ✅
- No transitive dependencies
- In Users: `location` depends on `user_id`, not on `email`
- No column is determined by another non-key column

---

## 🔒 Security Features

| Feature | Implementation |
|---|---|
| Password hashing | `werkzeug.security.generate_password_hash` (bcrypt) |
| Login sessions | Flask signed sessions with `secret_key` |
| Auth guard | `@login_required` decorator on all protected routes |
| SQL injection prevention | Parameterized queries with `%s` placeholders |
| Self-request prevention | `CHECK (sender_id <> receiver_id)` in DB |
| Ownership verification | Routes check `user_id` before update/delete |

---

## 📝 Sample Test Data

The `schema.sql` file includes:
- 3 sample users (Alice, Bob, Carol)
- 6 skills across different categories
- 6 user-skill mappings
- 2 exchange requests (1 Pending, 1 Accepted)
- 1 review

---

## 🎓 Key DBMS Concepts Demonstrated

1. **Primary Keys** — Every table has a unique identifier column
2. **Foreign Keys** — Enforce referential integrity between tables
3. **Normalization (3NF)** — No redundancy, proper dependency structure
4. **Many-to-Many** — Resolved using User_Skills bridge table
5. **ENUM** — Status field restricted to valid values only
6. **CHECK constraint** — Validates rating range and prevents self-requests
7. **UNIQUE constraint** — Prevents duplicate emails and skill entries
8. **ON DELETE CASCADE** — Automatically cleans child records
9. **JOINs** — Used extensively to combine data from multiple tables
10. **Parameterized queries** — Prevents SQL injection

---

## ▶️ Quick Test Checklist

- [ ] Register a new account
- [ ] Log in with alice@example.com / password123
- [ ] Add a skill from the dashboard
- [ ] Browse skills and send an exchange request
- [ ] Log in as bob@example.com and accept/reject the request
- [ ] Leave a review for an accepted exchange
- [ ] View a user's public profile
