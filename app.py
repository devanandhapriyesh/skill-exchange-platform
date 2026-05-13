# ==========================================================
#   SKILL EXCHANGE PLATFORM - Flask Backend
#   app.py - Main application file
#
#   Data Flow:
#   Browser --> Flask Route --> MySQL Query --> Response --> HTML Template
# ==========================================================

from flask import Flask, render_template, request, redirect, url_for, session, flash
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

# ----------------------------------------------------------
# App Configuration
# ----------------------------------------------------------
app = Flask(__name__)
app.secret_key = 'skillexchange_secret_2024'   # Used to sign session cookies

# ----------------------------------------------------------
# Database Configuration
# Change host/user/password to match your MySQL setup
# ----------------------------------------------------------
DB_CONFIG = {
    'host':     'localhost',
    'user':     'root',          # Your MySQL username
    'password': '1234',              # Your MySQL password
    'database': 'skill_exchange_db'
}

# ----------------------------------------------------------
# Helper: Get a database connection
# Call this inside any route that needs the database
# ----------------------------------------------------------
def get_db():
    """Returns a new MySQL connection."""
    return mysql.connector.connect(**DB_CONFIG)

# ----------------------------------------------------------
# Decorator: Protect routes that require login
# Usage: Add @login_required above any route function
# ----------------------------------------------------------
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


# ==========================================================
# SECTION 1: AUTH ROUTES (Register / Login / Logout)
# ==========================================================

@app.route('/')
def index():
    """Landing page — redirect to dashboard if logged in."""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    """
    GET  → Show registration form
    POST → Validate input, hash password, insert into Users table
    """
    if request.method == 'POST':
        name     = request.form['full_name'].strip()
        email    = request.form['email'].strip().lower()
        password = request.form['password']
        bio      = request.form.get('bio', '').strip()
        location = request.form.get('location', '').strip()

        # Basic validation
        if not name or not email or not password:
            flash('Name, email and password are required.', 'danger')
            return render_template('register.html')

        # Hash the password before storing (security best practice)
        hashed_pw = generate_password_hash(password)

        db  = get_db()
        cur = db.cursor()
        try:
            cur.execute(
                "INSERT INTO Users (full_name, email, password, bio, location) VALUES (%s, %s, %s, %s, %s)",
                (name, email, hashed_pw, bio, location)
            )
            db.commit()
            flash('Account created! Please log in.', 'success')
            return redirect(url_for('login'))
        except mysql.connector.IntegrityError:
            # UNIQUE constraint on email was violated
            flash('Email already registered. Try logging in.', 'danger')
        finally:
            cur.close()
            db.close()

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    """
    GET  → Show login form
    POST → Verify email+password, set session variables
    """
    if request.method == 'POST':
        email    = request.form['email'].strip().lower()
        password = request.form['password']

        db  = get_db()
        cur = db.cursor(dictionary=True)   # dictionary=True returns rows as dicts
        cur.execute("SELECT * FROM Users WHERE email = %s", (email,))
        user = cur.fetchone()
        cur.close()
        db.close()

        if user and check_password_hash(user['password'], password):
            # Store user info in session (like a login cookie)
            session['user_id']   = user['user_id']
            session['user_name'] = user['full_name']
            flash(f"Welcome back, {user['full_name']}!", 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password.', 'danger')

    return render_template('login.html')


@app.route('/logout')
def logout():
    """Clear session and redirect to home."""
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))


# ==========================================================
# SECTION 2: DASHBOARD
# ==========================================================

