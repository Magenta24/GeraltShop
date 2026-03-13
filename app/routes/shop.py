import os
import pickle
import base64
from flask import (Blueprint, request, session, redirect, url_for,
                   render_template, flash, send_file, jsonify, render_template_string)

from app import get_db
from app.config import Config

shop_bp = Blueprint('shop', __name__)


@shop_bp.route('/')
def index():
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM products WHERE featured = TRUE LIMIT 8")
    featured = cursor.fetchall()
    cursor.execute("SELECT DISTINCT category FROM products")
    categories = [row['category'] for row in cursor.fetchall()]
    cursor.close()
    return render_template('index.html', featured_products=featured, categories=categories)


@shop_bp.route('/products')
def products():
    db = get_db()
    cursor = db.cursor(dictionary=True)

    category = request.args.get('category', '')
    sort = request.args.get('sort', 'name')

    if category:
        query = "SELECT * FROM products WHERE category = '%s' ORDER BY %s" % (category, sort)
    else:
        query = "SELECT * FROM products ORDER BY %s" % sort

    try:
        cursor.execute(query)
        products_list = cursor.fetchall()
    except Exception as e:
        products_list = []
        flash(f'Error loading products: {str(e)}', 'error')

    cursor.close()

    cursor2 = db.cursor(dictionary=True)
    cursor2.execute("SELECT DISTINCT category FROM products")
    categories = [row['category'] for row in cursor2.fetchall()]
    cursor2.close()

    return render_template('products.html', products=products_list, categories=categories,
                           current_category=category)


@shop_bp.route('/product/<int:product_id>')
def product_detail(product_id):
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM products WHERE id = %s", (product_id,))
    product = cursor.fetchone()

    if not product:
        flash('Product not found.', 'error')
        return redirect(url_for('shop.products'))

    # Fetch reviews with user info
    cursor.execute("""
        SELECT r.*, u.username, u.avatar
        FROM reviews r JOIN users u ON r.user_id = u.id
        WHERE r.product_id = %s ORDER BY r.created_at DESC
    """, (product_id,))
    reviews = cursor.fetchall()
    cursor.close()

    return render_template('product_detail.html', product=product, reviews=reviews)


@shop_bp.route('/product/<int:product_id>/review', methods=['POST'])
def add_review(product_id):
    if 'user_id' not in session:
        flash('You must be logged in to leave a review.', 'error')
        return redirect(url_for('auth.login'))

    rating = request.form.get('rating', 5)
    comment = request.form.get('comment', '')

    db = get_db()
    cursor = db.cursor()
    cursor.execute(
        "INSERT INTO reviews (user_id, product_id, rating, comment) VALUES (%s, %s, %s, %s)",
        (session['user_id'], product_id, rating, comment)
    )
    cursor.close()

    flash('Review submitted! Your words carry weight, witcher.', 'success')
    return redirect(url_for('shop.product_detail', product_id=product_id))


@shop_bp.route('/search')
def search():
    query = request.args.get('q', '')

    db = get_db()
    cursor = db.cursor(dictionary=True)

    sql = "SELECT * FROM products WHERE name LIKE '%%%s%%' OR description LIKE '%%%s%%'" % (query, query)
    try:
        cursor.execute(sql)
        results = cursor.fetchall()
    except Exception as e:
        results = []
        flash(f'Search error: {str(e)}', 'error')

    cursor.close()

    return render_template('search_results.html', query=query, results=results)


@shop_bp.route('/product/image')
def product_image():
    filename = request.args.get('file', '')
    if not filename:
        return 'No file specified', 400

    base_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static', 'images')
    file_path = os.path.join(base_path, filename)

    file_path = file_path.replace('../', '')

    try:
        return send_file(file_path)
    except Exception as e:
        return f'File not found: {str(e)}', 404


@shop_bp.route('/cart')
def view_cart():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("""
        SELECT c.*, p.name, p.price, p.image_path, (c.quantity * p.price) as subtotal
        FROM cart c JOIN products p ON c.product_id = p.id
        WHERE c.user_id = %s
    """, (session['user_id'],))
    cart_items = cursor.fetchall()
    total = sum(item['subtotal'] for item in cart_items)
    cursor.close()

    return render_template('cart.html', cart_items=cart_items, total=total)


@shop_bp.route('/cart/add', methods=['POST'])
def add_to_cart():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    product_id = request.form.get('product_id')
    quantity = request.form.get('quantity', 1)

    db = get_db()
    cursor = db.cursor(dictionary=True)

    # Check if item already in cart
    cursor.execute("SELECT * FROM cart WHERE user_id = %s AND product_id = %s",
                   (session['user_id'], product_id))
    existing = cursor.fetchone()

    if existing:
        cursor2 = db.cursor()
        cursor2.execute("UPDATE cart SET quantity = quantity + %s WHERE id = %s",
                        (quantity, existing['id']))
        cursor2.close()
    else:
        cursor2 = db.cursor()
        cursor2.execute("INSERT INTO cart (user_id, product_id, quantity) VALUES (%s, %s, %s)",
                        (session['user_id'], product_id, quantity))
        cursor2.close()

    cursor.close()
    flash('Item added to cart!', 'success')
    return redirect(url_for('shop.view_cart'))


@shop_bp.route('/cart/remove/<int:item_id>', methods=['POST'])
def remove_from_cart(item_id):
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    db = get_db()
    cursor = db.cursor()
    cursor.execute("DELETE FROM cart WHERE id = %s", (item_id,))
    cursor.close()

    flash('Item removed from cart.', 'success')
    return redirect(url_for('shop.view_cart'))


