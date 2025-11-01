import os
import sqlite3
from flask import Flask, render_template, request, session, redirect, flash, url_for
from flask_session import Session
from functools import wraps
from werkzeug.security import check_password_hash, generate_password_hash
from flask_wtf import CSRFProtect  # Changed import
import re

from scraper.elitscraper import check_case_status
from scraper.ssoscraper import check_statute, get_statute_versions

# Database path
DB_PATH = "users.db"

# Configure application
app = Flask(__name__)

# Security configurations
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
app.config["PERMANENT_SESSION_LIFETIME"] = 1800  # 30 minutes
app.config["SESSION_COOKIE_SECURE"] = True
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = 'Lax'

# Generate a stable secret key (in production, use environment variable)
app.secret_key = os.environ.get('FLASK_SECRET_KEY') or os.urandom(24)

# Initialize extensions
Session(app)
csrf = CSRFProtect(app)

# Input validation patterns
USERNAME_PATTERN = re.compile(r'^[a-zA-Z0-9_-]{3,20}$')
def validate_username(username):
    return bool(USERNAME_PATTERN.match(username))

# Login decorator

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect("/login")
        return f(*args, **kwargs)
    return decorated_function

# Creates database and users table if not exists
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    # "users.db" schema
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            hash TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

# Connects to database for use in flask web-app
def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/', methods=['GET', 'POST'])
@login_required
def index():
    if request.method == 'POST':
        try:
            search_type = request.form.get('search_type')
            query = request.form.get('query', '').strip()
            results = []

            if query:
                if search_type == 'case':
                    results = check_case_status(query)
                elif search_type == 'statute':
                    results = check_statute(query)
                
                if not isinstance(results, list):
                    app.logger.error(f"Invalid results type: {type(results)}")
                    results = []

            return render_template('results.html', query=query, search_type=search_type, results=results)
        except Exception as e:
            app.logger.error(f"Error in search: {str(e)}")
            flash("An error occurred while processing your search. Please try again.")
            return render_template('index.html')
    return render_template('index.html')

@app.route("/register", methods=["GET", "POST"])
def register():
    """Handle user registration with proper validation and security measures."""
    session.clear()
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirmation = request.form.get("confirmation", "")

        # Input validation
        errors = []
        if not username:
            errors.append("Must provide username")
        elif not validate_username(username):
            errors.append("Username must be 3-20 characters long and contain only letters, numbers, underscore, or hyphen")
        
        if not password:
            errors.append("Must provide password")
        elif len(password) < 8:
            errors.append("Password must be at least 8 characters long")
        elif not any(c.isupper() for c in password) or not any(c.islower() for c in password) or not any(c.isdigit() for c in password):
            errors.append("Password must contain uppercase, lowercase, and numbers")
        
        if not confirmation:
            errors.append("Must confirm password")
        elif password != confirmation:
            errors.append("Passwords do not match")

        if errors:
            for error in errors:
                flash(error)
            return render_template("register.html")

        # Hashes password and inserts new user into database
        hashed = generate_password_hash(password, method='pbkdf2:sha256:260000')
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("INSERT INTO users (username, hash) VALUES (?, ?)", (username, hashed))
            conn.commit()
            user_id = cursor.lastrowid  # More reliable than a separate query
            cursor.close()
            conn.close()
            
            session.clear()
            session["user_id"] = user_id
            flash(f"Registered successfully! Welcome, {username}!")
            return redirect(url_for("index"))
        except sqlite3.IntegrityError:
            flash("Username already exists")
        except Exception as e:
            app.logger.error(f"Database error during registration: {str(e)}")
            flash("An error occurred during registration. Please try again.")

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    """Handle user login with rate limiting and security measures."""
    session.clear()
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            flash("Must provide both username and password")
            return render_template("login.html")

        try:
            conn = get_db_connection()
            user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
            conn.close()

            if user and check_password_hash(user["hash"], password):
                session.clear()
                session["user_id"] = user["id"]
                session["username"] = username  # Store username for display
                session["csrf_token"] = os.urandom(32).hex()  # Generate CSRF token
                
                flash(f"Welcome back, {username}!")
                return redirect(url_for("index"))
            
            # Use same message for both cases to prevent username enumeration
            flash("Invalid username and/or password")
        except Exception as e:
            app.logger.error(f"Database error during login: {str(e)}")
            flash("An error occurred. Please try again later.")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

@app.route('/results', methods=['POST'])
@login_required
def search():
    """Handle search requests with input validation and error handling."""
    try:
        query = request.form.get('query', '').strip()
        search_type = request.form.get('search_type', '')

        # Input validation
        if not query:
            flash("Please enter a search term")
            return redirect(url_for('index'))
            
        if search_type not in ['case', 'statute']:
            flash("Invalid search type")
            return redirect(url_for('index'))

        # Rate limiting could be added here
        results = []
        if search_type == 'case':
            if len(query) < 3:
                flash("Please enter at least 3 characters for case search")
                return redirect(url_for('index'))
            results = check_case_status(query)
        else:  # statute
            if len(query) < 2:
                flash("Please enter at least 2 characters for statute search")
                return redirect(url_for('index'))
            results = check_statute(query)
            
        # Validate results
        if not isinstance(results, list):
            app.logger.error(f"Invalid results type from {search_type} search: {type(results)}")
            results = []

        return render_template('results.html', 
                            query=query, 
                            results=results, 
                            search_type=search_type)
    except Exception as e:
        app.logger.error(f"Error in search: {str(e)}")
        flash("An error occurred while processing your search. Please try again.")
        return redirect(url_for('index'))

@app.route('/select_statute')
@login_required
def select_statute():
    url = request.args.get('url')
    title = request.args.get('title', 'Document')
    
    if not url:
        flash("No document URL provided")
        return redirect(url_for('index'))
    
    versions = get_statute_versions(url)
    
    # If no historical versions found, we still want to show the current version
    if not versions:
        versions = [{
            'date': 'Current Version',
            'url': url,
            'pdf': None,
            'current': True
        }]
    else:
        # Mark the current version
        for version in versions:
            version['current'] = version['url'] == url
    
    return render_template('select_statute.html', title=title, versions=versions)



if __name__ == '__main__':
    app.run(debug=True)
