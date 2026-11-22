import os
import sqlite3
from datetime import datetime
from functools import wraps
from flask import (
    Flask, render_template, request, redirect, url_for, flash, session, g, jsonify
)
from werkzeug.security import generate_password_hash, check_password_hash

def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get('SECRET_KEY', 'personal-diary-secret-key-dev'),
        DATABASE=os.path.join(app.instance_path, 'diary.sqlite'),
    )

    if test_config:
        app.config.update(test_config)

    # Ensure instance folder exists
    try:
        os.makedirs(app.instance_path, exist_ok=True)
    except OSError:
        pass

    def get_db():
        if 'db' not in g:
            g.db = sqlite3.connect(
                app.config['DATABASE'],
                detect_types=sqlite3.PARSE_DECLTYPES
            )
            g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA foreign_keys = ON;")
        return g.db

    @app.teardown_appcontext
    def close_db(e=None):
        db = g.pop('db', None)
        if db is not None:
            db.close()

    def init_db():
        db = get_db()
        db.executescript('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                mood TEXT DEFAULT 'Normal',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            );
        ''')
        db.commit()

    with app.app_context():
        init_db()

    # Login required decorator
    def login_required(view):
        @wraps(view)
        def wrapped_view(**kwargs):
            if session.get('user_id') is None:
                flash('Please log in to access this page.', 'warning')
                return redirect(url_for('login'))
            return view(**kwargs)
        return wrapped_view

    # User loader in template context
    @app.before_request
    def load_logged_in_user():
        user_id = session.get('user_id')
        if user_id is None:
            g.user = None
        else:
            db = get_db()
            g.user = db.execute(
                'SELECT id, username FROM users WHERE id = ?', (user_id,)
            ).fetchone()

    # ------------------ ROUTES ------------------ #

    @app.route('/health')
    def health():
        """Health check endpoint for Docker & Monitoring."""
        return jsonify({
            'status': 'healthy',
            'timestamp': datetime.utcnow().isoformat(),
            'service': 'Personal Diary Management System'
        }), 200

    @app.route('/')
    def index():
        if g.user:
            return redirect(url_for('entries'))
        return redirect(url_for('login'))

    @app.route('/register', methods=['GET', 'POST'])
    def register():
        if g.user:
            return redirect(url_for('entries'))

        if request.method == 'POST':
            username = request.form.get('username', '').strip()
            password = request.form.get('password', '').strip()
            confirm_password = request.form.get('confirm_password', '').strip()

            error = None
            if not username:
                error = 'Username is required.'
            elif len(username) < 3:
                error = 'Username must be at least 3 characters.'
            elif not password:
                error = 'Password is required.'
            elif len(password) < 6:
                error = 'Password must be at least 6 characters.'
            elif password != confirm_password:
                error = 'Passwords do not match.'

            if error is None:
                db = get_db()
                try:
                    db.execute(
                        'INSERT INTO users (username, password_hash) VALUES (?, ?)',
                        (username, generate_password_hash(password))
                    )
                    db.commit()
                    flash('Registration successful! Please log in.', 'success')
                    return redirect(url_for('login'))
                except sqlite3.IntegrityError:
                    error = f"User '{username}' is already registered."

            flash(error, 'danger')

        return render_template('register.html')

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if g.user:
            return redirect(url_for('entries'))

        if request.method == 'POST':
            username = request.form.get('username', '').strip()
            password = request.form.get('password', '').strip()

            db = get_db()
            error = None
            user = db.execute(
                'SELECT * FROM users WHERE username = ?', (username,)
            ).fetchone()

            if user is None or not check_password_hash(user['password_hash'], password):
                error = 'Invalid username or password.'

            if error is None:
                session.clear()
                session['user_id'] = user['id']
                session['username'] = user['username']
                flash(f"Welcome back, {user['username']}!", 'success')
                return redirect(url_for('entries'))

            flash(error, 'danger')

        return render_template('login.html')

    @app.route('/logout')
    def logout():
        session.clear()
        flash('You have been logged out successfully.', 'info')
        return redirect(url_for('login'))

    # ------------------ CRUD DIARY ENTRIES ------------------ #

    @app.route('/entries')
    @login_required
    def entries():
        search_query = request.args.get('search', '').strip()
        mood_filter = request.args.get('mood', '').strip()

        db = get_db()
        sql = 'SELECT * FROM entries WHERE user_id = ?'
        params = [g.user['id']]

        if search_query:
            sql += ' AND (title LIKE ? OR content LIKE ?)'
            params.extend([f'%{search_query}%', f'%{search_query}%'])

        if mood_filter:
            sql += ' AND mood = ?'
            params.append(mood_filter)

        sql += ' ORDER BY created_at DESC'
        user_entries = db.execute(sql, params).fetchall()

        return render_template(
            'index.html',
            entries=user_entries,
            search_query=search_query,
            mood_filter=mood_filter
        )

    @app.route('/entries/new', methods=['GET', 'POST'])
    @login_required
    def create_entry():
        if request.method == 'POST':
            title = request.form.get('title', '').strip()
            content = request.form.get('content', '').strip()
            mood = request.form.get('mood', 'Normal').strip()

            error = None
            if not title:
                error = 'Title is required.'
            elif not content:
                error = 'Content is required.'

            if error is None:
                db = get_db()
                db.execute(
                    'INSERT INTO entries (user_id, title, content, mood) VALUES (?, ?, ?, ?)',
                    (g.user['id'], title, content, mood)
                )
                db.commit()
                flash('Diary entry created successfully!', 'success')
                return redirect(url_for('entries'))

            flash(error, 'danger')

        return render_template('create.html')

    @app.route('/entries/<int:entry_id>')
    @login_required
    def view_entry(entry_id):
        db = get_db()
        entry = db.execute(
            'SELECT * FROM entries WHERE id = ? AND user_id = ?',
            (entry_id, g.user['id'])
        ).fetchone()

        if entry is None:
            flash('Diary entry not found or unauthorized.', 'danger')
            return redirect(url_for('entries'))

        return render_template('view.html', entry=entry)

    @app.route('/entries/<int:entry_id>/edit', methods=['GET', 'POST'])
    @login_required
    def edit_entry(entry_id):
        db = get_db()
        entry = db.execute(
            'SELECT * FROM entries WHERE id = ? AND user_id = ?',
            (entry_id, g.user['id'])
        ).fetchone()

        if entry is None:
            flash('Diary entry not found or unauthorized.', 'danger')
            return redirect(url_for('entries'))

        if request.method == 'POST':
            title = request.form.get('title', '').strip()
            content = request.form.get('content', '').strip()
            mood = request.form.get('mood', 'Normal').strip()

            error = None
            if not title:
                error = 'Title is required.'
            elif not content:
                error = 'Content is required.'

            if error is None:
                now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                db.execute(
                    'UPDATE entries SET title = ?, content = ?, mood = ?, updated_at = ? WHERE id = ? AND user_id = ?',
                    (title, content, mood, now, entry_id, g.user['id'])
                )
                db.commit()
                flash('Diary entry updated successfully!', 'success')
                return redirect(url_for('view_entry', entry_id=entry_id))

            flash(error, 'danger')

        return render_template('edit.html', entry=entry)

    @app.route('/entries/<int:entry_id>/delete', methods=['POST'])
    @login_required
    def delete_entry(entry_id):
        db = get_db()
        entry = db.execute(
            'SELECT * FROM entries WHERE id = ? AND user_id = ?',
            (entry_id, g.user['id'])
        ).fetchone()

        if entry is None:
            flash('Diary entry not found or unauthorized.', 'danger')
        else:
            db.execute('DELETE FROM entries WHERE id = ? AND user_id = ?', (entry_id, g.user['id']))
            db.commit()
            flash('Diary entry deleted successfully.', 'success')

        return redirect(url_for('entries'))

    return app

app = create_app()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
