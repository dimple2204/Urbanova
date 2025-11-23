from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
import mysql.connector
from mysql.connector import Error
import bcrypt
import openai
import razorpay
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY')
jwt = JWTManager(app)

# MySQL connection
def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv('MYSQL_HOST'),
        user=os.getenv('MYSQL_USER'),
        password=os.getenv('MYSQL_PASSWORD'),
        database=os.getenv('MYSQL_DB')
    )

# OpenAI setup
openai.api_key = os.getenv('OPENAI_API_KEY')

# Razorpay setup
razorpay_client = razorpay.Client(auth=(os.getenv('RAZORPAY_KEY_ID'), os.getenv('RAZORPAY_KEY_SECRET')))

# Signup endpoint
@app.route('/signup', methods=['POST'])
def signup():
    data = request.json
    email = data['email']
    password = bcrypt.hashpw(data['password'].encode('utf-8'), bcrypt.gensalt())
    role = data['role']
    
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO users (email, password, role) VALUES (%s, %s, %s)", (email, password, role))
        conn.commit()
        return jsonify({"message": "User created"}), 201
    except Error as e:
        return jsonify({"error": str(e)}), 400
    finally:
        cursor.close()
        conn.close()

# Login endpoint
@app.route('/login', methods=['POST'])
def login():
    data = request.json
    email = data['email']
    password = data['password']
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    
    if user and bcrypt.checkpw(password.encode('utf-8'), user['password'].encode('utf-8')):
        access_token = create_access_token(identity={'id': user['id'], 'role': user['role']})
        return jsonify(access_token=access_token)
    return jsonify({"error": "Invalid credentials"}), 401

# Vendor search endpoint (with filters)
@app.route('/vendors', methods=['GET'])
@jwt_required()
def get_vendors():
    user_lat = request.args.get('lat')
    user_lon = request.args.get('lon')
    category = request.args.get('category')
    min_rating = request.args.get('min_rating', 0)
    
    query = """
        SELECT v.*, 
        (6371 * acos(cos(radians(%s)) * cos(radians(v.latitude)) * cos(radians(v.longitude) - radians(%s)) + sin(radians(%s)) * sin(radians(v.latitude)))) AS distance
        FROM vendors v JOIN users u ON v.user_id = u.id
        WHERE v.availability = 'open' AND v.rating >= %s
    """
    params = (user_lat, user_lon, user_lat, min_rating)
    
    if category:
        query += " AND v.category = %s"
        params += (category,)
    
    query += " ORDER BY distance LIMIT 20"
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(query, params)
    vendors = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(vendors)

# Generate catalog with OpenAI
@app.route('/generate-catalog', methods=['POST'])
@jwt_required()
def generate_catalog():
    identity = get_jwt_identity()
    if identity['role'] != 'vendor':
        return jsonify({"error": "Unauthorized"}), 403
    
    data = request.json
    vendor_id = data['vendor_id']
    prompt = data['prompt']  # e.g., "Generate a catalog for a local bakery"
    
    response = openai.ChatCompletion.create(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": prompt}]
    )
    catalog = response.choices[0].message.content
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE vendors SET catalog = %s WHERE id = %s", (catalog, vendor_id))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"catalog": catalog})

# Recommendations endpoint
@app.route('/recommendations', methods=['GET'])
@jwt_required()
def get_recommendations():
    identity = get_jwt_identity()
    user_id = identity['id']
    
    # Fetch user prefs (assume from DB or hardcode for simplicity)
    prompt = "Recommend local vendors based on user history: [insert history here]"
    
    response = openai.ChatCompletion.create(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": prompt}]
    )
    recs = response.choices[0].message.content  # Parse to vendor IDs in real app
    
    # Save to DB (simplified)
    return jsonify({"recommendations": recs})

# Payment endpoint (create order)
@app.route('/create-order', methods=['POST'])
@jwt_required()
def create_order():
    data = request.json
    amount = data['amount']  # in paise
    order = razorpay_client.order.create({
        "amount": amount,
        "currency": "INR",
        "receipt": "order_rcptid_11"
    })
    return jsonify(order)

if __name__ == '__main__':
    app.run(debug=True)