"""
Visitor & Interaction API for Resume Site
Migrated from Google Cloud Functions to Flask + SQLite
Simple, self-hosted version for local/NAS deployment
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime
import json
import os
import sqlite3

app = Flask(__name__)
CORS(app)

# Database configuration
DB_PATH = os.getenv("DB_PATH", "/data/resume.db")

def get_db():
    """Get database connection"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database tables"""
    conn = get_db()
    c = conn.cursor()

    # Counters table for site/blog/pdf views
    c.execute('''
        CREATE TABLE IF NOT EXISTS counters (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            count INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Interactions table for likes, reactions, etc.
    c.execute('''
        CREATE TABLE IF NOT EXISTS interactions (
            id INTEGER PRIMARY KEY,
            post_id TEXT NOT NULL,
            reaction_type TEXT NOT NULL,
            count INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(post_id, reaction_type)
        )
    ''')

    conn.commit()
    conn.close()

def get_count(counter_name):
    """Get current count for a counter"""
    conn = get_db()
    c = conn.cursor()

    c.execute('SELECT count FROM counters WHERE name = ?', (counter_name,))
    result = c.fetchone()
    conn.close()

    if result:
        return result[0]
    return 0

def increment_count(counter_name):
    """Increment a counter and return new value"""
    conn = get_db()
    c = conn.cursor()

    c.execute('SELECT count FROM counters WHERE name = ?', (counter_name,))
    result = c.fetchone()

    if result:
        new_count = result[0] + 1
        c.execute(
            'UPDATE counters SET count = ?, updated_at = CURRENT_TIMESTAMP WHERE name = ?',
            (new_count, counter_name)
        )
    else:
        new_count = 1
        c.execute(
            'INSERT INTO counters (name, count) VALUES (?, ?)',
            (counter_name, new_count)
        )

    conn.commit()
    conn.close()
    return new_count

def get_all_interactions():
    """Get all interaction counts"""
    conn = get_db()
    c = conn.cursor()

    c.execute('SELECT post_id, reaction_type, count FROM interactions')
    results = c.fetchall()
    conn.close()

    data = {}
    for row in results:
        key = f"{row[0]}_{row[1]}"
        data[key] = row[2]
    return data

def toggle_interaction(post_id, reaction_type, action):
    """Toggle (add/remove) a reaction"""
    conn = get_db()
    c = conn.cursor()

    c.execute(
        'SELECT count FROM interactions WHERE post_id = ? AND reaction_type = ?',
        (post_id, reaction_type)
    )
    result = c.fetchone()

    if action == "add":
        if result:
            new_count = result[0] + 1
            c.execute(
                'UPDATE interactions SET count = ?, updated_at = CURRENT_TIMESTAMP WHERE post_id = ? AND reaction_type = ?',
                (new_count, post_id, reaction_type)
            )
        else:
            new_count = 1
            c.execute(
                'INSERT INTO interactions (post_id, reaction_type, count) VALUES (?, ?, ?)',
                (post_id, reaction_type, new_count)
            )
    else:  # "remove"
        if result:
            new_count = max(0, result[0] - 1)
            c.execute(
                'UPDATE interactions SET count = ?, updated_at = CURRENT_TIMESTAMP WHERE post_id = ? AND reaction_type = ?',
                (new_count, post_id, reaction_type)
            )
        else:
            new_count = 0

    conn.commit()
    conn.close()
    return new_count

# --------------------------------------------------
# CORS & Error Handlers
# --------------------------------------------------
@app.after_request
def after_request(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
    return response

@app.errorhandler(400)
def bad_request(error):
    return jsonify({"error": str(error)}), 400

@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error"}), 500

# --------------------------------------------------
# Routes
# --------------------------------------------------

@app.route('/', methods=['GET', 'POST', 'OPTIONS'])
def site_counter():
    """Site visitor counter"""
    if request.method == 'OPTIONS':
        return '', 204

    if request.method == 'POST':
        count = increment_count('visitor_count')
        return jsonify({"count": count})

    count = get_count('visitor_count')
    return jsonify({"count": count})

@app.route('/visitor', methods=['GET', 'POST', 'OPTIONS'])
def visitor_counter():
    """Dedicated site visitor counter endpoint"""
    if request.method == 'OPTIONS':
        return '', 204

    if request.method == 'POST':
        count = increment_count('visitor_count')
        return jsonify({"count": count})

    count = get_count('visitor_count')
    return jsonify({"count": count})

@app.route('/blog', methods=['GET', 'POST', 'OPTIONS'])
def blog_counter():
    """Blog page view counter"""
    if request.method == 'OPTIONS':
        return '', 204

    if request.method == 'POST':
        count = increment_count('blog_views')
        return jsonify({"count": count})

    count = get_count('blog_views')
    return jsonify({"count": count})

@app.route('/downloads', methods=['GET', 'POST', 'OPTIONS'])
def downloads_counter():
    """PDF download counter"""
    if request.method == 'OPTIONS':
        return '', 204

    if request.method == 'POST':
        count = increment_count('pdf_downloads')
        return jsonify({"count": count})

    count = get_count('pdf_downloads')
    return jsonify({"count": count})

@app.route('/interactions', methods=['GET', 'POST', 'OPTIONS'])
def interactions():
    """Blog post reactions/interactions"""
    if request.method == 'OPTIONS':
        return '', 204

    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        post_id = data.get('postId', '')
        reaction_type = data.get('type', '')
        action = data.get('action', 'add')

        if not post_id or not reaction_type:
            return jsonify({"error": "postId and type required"}), 400

        count = toggle_interaction(post_id, reaction_type, action)
        return jsonify({
            "postId": post_id,
            "type": reaction_type,
            "count": count
        })

    # GET → return all interactions
    data = get_all_interactions()
    return jsonify(data)

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({"status": "healthy", "timestamp": datetime.utcnow().isoformat()})


# Initialize database when the app module is imported.
# This is required for Gunicorn, which does not run the __main__ block.
os.makedirs(os.path.dirname(DB_PATH) or '.', exist_ok=True)
init_db()

# --------------------------------------------------
# Application startup
# --------------------------------------------------
if __name__ == '__main__':
    # Create directories if needed
    # Database is already initialized at import time

    # Run Flask app
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_ENV') == 'development'
    app.run(host='0.0.0.0', port=port, debug=debug)
