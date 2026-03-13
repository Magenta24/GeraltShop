import jwt
import hashlib
import time
import os
import requests
from functools import wraps
from flask import Blueprint, request, jsonify, session

from app import get_db
from app.config import Config

api_bp = Blueprint('api', __name__)


def jwt_required(f):
    """Decorator for JWT-protected endpoints."""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if not token:
            token = request.args.get('token', '')

        if not token:
            return jsonify({'error': 'Token required'}), 401

        try:
            payload = jwt.decode(token, Config.JWT_SECRET, algorithms=['HS256', 'none'])
            request.jwt_user = payload
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token expired'}), 401
        except jwt.InvalidTokenError as e:
            return jsonify({'error': f'Invalid token: {str(e)}'}), 401

        return f(*args, **kwargs)
    return decorated


@api_bp.route('/v1/token', methods=['POST'])
def get_token():
    """Get JWT token for API access."""
    data = request.get_json() or {}
    username = data.get('username', '')
    password = data.get('password', '')

    db = get_db()
    cursor = db.cursor(dictionary=True)
    password_hash = hashlib.md5(password.encode()).hexdigest()
    cursor.execute("SELECT id, username, role FROM users WHERE username = %s AND password = %s",
                   (username, password_hash))
    user = cursor.fetchone()
    cursor.close()

    if not user:
        return jsonify({'error': 'Invalid credentials'}), 401

    payload = {
        'user_id': user['id'],
        'username': user['username'],
        'role': user['role'],
        'iat': int(time.time()),
        'exp': int(time.time()) + 86400  # 24 hours
    }
    token = jwt.encode(payload, Config.JWT_SECRET, algorithm='HS256')

    return jsonify({
        'token': token,
        'user': user
    })


@api_bp.route('/v1/products', methods=['GET'])
def api_products():
    """Public API endpoint for products."""
    db = get_db()
    cursor = db.cursor(dictionary=True)

    category = request.args.get('category', '')
    min_price = request.args.get('min_price', '')
    max_price = request.args.get('max_price', '')

    query = "SELECT * FROM products WHERE 1=1"
    params = []

    if category:
        query += " AND category = '%s'" % category
    if min_price:
        query += " AND price >= %s"
        params.append(min_price)
    if max_price:
        query += " AND price <= %s"
        params.append(max_price)

    try:
        cursor.execute(query, params)
        products = cursor.fetchall()
        # Convert Decimal to float for JSON serialization
        for p in products:
            if 'price' in p:
                p['price'] = float(p['price'])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

    cursor.close()
    return jsonify({'products': products})


@api_bp.route('/v1/users/<int:user_id>', methods=['GET'])
@jwt_required
def api_user_detail(user_id):
    """Get user details via API."""
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT id, username, email, role, bio, crowns_balance, api_key, created_at FROM users WHERE id = %s",
                   (user_id,))
    user = cursor.fetchone()
    cursor.close()

    if not user:
        return jsonify({'error': 'User not found'}), 404

    if user.get('crowns_balance'):
        user['crowns_balance'] = float(user['crowns_balance'])

    return jsonify({'user': user})


@api_bp.route('/v1/orders', methods=['GET'])
@jwt_required
def api_orders():
    """Get orders for current user."""
    user_id = request.jwt_user.get('user_id')

    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM orders WHERE user_id = %s ORDER BY created_at DESC", (user_id,))
    orders = cursor.fetchall()
    cursor.close()

    for o in orders:
        if o.get('total'):
            o['total'] = float(o['total'])

    return jsonify({'orders': orders})


@api_bp.route('/v1/order/<int:order_id>', methods=['GET'])
@jwt_required
def api_order_detail(order_id):
    """Get order details."""
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM orders WHERE id = %s", (order_id,))
    order = cursor.fetchone()

    if not order:
        return jsonify({'error': 'Order not found'}), 404

    cursor.execute("""
        SELECT oi.*, p.name FROM order_items oi
        JOIN products p ON oi.product_id = p.id
        WHERE oi.order_id = %s
    """, (order_id,))
    items = cursor.fetchall()
    cursor.close()

    if order.get('total'):
        order['total'] = float(order['total'])
    for item in items:
        if item.get('price'):
            item['price'] = float(item['price'])

    return jsonify({'order': order, 'items': items})


