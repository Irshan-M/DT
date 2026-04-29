"""
Refound - Campus Lost & Found Application
Flask Backend Application
"""

import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
import hashlib
import json

app = Flask(__name__)
app.secret_key = 'refound-secret-key-2024-campus-lost-found'

# Database configuration
DB_PATH = os.path.join(os.path.dirname(__file__), 'database.db')
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max

# Ensure upload folder exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def get_db():
    """Get database connection"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def init_db():
    """Initialize database with tables if not exists"""
    conn = get_db()
    c = conn.cursor()
    
    # Users table
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        name TEXT NOT NULL,
        role TEXT DEFAULT 'user',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Items table
    c.execute('''CREATE TABLE IF NOT EXISTS items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        description TEXT NOT NULL,
        status TEXT NOT NULL,
        category TEXT,
        additional_info TEXT,
        image TEXT,
        x_coord REAL,
        y_coord REAL,
        image_embedding TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')
    
    # Messages table
    c.execute('''CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sender_id INTEGER NOT NULL,
        receiver_id INTEGER NOT NULL,
        item_id INTEGER NOT NULL,
        message TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        is_read INTEGER DEFAULT 0,
        FOREIGN KEY (sender_id) REFERENCES users(id),
        FOREIGN KEY (receiver_id) REFERENCES users(id),
        FOREIGN KEY (item_id) REFERENCES items(id)
    )''')
    
    # Quiz questions table
    c.execute('''CREATE TABLE IF NOT EXISTS quiz_questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        item_id INTEGER NOT NULL,
        question TEXT NOT NULL,
        answer TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (item_id) REFERENCES items(id)
    )''')
    
    # Quiz attempts table
    c.execute('''CREATE TABLE IF NOT EXISTS quiz_attempts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        item_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        score INTEGER NOT NULL,
        passed INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (item_id) REFERENCES items(id),
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')
    
    conn.commit()
    conn.close()


# Initialize database on startup
init_db()


# ==================== ROUTES ====================

@app.route('/')
def index():
    """Landing page"""
    if session.get('username'):
        return redirect(url_for('dashboard'))
    return render_template('landing/index.html')


@app.route('/landing')
def landing():
    """Landing page alternative"""
    return render_template('landing/index.html')


# ==================== AUTH ROUTES ====================

@app.route('/register', methods=['GET', 'POST'])
def register():
    """User registration"""
    error = None
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        name = request.form.get('name', '').strip()
        username = request.form.get('username', '').strip()
        
        # Use username if provided, otherwise use name
        display_name = username if username else name
        
        if not email or not password or not display_name:
            error = 'All fields are required'
        elif len(password) < 6:
            error = 'Password must be at least 6 characters'
        else:
            conn = get_db()
            c = conn.cursor()
            
            try:
                # Check if email exists
                c.execute('SELECT id FROM users WHERE email = ?', (email,))
                if c.fetchone():
                    error = 'Email already registered'
                else:
                    # Create new user
                    hashed_pw = generate_password_hash(password)
                    c.execute('INSERT INTO users (email, password, name) VALUES (?, ?, ?)',
                              (email, hashed_pw, display_name))
                    conn.commit()
                    flash('Registration successful! Please sign in.', 'success')
                    return redirect(url_for('login'))
            except Exception as e:
                error = f'Registration failed: {str(e)}'
            finally:
                conn.close()
    
    return render_template('auth/register.html', error=error)


@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login"""
    error = None
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        
        if not email or not password:
            error = 'Email and password are required'
        else:
            conn = get_db()
            c = conn.cursor()
            
            c.execute('SELECT id, email, password, name, role FROM users WHERE email = ?', (email,))
            user = c.fetchone()
            conn.close()
            
            if user and check_password_hash(user['password'], password):
                session['user_id'] = user['id']
                session['email'] = user['email']
                session['name'] = user['name']
                session['username'] = user['name']
                session['role'] = user['role']
                return redirect(url_for('dashboard'))
            else:
                error = 'Invalid email or password'
    
    return render_template('auth/login.html', error=error)


@app.route('/logout')
def logout():
    """User logout"""
    session.clear()
    return redirect(url_for('landing'))