@app.route('/dashboard')
@login_required
def dashboard():
    """
    Main dashboard — shows:
    - User's profile summary
    - User's listed skills
    - Incoming exchange requests
    - Sent requests
    """
    user_id = session['user_id']
    db  = get_db()
    cur = db.cursor(dictionary=True)

    # Fetch current user's profile
    cur.execute("SELECT * FROM Users WHERE user_id = %s", (user_id,))
    user = cur.fetchone()

    # Fetch skills this user is offering
    cur.execute("""
        SELECT us.user_skill_id, s.skill_name, s.category, us.proficiency, us.description
        FROM User_Skills us
        JOIN Skills s ON us.skill_id = s.skill_id
        WHERE us.user_id = %s
        ORDER BY us.posted_at DESC
    """, (user_id,))
    my_skills = cur.fetchall()

    # Fetch incoming requests (someone wants to exchange with this user)
    cur.execute("""
        SELECT sr.request_id, sr.status, sr.message, sr.created_at,
               u.full_name AS sender_name,
               s1.skill_name AS skill_offered,
               s2.skill_name AS skill_wanted
        FROM Skill_Requests sr
        JOIN Users  u  ON sr.sender_id       = u.user_id
        JOIN Skills s1 ON sr.skill_offered_id = s1.skill_id
        JOIN Skills s2 ON sr.skill_wanted_id  = s2.skill_id
        WHERE sr.receiver_id = %s
        ORDER BY sr.created_at DESC
    """, (user_id,))
    incoming = cur.fetchall()

    # Fetch outgoing requests (requests this user sent)
    cur.execute("""
        SELECT sr.request_id, sr.status, sr.message, sr.created_at,
               u.full_name AS receiver_name,
               s1.skill_name AS skill_offered,
               s2.skill_name AS skill_wanted
        FROM Skill_Requests sr
        JOIN Users  u  ON sr.receiver_id      = u.user_id
        JOIN Skills s1 ON sr.skill_offered_id = s1.skill_id
        JOIN Skills s2 ON sr.skill_wanted_id  = s2.skill_id
        WHERE sr.sender_id = %s
        ORDER BY sr.created_at DESC
    """, (user_id,))
    outgoing = cur.fetchall()

    cur.close()
    db.close()

    return render_template('dashboard.html',
                           user=user,
                           my_skills=my_skills,
                           incoming=incoming,
                           outgoing=outgoing)


# ==========================================================
# SECTION 3: SKILL MANAGEMENT
# ==========================================================

@app.route('/skills/add', methods=['GET', 'POST'])
@login_required
def add_skill():
    """
    GET  → Show add-skill form with existing skills dropdown + category list
    POST → Insert into User_Skills (and Skills if new skill entered)
    """
    db  = get_db()
    cur = db.cursor(dictionary=True)

    if request.method == 'POST':
        skill_input  = request.form['skill_name'].strip()
        category     = request.form['category'].strip()
        proficiency  = request.form['proficiency']
        description  = request.form.get('description', '').strip()
        user_id      = session['user_id']

        # Step 1: Find or create the skill in the Skills catalog
        cur.execute("SELECT skill_id FROM Skills WHERE skill_name = %s", (skill_input,))
        existing = cur.fetchone()

        if existing:
            skill_id = existing['skill_id']
        else:
            # New skill — insert into catalog
            cur.execute("INSERT INTO Skills (skill_name, category) VALUES (%s, %s)",
                        (skill_input, category))
            db.commit()
            skill_id = cur.lastrowid

        # Step 2: Link this skill to the user
        try:
            cur.execute("""
                INSERT INTO User_Skills (user_id, skill_id, proficiency, description)
                VALUES (%s, %s, %s, %s)
            """, (user_id, skill_id, proficiency, description))
            db.commit()
            flash(f'Skill "{skill_input}" added successfully!', 'success')
            return redirect(url_for('dashboard'))
        except mysql.connector.IntegrityError:
            flash('You have already added this skill.', 'warning')

    # For the form: fetch all existing skill names and categories
    cur.execute("SELECT DISTINCT skill_name FROM Skills ORDER BY skill_name")
    all_skills = cur.fetchall()

    categories = ['Programming', 'Design', 'Music', 'Language', 'Art',
                  'Science', 'Sports', 'Cooking', 'Business', 'Other']

    cur.close()
    db.close()
    return render_template('add_skill.html', all_skills=all_skills, categories=categories)


@app.route('/skills/delete/<int:user_skill_id>', methods=['POST'])
@login_required
def delete_skill(user_skill_id):
    """Remove a skill from the logged-in user's list."""
    db  = get_db()
    cur = db.cursor()
    # Only delete if it belongs to the current user (security check)
    cur.execute("DELETE FROM User_Skills WHERE user_skill_id = %s AND user_id = %s",
                (user_skill_id, session['user_id']))
    db.commit()
    cur.close()
    db.close()
    flash('Skill removed.', 'info')
    return redirect(url_for('dashboard'))


# ==========================================================
# SECTION 4: BROWSE SKILLS & SEND REQUESTS
# ==========================================================