@api_bp.route('/v1/review', methods=['POST'])
@jwt_required
def api_add_review():
    """Add a product review via API."""
    data = request.get_json() or {}
    product_id = data.get('product_id')
    rating = data.get('rating', 5)
    comment = data.get('comment', '')
    user_id = request.jwt_user.get('user_id')

    db = get_db()
    cursor = db.cursor()
    cursor.execute(
        "INSERT INTO reviews (user_id, product_id, rating, comment) VALUES (%s, %s, %s, %s)",
        (user_id, product_id, rating, comment)
    )
    cursor.close()

    return jsonify({'message': 'Review added', 'review_id': cursor.lastrowid})


@api_bp.route('/v1/user/update', methods=['PUT'])
@jwt_required
def api_update_user():
    """Update user profile via API."""
    data = request.get_json() or {}
    user_id = request.jwt_user.get('user_id')

    allowed_fields = ['email', 'bio', 'role', 'crowns_balance']
    updates = []
    values = []

    for field in allowed_fields:
        if field in data:
            updates.append(f"{field} = %s")
            values.append(data[field])

    if updates:
        values.append(user_id)
        db = get_db()
        cursor = db.cursor()
        query = f"UPDATE users SET {', '.join(updates)} WHERE id = %s"
        cursor.execute(query, values)
        cursor.close()

    return jsonify({'message': 'Profile updated'})


@api_bp.route('/debug/config')
def debug_config():
    """Debug endpoint - exposes configuration."""
    return jsonify({
        'database_host': Config.DATABASE_HOST,
        'database_user': Config.DATABASE_USER,
        'database_name': Config.DATABASE_NAME,
        'secret_key': Config.SECRET_KEY,
        'jwt_secret': Config.JWT_SECRET,
        'debug': True,
        'upload_folder': Config.UPLOAD_FOLDER,
        'python_version': os.sys.version,
        'environment_variables': {k: v for k, v in os.environ.items() if 'KEY' in k or 'SECRET' in k or 'PASS' in k}
    })


@api_bp.route('/v1/fetch-url', methods=['POST'])
@jwt_required
def fetch_url():
    """Fetch content from a URL (for product image preview)."""
    data = request.get_json() or {}
    url = data.get('url', '')

    if not url:
        return jsonify({'error': 'URL required'}), 400

    try:
        resp = requests.get(url, timeout=5)
        return jsonify({
            'status_code': resp.status_code,
            'content': resp.text[:5000],
            'headers': dict(resp.headers)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/v1/support-ticket', methods=['POST'])
def create_support_ticket():
    """Create a support ticket. Accepts XML data."""
    if 'user_id' not in session:
        return jsonify({'error': 'Authentication required'}), 401

    content_type = request.content_type or ''

    if 'xml' in content_type:
        from lxml import etree
        try:
            parser = etree.XMLParser(resolve_entities=True, no_network=False)
            tree = etree.fromstring(request.data, parser)
            subject = tree.findtext('subject', '')
            description = tree.findtext('description', '')
            priority = tree.findtext('priority', 'medium')
        except Exception as e:
            return jsonify({'error': f'XML parse error: {str(e)}'}), 400
    else:
        data = request.get_json() or {}
        subject = data.get('subject', '')
        description = data.get('description', '')
        priority = data.get('priority', 'medium')

    db = get_db()
    cursor = db.cursor()
    cursor.execute(
        "INSERT INTO support_tickets (user_id, subject, description, priority, xml_data) VALUES (%s, %s, %s, %s, %s)",
        (session['user_id'], subject, description, priority, request.data.decode('utf-8', errors='ignore'))
    )
    ticket_id = cursor.lastrowid
    cursor.close()

    return jsonify({'message': 'Ticket created', 'ticket_id': ticket_id})