# ==================== MAIN ROUTES ====================

@app.route('/explore')
def explore():
    """Explore all items"""
    if not session.get('user_id'):
        return redirect(url_for('login'))
    
    conn = get_db()
    c = conn.cursor()
    
    # Get all items with user info
    c.execute('''SELECT i.*, u.name as user_name 
                 FROM items i 
                 JOIN users u ON i.user_id = u.id 
                 ORDER BY i.created_at DESC''')
    items = c.fetchall()
    conn.close()
    
    return render_template('explore.html', items=items)


@app.route('/dashboard')
def dashboard():
    """User dashboard - My Items"""
    if not session.get('user_id'):
        return redirect(url_for('login'))
    
    conn = get_db()
    c = conn.cursor()
    
    # Get user's items
    c.execute('''SELECT * FROM items WHERE user_id = ? ORDER BY created_at DESC''', 
              (session['user_id'],))
    items = c.fetchall()
    
    # Get unread message count
    c.execute('SELECT COUNT(*) as count FROM messages WHERE receiver_id = ? AND is_read = 0',
              (session['user_id'],))
    msg_count = c.fetchone()['count']
    conn.close()
    
    return render_template('dashboard/dashboard.html', items=items, msg_count=msg_count)


@app.route('/post', methods=['GET', 'POST'])
def post_item():
    """Post new item (lost or found)"""
    if not session.get('user_id'):
        return redirect(url_for('login'))
    
    error = None
    success = None
    
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        status = request.form.get('status', 'Lost')
        category = request.form.get('category', '')
        additional_info = request.form.get('additional_info', '').strip()
        x_coord = request.form.get('x')
        y_coord = request.form.get('y')
        
        if not title or not description:
            error = 'Title and description are required'
        else:
            # Handle file upload
            image_filename = None
            if 'image' in request.files:
                file = request.files['image']
                if file and file.filename and allowed_file(file.filename):
                    filename = secure_filename(file.filename)
                    # Add timestamp to make filename unique
                    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                    image_filename = f"{timestamp}_{filename}"
                    file.save(os.path.join(app.config['UPLOAD_FOLDER'], image_filename))
            
            # Save to database
            conn = get_db()
            c = conn.cursor()
            
            try:
                c.execute('''INSERT INTO items 
                             (user_id, title, description, status, category, additional_info, image, x_coord, y_coord) 
                             VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                          (session['user_id'], title, description, status, category, 
                           additional_info, image_filename, x_coord, y_coord))
                conn.commit()
                flash('Item posted successfully!', 'success')
                return redirect(url_for('dashboard'))
            except Exception as e:
                error = f'Failed to post item: {str(e)}'
            finally:
                conn.close()
    
    return render_template('items/post_item.html', error=error, success=success)


@app.route('/items/edit_item/<int:item_id>', methods=['GET', 'POST'])
def edit_item(item_id):
    """Edit existing item"""
    if not session.get('user_id'):
        return redirect(url_for('login'))
    
    conn = get_db()
    c = conn.cursor()
    
    # Get item
    c.execute('SELECT * FROM items WHERE id = ? AND user_id = ?', (item_id, session['user_id']))
    item = c.fetchone()
    
    if not item:
        conn.close()
        flash('Item not found or access denied', 'error')
        return redirect(url_for('dashboard'))
    
    error = None
    
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        status = request.form.get('status', 'Lost')
        category = request.form.get('category', '')
        additional_info = request.form.get('additional_info', '').strip()
        
        if not title or not description:
            error = 'Title and description are required'
        else:
            try:
                c.execute('''UPDATE items 
                             SET title = ?, description = ?, status = ?, category = ?, 
                                 additional_info = ?, updated_at = CURRENT_TIMESTAMP 
                             WHERE id = ? AND user_id = ?''',
                          (title, description, status, category, additional_info, item_id, session['user_id']))
                conn.commit()
                flash('Item updated successfully!', 'success')
                return redirect(url_for('dashboard'))
            except Exception as e:
                error = f'Failed to update item: {str(e)}'
    
    conn.close()
    return render_template('items/edit_item.html', item=item, error=error)


@app.route('/delete_item/<int:item_id>', methods=['POST'])
def delete_item(item_id):
    """Delete item"""
    if not session.get('user_id'):
        return redirect(url_for('login'))
    
    conn = get_db()
    c = conn.cursor()
    
    # Delete item if owned by user
    c.execute('DELETE FROM items WHERE id = ? AND user_id = ?', (item_id, session['user_id']))
    conn.commit()
    conn.close()
    
    flash('Item deleted', 'success')
    return redirect(url_for('dashboard'))


@app.route('/update_status/<int:item_id>', methods=['POST'])
def update_status(item_id):
    """Update item status"""
    if not session.get('user_id'):
        return redirect(url_for('login'))
    
    new_status = request.form.get('status', 'Lost')
    
    conn = get_db()
    c = conn.cursor()
    
    c.execute('UPDATE items SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ? AND user_id = ?',
              (new_status, item_id, session['user_id']))
    conn.commit()
    conn.close()
    
    flash(f'Status updated to {new_status}', 'success')
    return redirect(url_for('dashboard'))


# ==================== MATCHING ROUTES ====================

@app.route('/smart_search/<int:item_id>')
def smart_search(item_id):
    """Find matches for an item"""
    if not session.get('user_id'):
        return redirect(url_for('login'))
    
    conn = get_db()
    c = conn.cursor()
    
    # Get the item
    c.execute('SELECT * FROM items WHERE id = ?', (item_id,))
    item = c.fetchone()
    
    if not item:
        conn.close()
        flash('Item not found', 'error')
        return redirect(url_for('dashboard'))
    
    # Get opposite status items (Lost -> Found, Found -> Lost)
    opposite_status = 'Found' if item['status'] == 'Lost' else 'Lost'
    
    c.execute('''SELECT * FROM items 
                 WHERE status = ? AND category = ? AND user_id != ? 
                 ORDER BY created_at DESC''',
              (opposite_status, item['category'], session['user_id']))
    potential_matches = c.fetchall()
    
    # Simple matching based on title/description similarity
    matches = []
    item_text = (item['title'] + ' ' + item['description']).lower()
    
    for match in potential_matches:
        match_text = (match['title'] + ' ' + match['description']).lower()
        
        # Simple word overlap scoring
        item_words = set(item_text.split())
        match_words = set(match_text.split())
        common_words = item_words.intersection(match_words)
        
        if len(common_words) > 0:
            score = len(common_words) / max(len(item_words), len(match_words))
            if score > 0.1:  # Threshold
                matches.append({
                    'item': match,
                    'score': int(score * 100),
                    'reason': f"Matched on: {', '.join(list(common_words)[:3])}"
                })
    
    # Sort by score
    matches.sort(key=lambda x: x['score'], reverse=True)
    
    conn.close()
    
    return render_template('match_results.html', original_item=item, matches=matches)


# ==================== QUIZ/VERIFICATION ROUTES ====================

@app.route('/attempt/<int:item_id>')
def attempt_quiz(item_id):
    """Attempt to verify ownership through quiz"""
    if not session.get('user_id'):
        return redirect(url_for('login'))
    
    conn = get_db()
    c = conn.cursor()
    
    # Get item
    c.execute('SELECT * FROM items WHERE id = ?', (item_id,))
    item = c.fetchone()
    
    if not item:
        conn.close()
        flash('Item not found', 'error')
        return redirect(url_for('dashboard'))
    
    # Get quiz questions for this item
    c.execute('SELECT * FROM quiz_questions WHERE item_id = ?', (item_id,))
    questions = c.fetchall()
    
    conn.close()
    
    if not questions:
        flash('No verification questions available for this item', 'error')
        return redirect(url_for('dashboard'))
    
    return render_template('attempt_quiz.html', item=item, questions=questions)


@app.route('/quiz/<int:item_id>', methods=['GET', 'POST'])
def quiz(item_id):
    """Quiz page for item verification"""
    if not session.get('user_id'):
        return redirect(url_for('login'))
    
    conn = get_db()
    c = conn.cursor()
    
    c.execute('SELECT * FROM items WHERE id = ?', (item_id,))
    item = c.fetchone()
    
    if not item:
        conn.close()
        return redirect(url_for('dashboard'))
    
    c.execute('SELECT * FROM quiz_questions WHERE item_id = ?', (item_id,))
    questions = c.fetchall()
    
    if request.method == 'POST':
        score = 0
        total = len(questions)
        
        for i, q in enumerate(questions):
            answer = request.form.get(f'answer_{i}', '').strip().lower()
            correct = q['answer'].strip().lower()
            
            if answer == correct:
                score += 1
        
        passed = score >= total // 2 + 1  # Need majority to pass
        
        # Record attempt
        c.execute('INSERT INTO quiz_attempts (item_id, user_id, score, passed) VALUES (?, ?, ?, ?)',
                  (item_id, session['user_id'], score, passed))
        conn.commit()
        conn.close()
        
        return render_template('quiz_result.html', item=item, score=score, total=total, passed=passed)
    
    conn.close()
    return render_template('quiz.html', item=item, questions=questions)


# ==================== MESSAGING ROUTES ====================

@app.route('/inbox')
def inbox():
    """User inbox - messages received"""
    if not session.get('user_id'):
        return redirect(url_for('login'))
    
    conn = get_db()
    c = conn.cursor()
    
    # Get received messages
    c.execute('''SELECT m.*, u.name as sender_name, i.title as item_title
                 FROM messages m
                 JOIN users u ON m.sender_id = u.id
                 JOIN items i ON m.item_id = i.id
                 WHERE m.receiver_id = ?
                 ORDER BY m.created_at DESC''', (session['user_id'],))
    messages = c.fetchall()
    
    # Mark as read
    c.execute('UPDATE messages SET is_read = 1 WHERE receiver_id = ?', (session['user_id'],))
    conn.commit()
    conn.close()
    
    return render_template('inbox.html', messages=messages)


@app.route('/chat/<int:item_id>/<int:user_id>')
def chat(item_id, user_id):
    """Chat with another user about an item"""
    if not session.get('user_id'):
        return redirect(url_for('login'))
    
    conn = get_db()
    c = conn.cursor()
    
    # Get item
    c.execute('SELECT * FROM items WHERE id = ?', (item_id,))
    item = c.fetchone()
    
    # Get other user
    c.execute('SELECT id, name, email FROM users WHERE id = ?', (user_id,))
    other_user = c.fetchone()
    
    # Get messages between users for this item
    c.execute('''SELECT m.*, u.name as sender_name
                 FROM messages m
                 JOIN users u ON m.sender_id = u.id
                 WHERE ((m.sender_id = ? AND m.receiver_id = ?) OR (m.sender_id = ? AND m.receiver_id = ?))
                 AND m.item_id = ?
                 ORDER BY m.created_at ASC''',
              (session['user_id'], user_id, user_id, session['user_id'], item_id))
    messages = c.fetchall()
    
    conn.close()
    
    return render_template('chat.html', item=item, other_user=other_user, messages=messages)


@app.route('/send_message/<int:item_id>/<int:receiver_id>', methods=['POST'])
def send_message(item_id, receiver_id):
    """Send a message to another user"""
    if not session.get('user_id'):
        return redirect(url_for('login'))
    
    message = request.form.get('message', '').strip()
    
    if message:
        conn = get_db()
        c = conn.cursor()
        
        c.execute('INSERT INTO messages (sender_id, receiver_id, item_id, message) VALUES (?, ?, ?, ?)',
                  (session['user_id'], receiver_id, item_id, message))
        conn.commit()
        conn.close()
        
        flash('Message sent!', 'success')
    
    return redirect(url_for('chat', item_id=item_id, user_id=receiver_id))


# ==================== ADMIN ROUTES ====================

@app.route('/admin')
def admin_dashboard():
    """Admin dashboard"""
    if not session.get('user_id') or session.get('role') != 'admin':
        flash('Access denied', 'error')
        return redirect(url_for('dashboard'))
    
    conn = get_db()
    c = conn.cursor()
    
    # Get stats
    c.execute('SELECT COUNT(*) as count FROM users')
    user_count = c.fetchone()['count']
    
    c.execute('SELECT COUNT(*) as count FROM items')
    item_count = c.fetchone()['count']
    
    c.execute('SELECT COUNT(*) as count FROM messages')
    message_count = c.fetchone()['count']
    
    # Get recent items
    c.execute('SELECT i.*, u.name as user_name FROM items i JOIN users u ON i.user_id = u.id ORDER BY i.created_at DESC LIMIT 10')
    recent_items = c.fetchall()
    
    conn.close()
    
    return render_template('admin/dashboard.html', 
                           user_count=user_count, 
                           item_count=item_count,
                           message_count=message_count,
                           recent_items=recent_items)


@app.route('/admin/users')
def admin_users():
    """Admin - manage users"""
    if not session.get('user_id') or session.get('role') != 'admin':
        return redirect(url_for('dashboard'))
    
    conn = get_db()
    c = conn.cursor()
    
    c.execute('SELECT * FROM users ORDER BY created_at DESC')
    users = c.fetchall()
    
    conn.close()
    
    return render_template('admin/users.html', users=users)


@app.route('/admin/items')
def admin_items():
    """Admin - manage items"""
    if not session.get('user_id') or session.get('role') != 'admin':
        return redirect(url_for('dashboard'))
    
    conn = get_db()
    c = conn.cursor()
    
    c.execute('SELECT i.*, u.name as user_name FROM items i JOIN users u ON i.user_id = u.id ORDER BY i.created_at DESC')
    items = c.fetchall()
    
    conn.close()
    
    return render_template('admin/items.html', items=items)


# ==================== API ROUTES ====================

@app.route('/api/items')
def api_items():
    """API - get all items"""
    conn = get_db()
    c = conn.cursor()
    
    c.execute('SELECT i.*, u.name as user_name FROM items i JOIN users u ON i.user_id = u.id ORDER BY i.created_at DESC')
    items = c.fetchall()
    
    result = []
    for item in items:
        result.append({
            'id': item['id'],
            'title': item['title'],
            'description': item['description'],
            'status': item['status'],
            'category': item['category'],
            'image': item['image'],
            'user_name': item['user_name'],
            'created_at': item['created_at']
        })
    
    conn.close()
    return jsonify(result)


@app.route('/api/search')
def api_search():
    """API - search items"""
    query = request.args.get('q', '').strip()
    
    if not query:
        return jsonify([])
    
    conn = get_db()
    c = conn.cursor()
    
    c.execute('''SELECT i.*, u.name as user_name 
                 FROM items i 
                 JOIN users u ON i.user_id = u.id 
                 WHERE i.title LIKE ? OR i.description LIKE ?
                 ORDER BY i.created_at DESC
                 LIMIT 20''', (f'%{query}%', f'%{query}%'))
    items = c.fetchall()
    
    result = []
    for item in items:
        result.append({
            'id': item['id'],
            'title': item['title'],
            'description': item['description'],
            'status': item['status'],
            'category': item['category'],
            'image': item['image'],
            'user_name': item['user_name']
        })
    
    conn.close()
    return jsonify(result)


# ==================== STATIC FILES ====================

@app.route('/static/uploads/')
def uploaded_files():
    """Serve uploaded files"""
    return send_from_directory(app.config['UPLOAD_FOLDER'], '')


# ==================== ERROR HANDLERS ====================

@app.errorhandler(404)
def not_found(e):
    """404 error page"""
    return render_template('base.html', error='Page not found'), 404


@app.errorhandler(500)
def server_error(e):
    """500 error page"""
    return render_template('base.html', error='Server error'), 500


# ==================== CONTEXT PROCESSORS ====================

@app.context_processor
def inject_user():
    """Inject user info into all templates"""
    msg_count = 0
    if session.get('user_id'):
        conn = get_db()
        c = conn.cursor()
        c.execute('SELECT COUNT(*) as count FROM messages WHERE receiver_id = ? AND is_read = 0',
                  (session['user_id'],))
        msg_count = c.fetchone()['count']
        conn.close()
    
    return dict(msg_count=msg_count)


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)