@app.route('/browse')
@login_required
def browse():
    """
    Shows all skills listed by other users.
    Supports optional search by skill name or category.
    """
    search   = request.args.get('search', '').strip()
    category = request.args.get('category', '').strip()
    user_id  = session['user_id']

    db  = get_db()
    cur = db.cursor(dictionary=True)

    # Base query — join User_Skills with Skills and Users
    query = """
        SELECT us.user_skill_id, us.proficiency, us.description,
               s.skill_id, s.skill_name, s.category,
               u.user_id, u.full_name, u.location
        FROM User_Skills us
        JOIN Skills s ON us.skill_id = s.skill_id
        JOIN Users  u ON us.user_id  = u.user_id
        WHERE us.user_id != %s
    """
    params = [user_id]

    # Apply optional filters
    if search:
        query  += " AND s.skill_name LIKE %s"
        params.append(f'%{search}%')
    if category:
        query  += " AND s.category = %s"
        params.append(category)

    query += " ORDER BY us.posted_at DESC"
    cur.execute(query, params)
    skills = cur.fetchall()

    # Get unique categories for the filter dropdown
    cur.execute("SELECT DISTINCT category FROM Skills ORDER BY category")
    categories = [row['category'] for row in cur.fetchall()]

    cur.close()
    db.close()
    return render_template('browse.html', skills=skills, categories=categories,
                           search=search, selected_category=category)


@app.route('/request/send/<int:receiver_id>/<int:skill_wanted_id>', methods=['GET', 'POST'])
@login_required
def send_request(receiver_id, skill_wanted_id):
    """
    GET  → Show request form (let user choose which skill they'll offer)
    POST → Insert into Skill_Requests table with status='Pending'
    """
    sender_id = session['user_id']
    db  = get_db()
    cur = db.cursor(dictionary=True)

    if request.method == 'POST':
        skill_offered_id = int(request.form['skill_offered_id'])
        message          = request.form.get('message', '').strip()

        # Insert the exchange request
        cur.execute("""
            INSERT INTO Skill_Requests
                (sender_id, receiver_id, skill_offered_id, skill_wanted_id, message)
            VALUES (%s, %s, %s, %s, %s)
        """, (sender_id, receiver_id, skill_offered_id, skill_wanted_id, message))
        db.commit()
        flash('Exchange request sent!', 'success')
        cur.close()
        db.close()
        return redirect(url_for('browse'))

    # Fetch the receiver's name and the skill they're offering
    cur.execute("SELECT full_name FROM Users WHERE user_id = %s", (receiver_id,))
    receiver = cur.fetchone()

    cur.execute("SELECT skill_name FROM Skills WHERE skill_id = %s", (skill_wanted_id,))
    wanted_skill = cur.fetchone()

    # Fetch what the current (sender) user can offer
    cur.execute("""
        SELECT us.user_skill_id, s.skill_id, s.skill_name, us.proficiency
        FROM User_Skills us
        JOIN Skills s ON us.skill_id = s.skill_id
        WHERE us.user_id = %s
    """, (sender_id,))
    my_skills = cur.fetchall()

    cur.close()
    db.close()
    return render_template('send_request.html',
                           receiver=receiver,
                           wanted_skill=wanted_skill,
                           my_skills=my_skills,
                           receiver_id=receiver_id,
                           skill_wanted_id=skill_wanted_id)


# ==========================================================
# SECTION 5: MANAGE REQUESTS (Accept / Reject)
# ==========================================================

@app.route('/request/update/<int:request_id>/<action>', methods=['POST'])
@login_required
def update_request(request_id, action):
    """
    Update the status of an incoming exchange request.
    action must be 'accept' or 'reject'
    Only the receiver of the request can do this.
    """
    if action not in ('accept', 'reject'):
        flash('Invalid action.', 'danger')
        return redirect(url_for('dashboard'))

    new_status = 'Accepted' if action == 'accept' else 'Rejected'

    db  = get_db()
    cur = db.cursor()
    # Security: ensure the current user is the receiver
    cur.execute("""
        UPDATE Skill_Requests
        SET status = %s
        WHERE request_id = %s AND receiver_id = %s
    """, (new_status, request_id, session['user_id']))
    db.commit()
    cur.close()
    db.close()

    flash(f'Request {new_status.lower()}.', 'success')
    return redirect(url_for('dashboard'))


# ==========================================================
# SECTION 6: REVIEWS
# ==========================================================

