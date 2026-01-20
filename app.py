import os
import joblib
import numpy as np
from flask import Flask, request, jsonify, render_template, send_from_directory, session, redirect, url_for, flash
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import secrets
from functools import wraps
import datetime

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)  # Secret key for session management
CORS(app)

# ===============================
# DATABASE SETUP
# ===============================
def init_db():
    """Initialize the SQLite database for user management"""
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    
    # Create users table
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  username TEXT UNIQUE NOT NULL,
                  email TEXT UNIQUE NOT NULL,
                  password_hash TEXT NOT NULL,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                  last_login TIMESTAMP)''')
    
    # Create user_history table to store prediction history
    c.execute('''CREATE TABLE IF NOT EXISTS user_history
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER NOT NULL,
                  prediction_data TEXT NOT NULL,
                  crop_result TEXT NOT NULL,
                  prediction_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY (user_id) REFERENCES users (id))''')
    
    conn.commit()
    conn.close()
    print("✅ Database initialized")

# ===============================
# DATABASE HELPER FUNCTIONS
# ===============================
def get_db_connection():
    conn = sqlite3.connect('users.db')
    conn.row_factory = sqlite3.Row
    return conn

def create_user(username, email, password):
    """Create a new user in the database"""
    conn = get_db_connection()
    c = conn.cursor()
    
    try:
        password_hash = generate_password_hash(password)
        c.execute('INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)',
                  (username, email, password_hash))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False  # Username or email already exists
    finally:
        conn.close()

def authenticate_user(username, password):
    """Authenticate user credentials"""
    conn = get_db_connection()
    c = conn.cursor()
    
    c.execute('SELECT id, username, email, password_hash FROM users WHERE username = ? OR email = ?', 
              (username, username))
    user = c.fetchone()
    conn.close()
    
    if user and check_password_hash(user['password_hash'], password):
        return dict(user)  # Convert to dictionary
    return None

def update_last_login(user_id):
    """Update user's last login timestamp"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()

def save_prediction_to_history(user_id, prediction_data, crop_result):
    """Save user's prediction to history"""
    conn = get_db_connection()
    c = conn.cursor()
    
    # Convert prediction data to JSON string
    import json
    data_json = json.dumps(prediction_data)
    
    c.execute('INSERT INTO user_history (user_id, prediction_data, crop_result) VALUES (?, ?, ?)',
              (user_id, data_json, crop_result))
    conn.commit()
    conn.close()

def get_user_history(user_id, limit=10):
    """Get user's prediction history"""
    conn = get_db_connection()
    c = conn.cursor()
    
    c.execute('''SELECT id, prediction_data, crop_result, prediction_time 
                 FROM user_history 
                 WHERE user_id = ? 
                 ORDER BY prediction_time DESC 
                 LIMIT ?''', (user_id, limit))
    
    history = c.fetchall()
    conn.close()
    
    # Convert to list of dictionaries
    history_list = []
    for row in history:
        import json
        history_list.append({
            'id': row['id'],
            'prediction_data': json.loads(row['prediction_data']),
            'crop_result': row['crop_result'],
            'prediction_time': row['prediction_time']
        })
    
    return history_list

# ===============================
# LOAD MODEL
# ===============================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "best_crop_model.pkl")

try:
    if os.path.exists(MODEL_PATH):
        model = joblib.load(MODEL_PATH)
        print(f"✅ Model loaded successfully from {MODEL_PATH}")
        print(f"📊 Model type: {type(model)}")
    else:
        print(f"⚠️ Model file not found at {MODEL_PATH}")
        print("📝 Using simulation mode - predictions will be based on simple logic")
        model = None
except Exception as e:
    print(f"❌ Error loading model: {e}")
    print("📝 Using simulation mode - predictions will be based on simple logic")
    model = None

# ===============================
# CROP DESCRIPTIONS FOR UI
# ===============================
CROP_INFO = {
    "rice": {
        "explanation": "Rice thrives in high temperatures (25-35°C) and abundant rainfall conditions with adequate water supply. Requires flooded fields or high soil moisture.",
        "season": "Monsoon season (June to September)"
    },
    "maize": {
        "explanation": "Maize grows well in temperatures between 18-27°C with moderate rainfall (50-100cm). Prefers well-drained fertile soils with good sunlight.",
        "season": "Spring (March to May)"
    },
    "wheat": {
        "explanation": "Wheat requires cool temperatures (15-20°C) during growing season and warm dry weather during ripening. Grows best in loamy soils.",
        "season": "Rabi Season (October to March)"
    },
    "potato": {
        "explanation": "Potatoes prefer cool temperatures (15-20°C) with moderate rainfall. Thrives in slightly acidic, well-drained sandy loam soils.",
        "season": "Winter (October to February)"
    },
    "sugarcane": {
        "explanation": "Sugarcane requires hot humid climate (21-27°C) with heavy rainfall (75-150cm). Grows best in deep, fertile, well-drained soils.",
        "season": "Year-round in tropical regions"
    },
    "cotton": {
        "explanation": "Cotton needs warm temperatures (21-30°C) with moderate rainfall (50-100cm). Requires plenty of sunshine and well-drained black soils.",
        "season": "Summer (April to July)"
    },
    "soybean": {
        "explanation": "Soybeans grow well in warm temperatures (20-30°C) with adequate moisture. Prefers well-drained loamy soils with good organic matter.",
        "season": "Summer (May to September)"
    },
    "barley": {
        "explanation": "Barley is a hardy crop that can grow in cooler temperatures and poorer soils than wheat. Requires less water than other cereals.",
        "season": "Rabi Season (October to March)"
    },
    "millets": {
        "explanation": "Millets are drought-resistant crops that grow well in semi-arid regions with low rainfall. Can tolerate poor soils and high temperatures.",
        "season": "Kharif Season (June to October)"
    },
    "pulses": {
        "explanation": "Pulses fix nitrogen in soil and grow well in moderate temperatures with low to moderate rainfall. Improve soil fertility.",
        "season": "Varies by type (Rabi/Kharif)"
    },
    "groundnut": {
        "explanation": "Groundnuts require warm climate (25-30°C) and moderate rainfall. Grow well in sandy loam soils with good drainage.",
        "season": "Kharif Season (June to October)"
    }
}

# ===============================
# DEFAULT CROP IF NOT FOUND
# ===============================
DEFAULT_CROP_INFO = {
    "explanation": "Based on the environmental conditions provided, this crop is most suitable for optimal yield. Consider consulting local agricultural experts for specific cultivation practices.",
    "season": "Planting season varies by region and specific crop variety. Check local agricultural guidelines."
}

# ===============================
# AUTHENTICATION DECORATOR
# ===============================
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({"error": "Authentication required"}), 401
        return f(*args, **kwargs)
    return decorated_function

# ===============================
# INITIALIZE DATABASE ON STARTUP
# ===============================
init_db()

# ===============================
# AUTHENTICATION ROUTES
# ===============================
@app.route("/register", methods=["POST"])
def register():
    """Register a new user"""
    try:
        data = request.get_json()
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        
        if not all([username, email, password]):
            return jsonify({"error": "All fields are required"}), 400
        
        if len(password) < 6:
            return jsonify({"error": "Password must be at least 6 characters long"}), 400
        
        success = create_user(username, email, password)
        
        if success:
            return jsonify({
                "message": "User registered successfully",
                "redirect": "/login.html"
            }), 201
        else:
            return jsonify({"error": "Username or email already exists"}), 409
            
    except Exception as e:
        print(f"❌ Registration error: {e}")
        return jsonify({"error": "Registration failed"}), 500

@app.route("/login", methods=["POST"])
def login():
    """Login user"""
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        
        if not username or not password:
            return jsonify({"error": "Username and password are required"}), 400
        
        user = authenticate_user(username, password)
        
        if user:
            # Update last login time
            update_last_login(user['id'])
            
            # Store user info in session
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['email'] = user['email']
            
            return jsonify({
                "message": "Login successful",
                "user": {
                    "id": user['id'],
                    "username": user['username'],
                    "email": user['email']
                },
                "redirect": "/"
            }), 200
        else:
            return jsonify({"error": "Invalid username or password"}), 401
            
    except Exception as e:
        print(f"❌ Login error: {e}")
        return jsonify({"error": "Login failed"}), 500

@app.route("/logout", methods=["POST"])
def logout():
    """Logout user"""
    session.clear()
    return jsonify({"message": "Logout successful", "redirect": "/login.html"}), 200

@app.route("/check_auth", methods=["GET"])
def check_auth():
    """Check if user is authenticated"""
    if 'user_id' in session:
        return jsonify({
            "authenticated": True,
            "user": {
                "id": session.get('user_id'),
                "username": session.get('username'),
                "email": session.get('email')
            }
        }), 200
    return jsonify({"authenticated": False}), 200

# ===============================
# USER PROFILE ROUTES
# ===============================
@app.route("/profile", methods=["GET"])
@login_required
def get_profile():
    """Get user profile information"""
    conn = get_db_connection()
    c = conn.cursor()
    
    c.execute('SELECT id, username, email, created_at, last_login FROM users WHERE id = ?', 
              (session['user_id'],))
    user = c.fetchone()
    conn.close()
    
    if user:
        return jsonify({
            "user": {
                "id": user['id'],
                "username": user['username'],
                "email": user['email'],
                "created_at": user['created_at'],
                "last_login": user['last_login']
            }
        }), 200
    return jsonify({"error": "User not found"}), 404

@app.route("/history", methods=["GET"])
@login_required
def get_history():
    """Get user's prediction history"""
    try:
        limit = request.args.get('limit', 10, type=int)
        history = get_user_history(session['user_id'], limit)
        return jsonify({"history": history}), 200
    except Exception as e:
        print(f"❌ History fetch error: {e}")
        return jsonify({"error": "Failed to fetch history"}), 500

# ===============================
# STATIC FILES AND PAGES
# ===============================
@app.route('/static/<path:filename>')
def serve_static(filename):
    return send_from_directory('static', filename)

@app.route("/")
def home():
    # Check if user is logged in
    if 'user_id' in session:
        # Serve main app if logged in
        return render_template("index.html", username=session.get('username'))
    else:
        # Redirect to login page if not logged in
        return redirect(url_for('login_page'))

@app.route("/login.html")
def login_page():
    return render_template("login.html")

@app.route("/register.html")
def register_page():
    return render_template("register.html")

# ===============================
# PREDICTION API (Protected)
# ===============================
@app.route("/predict", methods=["POST"])
@login_required
def predict():
    try:
        # Get JSON data from request
        data = request.get_json()
        
        if not data:
            return jsonify({
                "error": "No data provided. Please send JSON data with crop parameters."
            }), 400
        
        # Prepare features array
        features = []
        expected_features = [
            "Land_Surface_Temp_C", "NDVI", "Soil_Moisture_%", "Rainfall_mm",
            "Evapotranspiration_mm", "Min_Temp_C", "Max_Temp_C", "Wind_Speed_kmph",
            "Humidity_%", "Temperature_C", "Soil_pH", "Sunshine_Hours"
        ]
        
        for feature in expected_features:
            value = data.get(feature)
            if value is None:
                features.append(0.0)  # Default value
            else:
                try:
                    features.append(float(value))
                except ValueError:
                    return jsonify({
                        "error": f"Invalid value for {feature}. Must be a number."
                    }), 400
        
        features_array = np.array([features])
        
        # Make prediction
        if model is not None:
            try:
                prediction = model.predict(features_array)
                recommended_crop = str(prediction[0]).lower().strip()
            except Exception as e:
                print(f"⚠️ Model prediction failed: {e}")
                recommended_crop = get_crop_from_simulation(data)
        else:
            recommended_crop = get_crop_from_simulation(data)
        
        # Get crop info for UI
        crop_key = recommended_crop.lower()
        crop_info = CROP_INFO.get(crop_key, DEFAULT_CROP_INFO)
        
        # Save prediction to user history
        try:
            save_prediction_to_history(session['user_id'], data, recommended_crop.title())
        except Exception as e:
            print(f"⚠️ Failed to save history: {e}")
        
        # Format response
        response = {
            "crop": recommended_crop.title(),
            "explanation": crop_info["explanation"],
            "season": crop_info["season"],
            "model_used": "ml_model" if model is not None else "simulation"
        }
        
        return jsonify(response)
        
    except Exception as e:
        print(f"❌ Prediction error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "error": f"Prediction failed: {str(e)}"
        }), 500

# ===============================
# SIMULATION LOGIC (FALLBACK)
# ===============================
def get_crop_from_simulation(data):
    """Fallback simulation logic when model is not available"""
    try:
        temp = float(data.get("Temperature_C", 25))
        rainfall = float(data.get("Rainfall_mm", 100))
        soil_ph = float(data.get("Soil_pH", 6.5))
        moisture = float(data.get("Soil_Moisture_%", 50))
        sunshine = float(data.get("Sunshine_Hours", 8))
        ndvi = float(data.get("NDVI", 0.7))
        
        if temp > 30 and rainfall > 150 and ndvi > 0.7:
            return "rice"
        elif soil_ph < 6.5 and temp >= 15 and temp <= 25:
            return "potato"
        elif sunshine > 8 and moisture >= 40 and moisture <= 60:
            return "wheat"
        elif temp > 25 and rainfall < 100 and sunshine > 9:
            return "cotton"
        elif ndvi > 0.6 and moisture > 60 and temp >= 20 and temp <= 30:
            return "sugarcane"
        elif soil_ph >= 6.0 and soil_ph <= 7.5 and temp >= 20 and temp <= 30:
            return "maize"
        elif rainfall < 50 and temp > 28:
            return "millets"
        elif temp >= 15 and temp <= 22 and soil_ph >= 6.0 and soil_ph <= 7.0:
            return "barley"
        elif temp >= 25 and temp <= 35 and rainfall >= 75 and rainfall <= 150:
            return "soybean"
        else:
            return "maize"
    except Exception as e:
        print(f"⚠️ Simulation error: {e}")
        return "maize"

# ===============================
# OTHER ENDPOINTS
# ===============================
@app.route("/health", methods=["GET"])
def health_check():
    return jsonify({
        "status": "healthy",
        "model_loaded": model is not None,
        "users_count": get_users_count(),
        "authenticated": 'user_id' in session,
        "session_user": session.get('username') if 'user_id' in session else None
    })

@app.route("/simulate", methods=["POST"])
def simulate():
    """Explicit simulation endpoint (no authentication required)"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        recommended_crop = get_crop_from_simulation(data)
        crop_key = recommended_crop.lower()
        crop_info = CROP_INFO.get(crop_key, DEFAULT_CROP_INFO)
        
        return jsonify({
            "crop": recommended_crop.title(),
            "explanation": crop_info["explanation"],
            "season": crop_info["season"],
            "note": "This is a simulation result."
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

def get_users_count():
    """Get total number of registered users"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('SELECT COUNT(*) as count FROM users')
    result = c.fetchone()
    conn.close()
    return result['count'] if result else 0

# ===============================
# RUN SERVER
# ===============================
if __name__ == "__main__":
    print("\n" + "="*60)
    print("🚀 Starting Crop Recommendation System with Authentication")
    print("="*60)
    print(f"📁 Model path: {MODEL_PATH}")
    print(f"📊 Model status: {'✅ Loaded' if model is not None else '⚠️ Not loaded (using simulation)'}")
    print(f"🗄️ Database: users.db (initialized)")
    print(f"🔐 Authentication: Enabled")
    print(f"🌐 Web interface: http://localhost:5000")
    print(f"🔧 API endpoints:")
    print(f"   - GET  /                    → Main application")
    print(f"   - GET  /login.html          → Login page")
    print(f"   - GET  /register.html       → Register page")
    print(f"   - POST /login               → User login")
    print(f"   - POST /register            → User registration")
    print(f"   - POST /logout              → User logout")
    print(f"   - GET  /check_auth          → Check authentication status")
    print(f"   - GET  /profile             → User profile (authenticated)")
    print(f"   - GET  /history             → Prediction history (authenticated)")
    print(f"   - POST /predict             → Get crop recommendation (authenticated)")
    print(f"   - POST /simulate            → Simulation (no auth required)")
    print(f"   - GET  /health              → Health check")
    print("="*60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)