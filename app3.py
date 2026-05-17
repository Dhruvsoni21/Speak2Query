from flask import Flask, request, jsonify, render_template, redirect, url_for, session, flash, send_from_directory
import mysql.connector
import pandas as pd
import os
import re
import hashlib
from functools import wraps
import json
import shutil
from datetime import datetime, timedelta
import uuid
from werkzeug.utils import secure_filename
from enhanced_sql_model import EnhancedSQLModel

app = Flask(__name__)
app.secret_key = os.urandom(24)  # For session management

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'root@123',
    'database': 'speak2query',
    'auth_plugin': 'mysql_native_password',
    'use_pure': True
}

# Initialize Enhanced SQL Model
sql_model = EnhancedSQLModel()

# Create uploads directory if it doesn't exist
UPLOAD_FOLDER = 'uploads'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# Function to execute SQL query safely
def execute_sql_query(query, params=None):
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        cursor.execute(query, params or ())
        data = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description] if cursor.description else []
        conn.commit()
        cursor.close()
        conn.close()
        return {"columns": columns, "data": data}
    except mysql.connector.Error as err:
        print(f"MySQL Error: {err}")
        return {"error": str(err)}
    except Exception as e:
        print(f"Error: {str(e)}")
        return {"error": str(e)}

# Function to get column names dynamically from the uploaded table
def get_table_columns(table_name):
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        cursor.execute(f"SHOW COLUMNS FROM {table_name}")
        columns = [col[0] for col in cursor.fetchall()]
        cursor.close()
        conn.close()
        return columns
    except Exception as e:
        print(f"Error getting columns: {e}")
        return []

# Create user-specific upload folders
def create_user_folder(username):
    user_folder = os.path.join(UPLOAD_FOLDER, username)
    os.makedirs(user_folder, exist_ok=True)
    return user_folder

# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash("Please login to access this page", "error")
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Routes for authentication and main application
@app.route('/')
def home():
    return render_template('home.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        # Check user credentials
        result = execute_sql_query(
            "SELECT id, password FROM users WHERE username = %s",
            (username,)
        )
        
        if result.get("data") and result["data"][0][1] == password:  # In production, use proper password hashing
            session['user_id'] = result["data"][0][0]
            session['username'] = username
            
            # Update last login
            execute_sql_query(
                "UPDATE users SET last_login = %s WHERE id = %s",
                (datetime.utcnow(), session['user_id'])
            )
            
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        
        flash('Invalid username or password', 'error')
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        print(f"Attempting to create user: {username}, {email}")  # Debug log
        
        # Validate input
        if not all([username, email, password, confirm_password]):
            flash('All fields are required', 'error')
            return redirect(url_for('signup'))
            
        if password != confirm_password:
            flash('Passwords do not match', 'error')
            return redirect(url_for('signup'))
        
        if len(password) < 6:
            flash('Password must be at least 6 characters long', 'error')
            return redirect(url_for('signup'))
        
        # Check if username exists
        result = execute_sql_query(
            "SELECT id FROM users WHERE username = %s",
            (username,)
        )
        if result.get("data"):
            print(f"Username {username} already exists")  # Debug log
            flash('Username already exists', 'error')
            return redirect(url_for('signup'))
        
        # Check if email exists
        result = execute_sql_query(
            "SELECT id FROM users WHERE email = %s",
            (email,)
        )
        if result.get("data"):
            print(f"Email {email} already exists")  # Debug log
            flash('Email already registered', 'error')
            return redirect(url_for('signup'))
        
        # Create new user
        try:
            # First, ensure the users table exists
            execute_sql_query("""
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(50) UNIQUE NOT NULL,
                    email VARCHAR(100) UNIQUE NOT NULL,
                    password VARCHAR(255) NOT NULL,
                    created_at DATETIME NOT NULL,
                    last_login DATETIME
                )
            """)
            
            # Then insert the new user
            result = execute_sql_query(
                "INSERT INTO users (username, email, password, created_at) VALUES (%s, %s, %s, %s)",
                (username, email, password, datetime.utcnow())
            )
            print(f"User creation result: {result}")  # Debug log
            
            if result.get("error"):
                print(f"Error creating user: {result['error']}")  # Debug log
                flash('Error creating user account', 'error')
                return redirect(url_for('signup'))
            
            create_user_folder(username)
            
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            print(f"Exception during user creation: {str(e)}")  # Debug log
            flash('Error creating user account', 'error')
            return redirect(url_for('signup'))
            
    return render_template('signup.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully', 'success')
    return redirect(url_for('home'))

@app.route('/dashboard')
@login_required
def dashboard():
    # Get all files for the user
    print(f"Fetching files for user_id: {session.get('user_id')}")  # Debug log
    
    result = execute_sql_query(
        "SELECT id, filename, original_filename, table_name, upload_date FROM user_files WHERE user_id = %s ORDER BY upload_date DESC",
        (session['user_id'],)
    )
    
    print(f"Query result: {result}")  # Debug log
    
    # Format the files data for the template
    user_files = []
    for file_data in result.get("data", []):
        user_files.append({
            "id": file_data[0],
            "filename": file_data[1],
            "original_filename": file_data[2],
            "table_name": file_data[3],
            "upload_date": file_data[4]
        })
    
    print(f"Formatted user_files: {user_files}")  # Debug log
    
    return render_template('index.html', 
                         user_files=user_files,
                         username=session.get('username', 'User'))

# Add these helper functions near the top with other utility functions
def sanitize_column_name(column_name):
    # Replace any special characters and spaces with underscores
    sanitized = re.sub(r'[^a-zA-Z0-9_]', '_', column_name)
    return sanitized

def format_sql_column_name(column_name):
    # Wrap the column name in backticks to handle spaces and special characters
    return f"`{column_name}`"

@app.route("/upload", methods=["POST"])
@login_required
def upload_file():
    file = request.files.get("file")
    if not file:
        print("No file uploaded.")
        return jsonify({"error": "No file uploaded."})
    
    user_id = session.get('user_id')
    username = session.get('username')
    print(f"Uploading for user_id={user_id}, username={username}")
    
    # Ensure the user's folder exists
    user_folder = create_user_folder(username)
    print(f"User folder created/verified: {user_folder}")  # Debug log
    
    # Generate a unique table name for this file
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    original_filename = file.filename
    safe_filename = f"{timestamp}_{original_filename}"
    table_name = f"user_{user_id}_data_{timestamp}"
    
    # Save file to user's folder
    filepath = os.path.join(user_folder, safe_filename)
    file.save(filepath)
    print(f"File saved to: {filepath}")  # Debug log

    try:
        df = pd.read_csv(filepath)
        print(f"CSV loaded: {df.shape}")

        # Sanitize column names
        df.columns = [sanitize_column_name(col) for col in df.columns]
        print(f"Sanitized columns: {df.columns.tolist()}")  # Debug log

        # Create new user_file record
        insert_query = """INSERT INTO user_files 
               (user_id, filename, original_filename, file_path, table_name, file_size, row_count, column_count, upload_date)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"""
        insert_values = (user_id, safe_filename, original_filename, filepath, table_name,
             os.path.getsize(filepath), len(df), len(df.columns), datetime.utcnow())
        
        insert_result = execute_sql_query(insert_query, insert_values)
        if insert_result.get("error"):
            print("Insert error:", insert_result["error"])
            return jsonify({"error": f"Insert error: {insert_result['error']}"})

        # Create table in database
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        try:
            cursor.execute(f"DROP TABLE IF EXISTS {table_name};")
            column_definitions = []
            for col in df.columns:
                dtype = df[col].dtype
                if dtype == 'int64':
                    sql_type = 'INT'
                elif dtype == 'float64':
                    sql_type = 'FLOAT'
                else:
                    sql_type = 'VARCHAR(255)'
                column_definitions.append(f"`{col}` {sql_type}")
            create_table_sql = f"CREATE TABLE {table_name} ({', '.join(column_definitions)});"
            print(f"Creating table with SQL: {create_table_sql}")  # Debug log
            cursor.execute(create_table_sql)

            placeholders = ", ".join(["%s"] * len(df.columns))
            column_names = ", ".join([f"`{col}`" for col in df.columns])
            sql = f"INSERT INTO {table_name} ({column_names}) VALUES ({placeholders})"
            print(f"Inserting data with SQL: {sql}")  # Debug log

            for _, row in df.iterrows():
                cursor.execute(sql, tuple(row))
            conn.commit()
            print("Table created and data inserted successfully")
            return jsonify({
                "message": "✅ File uploaded & table created successfully."
            })
        except Exception as e:
            conn.rollback()
            print("DB error:", e)
            return jsonify({"error": f"Database error: {str(e)}"})
        finally:
            cursor.close()
            conn.close()
    except Exception as e:
        print("Processing error:", e)
        return jsonify({"error": f"Error processing file: {str(e)}"})

@app.route("/get_file_data", methods=["POST"])
@login_required
def get_file_data():
    data = request.json
    file_id = data.get("file_id")
    
    if not file_id:
        return jsonify({"error": "No file selected."})
    
    # Get file info
    result = execute_sql_query(
        "SELECT table_name FROM user_files WHERE id = %s AND user_id = %s",
        (file_id, session['user_id'])
    )
    
    if not result.get("data"):
        return jsonify({"error": "File not found or you don't have permission to access it."})
        
    table_name = result["data"][0][0]
        
    # Get a sample of the data
    query_result = execute_sql_query(f"SELECT * FROM {table_name} LIMIT 5;")
        
    return jsonify({
        "table_name": table_name,
        "columns": query_result.get("columns", []),
        "sample_data": query_result.get("data", [])
    })

@app.route("/convert", methods=["POST"])
@login_required
def convert_text():
    try:
        data = request.get_json()
        natural_query = data.get('query', '').strip().lower()
        table_name = data.get('table_name', '')
        
        if not natural_query or not table_name:
            return jsonify({"error": "Missing query or table name"}), 400
            
        # Get table columns
        columns = get_table_columns(table_name)
        if not columns:
            return jsonify({"error": "Could not fetch table columns"}), 400

        # Special handling for "show all" type queries
        if natural_query in ["show all", "show everything", "display all", "select all"]:
            sql_query = f"SELECT * FROM {table_name};"
        else:
            # Generate SQL query using the enhanced model
            sql_query = sql_model.parse_query(table_name, columns, natural_query)
        
        if not sql_query:
            return jsonify({"error": "Could not generate SQL query"}), 400
            
        # Execute the query and get results
        result = execute_sql_query(sql_query)
        
        if "error" in result:
            return jsonify({"error": result["error"]}), 400
            
        # Log the successful query
        execute_sql_query(
            "INSERT INTO queries (username, query, sql_query) VALUES (%s, %s, %s)",
            (session.get('username'), natural_query, sql_query)
        )
        
        return jsonify({
            "query": sql_query,  # This is what frontend expects for displaying the SQL
            "result": {  # This is what frontend expects for displaying the table
                "columns": result["columns"],
                "data": result["data"]
            }
        })
            
    except Exception as e:
        print(f"Error in convert_text: {str(e)}")
        return jsonify({"error": str(e)}), 500

# Add this function near the top with other utility functions
def verify_database_tables():
    # Create queries table if it doesn't exist
    execute_sql_query("""
        CREATE TABLE IF NOT EXISTS queries (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            natural_query TEXT NOT NULL,
            sql_query TEXT NOT NULL,
            created_at DATETIME NOT NULL,
            success BOOLEAN NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    
    # Create user_files table if it doesn't exist
    execute_sql_query("""
        CREATE TABLE IF NOT EXISTS user_files (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            filename VARCHAR(255) NOT NULL,
            table_name VARCHAR(255) NOT NULL,
            uploaded_at DATETIME NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

# Call verify_database_tables on startup
verify_database_tables()

@app.route('/profile')
@login_required
def profile():
    # Get user information
    user_info = execute_sql_query(
        "SELECT username, email, created_at, last_login FROM users WHERE id = %s",
        (session['user_id'],)
    )
    
    # Get user's file statistics
    file_stats = execute_sql_query(
        "SELECT COUNT(*) as file_count, SUM(row_count) as total_rows FROM user_files WHERE user_id = %s",
        (session['user_id'],)
    )
    
    # Get recent files
    recent_files = execute_sql_query(
        "SELECT filename, original_filename, upload_date FROM user_files WHERE user_id = %s ORDER BY upload_date DESC LIMIT 5",
        (session['user_id'],)
    )
    
    return render_template('profile.html',
                         user_info=user_info["data"][0] if user_info["data"] else None,
                         file_stats=file_stats["data"][0] if file_stats["data"] else (0, 0),
                         recent_files=recent_files["data"] if recent_files["data"] else [],
                         username=session.get('username'))

@app.route('/query_history')
@login_required
def query_history():
    # Get user's query history with pagination
    page = request.args.get('page', 1, type=int)
    per_page = 10
    offset = (page - 1) * per_page
    
    try:
        username = session.get('username')
        # Get total count
        count_result = execute_sql_query(
            "SELECT COUNT(*) FROM queries WHERE username = %s",
            (username,)
        )
        total_queries = count_result.get("data", [[0]])[0][0] if count_result and "data" in count_result else 0
        
        # Get paginated queries
        queries_result = execute_sql_query(
            """SELECT query, sql_query, timestamp 
               FROM queries 
               WHERE username = %s 
               ORDER BY timestamp DESC 
               LIMIT %s OFFSET %s""",
            (username, per_page, offset)
        )
        
        queries = queries_result.get("data", []) if queries_result and "data" in queries_result else []
        
        total_pages = (total_queries + per_page - 1) // per_page
        
        return render_template('query_history.html',
                             queries=queries,
                             page=page,
                             total_pages=total_pages,
                             username=username)
    except Exception as e:
        print(f"Error in query_history: {str(e)}")
        flash('Error loading query history', 'error')
        return redirect(url_for('dashboard'))

@app.route('/update_profile', methods=['POST'])
@login_required
def update_profile():
    try:
        email = request.form.get('email')
        current_password = request.form.get('current_password')
        new_password = request.form.get('new_password')
        
        # Verify current password
        user = execute_sql_query(
            "SELECT password FROM users WHERE id = %s",
            (session['user_id'],)
        )
        
        if not user["data"] or user["data"][0][0] != current_password:
            flash('Current password is incorrect', 'error')
            return redirect(url_for('profile'))
        
        # Update email if provided
        if email:
            execute_sql_query(
                "UPDATE users SET email = %s WHERE id = %s",
                (email, session['user_id'])
            )
        
        # Update password if provided
        if new_password:
            execute_sql_query(
                "UPDATE users SET password = %s WHERE id = %s",
                (new_password, session['user_id'])
            )
        
        flash('Profile updated successfully', 'success')
        return redirect(url_for('profile'))
    except Exception as e:
        flash(f'Error updating profile: {str(e)}', 'error')
        return redirect(url_for('profile'))

if __name__ == "__main__":
    app.run(debug=True)