@app.route('/review/<int:request_id>', methods=['GET', 'POST'])
@login_required
def leave_review(request_id):
    """
    GET  → Show review form
    POST → Insert into Reviews table
    Only participants of the accepted exchange can review.
    """
    user_id = session['user_id']
    db  = get_db()
    cur = db.cursor(dictionary=True)

    # Fetch the exchange request
    cur.execute("""
        SELECT sr.*, u1.full_name AS sender_name, u2.full_name AS receiver_name,
               s1.skill_name AS skill_offered, s2.skill_name AS skill_wanted
        FROM Skill_Requests sr
        JOIN Users  u1 ON sr.sender_id       = u1.user_id
        JOIN Users  u2 ON sr.receiver_id     = u2.user_id
        JOIN Skills s1 ON sr.skill_offered_id = s1.skill_id
        JOIN Skills s2 ON sr.skill_wanted_id  = s2.skill_id
        WHERE sr.request_id = %s AND sr.status = 'Accepted'
    """, (request_id,))
    exchange = cur.fetchone()

    if not exchange:
        flash('Exchange not found or not yet accepted.', 'warning')
        cur.close()
        db.close()
        return redirect(url_for('dashboard'))

    # Determine who is being reviewed
    if user_id == exchange['sender_id']:
        reviewee_id = exchange['receiver_id']
        reviewee_name = exchange['receiver_name']
    elif user_id == exchange['receiver_id']:
        reviewee_id = exchange['sender_id']
        reviewee_name = exchange['sender_name']
    else:
        flash('You are not part of this exchange.', 'danger')
        cur.close()
        db.close()
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        rating   = int(request.form['rating'])
        comments = request.form.get('comments', '').strip()

        cur.execute("""
            INSERT INTO Reviews (request_id, reviewer_id, reviewee_id, rating, comments)
            VALUES (%s, %s, %s, %s, %s)
        """, (request_id, user_id, reviewee_id, rating, comments))
        db.commit()
        flash('Review submitted! Thank you.', 'success')
        cur.close()
        db.close()
        return redirect(url_for('dashboard'))

    cur.close()
    db.close()
    return render_template('review.html',
                           exchange=exchange,
                           reviewee_name=reviewee_name,
                           request_id=request_id)


# ==========================================================
# SECTION 7: PUBLIC PROFILE
# ==========================================================

@app.route('/profile/<int:user_id>')
@login_required
def profile(user_id):
    """View any user's public profile with their skills and reviews."""
    db  = get_db()
    cur = db.cursor(dictionary=True)

    cur.execute("SELECT * FROM Users WHERE user_id = %s", (user_id,))
    user = cur.fetchone()

    if not user:
        flash('User not found.', 'warning')
        return redirect(url_for('browse'))

    cur.execute("""
        SELECT s.skill_name, s.category, us.proficiency, us.description
        FROM User_Skills us
        JOIN Skills s ON us.skill_id = s.skill_id
        WHERE us.user_id = %s
    """, (user_id,))
    skills = cur.fetchall()

    cur.execute("""
        SELECT r.rating, r.comments, r.created_at, u.full_name AS reviewer_name
        FROM Reviews r
        JOIN Users u ON r.reviewer_id = u.user_id
        WHERE r.reviewee_id = %s
        ORDER BY r.created_at DESC
    """, (user_id,))
    reviews = cur.fetchall()

    # Calculate average rating
    avg_rating = None
    if reviews:
        avg_rating = round(sum(r['rating'] for r in reviews) / len(reviews), 1)

    cur.close()
    db.close()
    return render_template('profile.html', user=user, skills=skills,
                           reviews=reviews, avg_rating=avg_rating)


# ==========================================================
# SECTION 8: MESSAGING SYSTEM
# ==========================================================

@app.route('/messages')
@login_required
def messages_inbox():
    """
    Inbox view — shows all conversations the current user is part of.
    A conversation exists only for Accepted skill exchanges.
    Each conversation shows the other user, the exchange context,
    and the latest message (if any) + unread count.
    """
    user_id = session['user_id']
    db  = get_db()
    cur = db.cursor(dictionary=True)

    # Fetch all accepted exchanges involving this user
    cur.execute("""
        SELECT
            sr.request_id,
            sr.sender_id,
            sr.receiver_id,
            sr.skill_offered_id,
            sr.skill_wanted_id,

            -- Other user details
            CASE WHEN sr.sender_id = %s THEN u_recv.user_id
                 ELSE u_send.user_id END  AS other_user_id,
            CASE WHEN sr.sender_id = %s THEN u_recv.full_name
                 ELSE u_send.full_name END AS other_user_name,

            -- Skills
            s1.skill_name AS skill_offered,
            s2.skill_name AS skill_wanted,

            -- Latest message preview
            (SELECT message_text FROM Messages m
             WHERE m.request_id = sr.request_id
             ORDER BY m.sent_at DESC LIMIT 1) AS last_message,

            (SELECT sent_at FROM Messages m
             WHERE m.request_id = sr.request_id
             ORDER BY m.sent_at DESC LIMIT 1) AS last_message_time,

            -- Unread count for THIS user
            (SELECT COUNT(*) FROM Messages m
             WHERE m.request_id = sr.request_id
               AND m.receiver_id = %s
               AND m.is_read = 0) AS unread_count

        FROM Skill_Requests sr
        JOIN Users u_send ON sr.sender_id   = u_send.user_id
        JOIN Users u_recv ON sr.receiver_id = u_recv.user_id
        JOIN Skills s1    ON sr.skill_offered_id = s1.skill_id
        JOIN Skills s2    ON sr.skill_wanted_id  = s2.skill_id
        WHERE sr.status = 'Accepted'
          AND (sr.sender_id = %s OR sr.receiver_id = %s)
        ORDER BY last_message_time DESC, sr.created_at DESC
    """, (user_id, user_id, user_id, user_id, user_id))
    conversations = cur.fetchall()

    # Total unread for navbar badge
    cur.execute("""
        SELECT COUNT(*) AS total
        FROM Messages
        WHERE receiver_id = %s AND is_read = 0
    """, (user_id,))
    total_unread = cur.fetchone()['total']

    cur.close()
    db.close()
    return render_template('messages_inbox.html',
                           conversations=conversations,
                           total_unread=total_unread)