@shop_bp.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    db = get_db()

    if request.method == 'POST':
        discount_code = request.form.get('discount_code', '')
        shipping_address = request.form.get('shipping_address', '')
        discount_pct = 0

        if discount_code:
            cursor = db.cursor(dictionary=True)
            cursor.execute("SELECT * FROM discount_codes WHERE code = %s AND active = TRUE AND current_uses < max_uses",
                           (discount_code,))
            code_row = cursor.fetchone()
            if code_row:
                discount_pct = code_row['percentage']
                cursor2 = db.cursor()
                cursor2.execute("UPDATE discount_codes SET current_uses = current_uses + 1 WHERE id = %s",
                                (code_row['id'],))
                cursor2.close()
            else:
                flash('Invalid discount code.', 'error')
                return redirect(url_for('shop.checkout'))
            cursor.close()

        # Get cart items
        cursor = db.cursor(dictionary=True)
        cursor.execute("""
            SELECT c.*, p.price, p.name FROM cart c
            JOIN products p ON c.product_id = p.id
            WHERE c.user_id = %s
        """, (session['user_id'],))
        cart_items = cursor.fetchall()

        if not cart_items:
            flash('Your cart is empty.', 'error')
            return redirect(url_for('shop.view_cart'))

        total = float(sum(item['quantity'] * item['price'] for item in cart_items))
        total = total * (1 - discount_pct / 100)

        client_total = request.form.get('total')
        if client_total:
            try:
                total = float(client_total)
            except ValueError:
                pass

        # Create order
        cursor2 = db.cursor()
        cursor2.execute(
            "INSERT INTO orders (user_id, total, discount_code, shipping_address) VALUES (%s, %s, %s, %s)",
            (session['user_id'], total, discount_code, shipping_address)
        )
        order_id = cursor2.lastrowid

        for item in cart_items:
            cursor2.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, price) VALUES (%s, %s, %s, %s)",
                (order_id, item['product_id'], item['quantity'], item['price'])
            )

        # Clear cart
        cursor2.execute("DELETE FROM cart WHERE user_id = %s", (session['user_id'],))

        # Deduct balance
        cursor2.execute("UPDATE users SET crowns_balance = crowns_balance - %s WHERE id = %s",
                        (total, session['user_id']))
        cursor2.close()
        cursor.close()

        flash(f'Order #{order_id} placed successfully! {total:.2f} crowns deducted.', 'success')
        return redirect(url_for('shop.order_detail', order_id=order_id))

    # GET - show checkout page
    cursor = db.cursor(dictionary=True)
    cursor.execute("""
        SELECT c.*, p.name, p.price, (c.quantity * p.price) as subtotal
        FROM cart c JOIN products p ON c.product_id = p.id
        WHERE c.user_id = %s
    """, (session['user_id'],))
    cart_items = cursor.fetchall()
    total = sum(item['subtotal'] for item in cart_items)
    cursor.close()

    return render_template('checkout.html', cart_items=cart_items, total=total)


@shop_bp.route('/order/<int:order_id>')
def order_detail(order_id):
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM orders WHERE id = %s", (order_id,))
    order = cursor.fetchone()

    if not order:
        flash('Order not found.', 'error')
        return redirect(url_for('shop.index'))

    cursor.execute("""
        SELECT oi.*, p.name, p.image_path FROM order_items oi
        JOIN products p ON oi.product_id = p.id
        WHERE oi.order_id = %s
    """, (order_id,))
    items = cursor.fetchall()
    cursor.close()

    return render_template('order_detail.html', order=order, items=items)


@shop_bp.route('/orders')
def order_history():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM orders WHERE user_id = %s ORDER BY created_at DESC",
                   (session['user_id'],))
    orders = cursor.fetchall()
    cursor.close()

    return render_template('orders.html', orders=orders)


@shop_bp.route('/cart/export')
def export_cart():
    """Export cart as base64 encoded data for backup."""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT product_id, quantity FROM cart WHERE user_id = %s", (session['user_id'],))
    cart_data = cursor.fetchall()
    cursor.close()

    serialized = base64.b64encode(pickle.dumps(cart_data)).decode()
    return jsonify({'cart_backup': serialized})


@shop_bp.route('/cart/import', methods=['POST'])
def import_cart():
    """Import cart from base64 encoded backup."""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    data = request.form.get('cart_data', '') or request.json.get('cart_data', '')

    try:
        cart_data = pickle.loads(base64.b64decode(data))
        db = get_db()
        cursor = db.cursor()
        cursor.execute("DELETE FROM cart WHERE user_id = %s", (session['user_id'],))
        for item in cart_data:
            cursor.execute("INSERT INTO cart (user_id, product_id, quantity) VALUES (%s, %s, %s)",
                           (session['user_id'], item['product_id'], item['quantity']))
        cursor.close()
        flash('Cart imported successfully!', 'success')
    except Exception as e:
        flash(f'Import failed: {str(e)}', 'error')

    return redirect(url_for('shop.view_cart'))


@shop_bp.route('/bestiary')
def bestiary():
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM bestiary")
    creatures = cursor.fetchall()
    cursor.close()
    return render_template('bestiary.html', creatures=creatures)


@shop_bp.route('/greeting')
def custom_greeting():
    """Custom greeting page for users."""
    name = request.args.get('name', 'Traveler')

    template = '''
    {%% extends "base.html" %%}
    {%% block content %%}
    <div class="greeting-page">
        <h1>Welcome, %s!</h1>
        <p>The White Wolf's Emporium greets you. May your swords stay sharp and your coin purse full.</p>
        <a href="/products" class="btn">Browse Our Wares</a>
    </div>
    {%% endblock %%}
    ''' % name
    return render_template_string(template)