@app.route('/messages/chat/<int:request_id>', methods=['GET', 'POST'])
@login_required
def chat(request_id):
    """
    Chat view for a specific accepted exchange.
    GET  → Load all messages in this conversation, mark received messages as read.
    POST → Send a new message (AJAX-friendly, also works as plain form submit).
    Only participants of the exchange can access this chat.
    """
    user_id = session['user_id']
    db  = get_db()
    cur = db.cursor(dictionary=True)

    # Verify this is an Accepted exchange and user is a participant
    cur.execute("""
        SELECT sr.*,
               u_send.full_name AS sender_name,
               u_recv.full_name AS receiver_name,
               s1.skill_name    AS skill_offered,
               s2.skill_name    AS skill_wanted
        FROM Skill_Requests sr
        JOIN Users  u_send ON sr.sender_id        = u_send.user_id
        JOIN Users  u_recv ON sr.receiver_id      = u_recv.user_id
        JOIN Skills s1     ON sr.skill_offered_id = s1.skill_id
        JOIN Skills s2     ON sr.skill_wanted_id  = s2.skill_id
        WHERE sr.request_id = %s AND sr.status = 'Accepted'
          AND (sr.sender_id = %s OR sr.receiver_id = %s)
    """, (request_id, user_id, user_id))
    exchange = cur.fetchone()

    if not exchange:
        flash('Chat not available. The exchange must be accepted first.', 'warning')
        cur.close()
        db.close()
        return redirect(url_for('messages_inbox'))

    # Determine the other participant
    if user_id == exchange['sender_id']:
        other_user_id   = exchange['receiver_id']
        other_user_name = exchange['receiver_name']
    else:
        other_user_id   = exchange['sender_id']
        other_user_name = exchange['sender_name']

    if request.method == 'POST':
        msg_text = request.form.get('message_text', '').strip()
        if msg_text:
            cur2 = db.cursor()
            cur2.execute("""
                INSERT INTO Messages (sender_id, receiver_id, request_id, message_text)
                VALUES (%s, %s, %s, %s)
            """, (user_id, other_user_id, request_id, msg_text))
            db.commit()
            cur2.close()
        cur.close()
        db.close()
        return redirect(url_for('chat', request_id=request_id))

    # Mark all messages FROM the other user as read
    cur2 = db.cursor()
    cur2.execute("""
        UPDATE Messages
        SET is_read = 1
        WHERE request_id = %s AND receiver_id = %s AND is_read = 0
    """, (request_id, user_id))
    db.commit()
    cur2.close()

    # Fetch all messages in this conversation
    cur.execute("""
        SELECT m.*, u.full_name AS sender_name
        FROM Messages m
        JOIN Users u ON m.sender_id = u.user_id
        WHERE m.request_id = %s
        ORDER BY m.sent_at ASC
    """, (request_id,))
    chat_messages = cur.fetchall()

    cur.close()
    db.close()
    return render_template('chat.html',
                           exchange=exchange,
                           chat_messages=chat_messages,
                           other_user_id=other_user_id,
                           other_user_name=other_user_name,
                           request_id=request_id)


@app.route('/messages/unread_count')
@login_required
def unread_count():
    """Returns unread message count as JSON (for optional polling/AJAX)."""
    from flask import jsonify
    user_id = session['user_id']
    db  = get_db()
    cur = db.cursor(dictionary=True)
    cur.execute("SELECT COUNT(*) AS cnt FROM Messages WHERE receiver_id = %s AND is_read = 0", (user_id,))
    count = cur.fetchone()['cnt']
    cur.close()
    db.close()
    return jsonify({'unread': count})


# ==========================================================
# Run the App
# ==========================================================
if __name__ == '__main__':
    app.run(debug=True)   # debug=True auto-reloads on code changes
