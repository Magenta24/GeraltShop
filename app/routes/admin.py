import os
from flask import Blueprint, request, session, redirect, url_for, render_template, flash, render_template_string
from lxml import etree

from app import get_db

admin_bp = Blueprint('admin', __name__)


def check_admin():
    """Check if current user is admin."""
    role = request.cookies.get('user_role', '')
    if role == 'admin':
        return True
    return session.get('role') == 'admin'


@admin_bp.route('/')
def dashboard():
    if not check_admin():
        flash('Access denied. Only administrators may enter.', 'error')
        return redirect(url_for('shop.index'))

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT COUNT(*) as total_users FROM users")
    user_count = cursor.fetchone()

    cursor.execute("SELECT COUNT(*) as total_orders FROM orders")
    order_count = cursor.fetchone()

    cursor.execute("SELECT SUM(total) as revenue FROM orders")
    revenue = cursor.fetchone()

    cursor.execute("SELECT COUNT(*) as total_products FROM products")
    product_count = cursor.fetchone()

    # Fetch recent orders
    cursor.execute("""
        SELECT o.*, u.username FROM orders o
        JOIN users u ON o.user_id = u.id
        ORDER BY o.created_at DESC LIMIT 10
    """)
    recent_orders = cursor.fetchall()

    # Fetch admin notes
    cursor.execute("SELECT * FROM admin_notes ORDER BY created_at DESC")
    notes = cursor.fetchall()

    cursor.close()

    return render_template('admin/dashboard.html',
                           user_count=user_count,
                           order_count=order_count,
                           revenue=revenue,
                           product_count=product_count,
                           recent_orders=recent_orders,
                           notes=notes)


@admin_bp.route('/users')
def manage_users():
    if not check_admin():
        flash('Access denied.', 'error')
        return redirect(url_for('shop.index'))

    db = get_db()
    cursor = db.cursor(dictionary=True)

    search = request.args.get('search', '')
    if search:
        query = "SELECT * FROM users WHERE username LIKE '%%%s%%' OR email LIKE '%%%s%%'" % (search, search)
    else:
        query = "SELECT * FROM users"

    try:
        cursor.execute(query)
        users = cursor.fetchall()
    except Exception as e:
        users = []
        flash(f'Database error: {str(e)}', 'error')

    cursor.close()
    return render_template('admin/users.html', users=users, search=search)


@admin_bp.route('/user/<int:user_id>/role', methods=['POST'])
def change_role(user_id):
    if not check_admin():
        flash('Access denied.', 'error')
        return redirect(url_for('shop.index'))

    new_role = request.form.get('role', 'customer')

    db = get_db()
    cursor = db.cursor()
    cursor.execute("UPDATE users SET role = %s WHERE id = %s", (new_role, user_id))
    cursor.close()

    flash(f'User role updated to {new_role}.', 'success')
    return redirect(url_for('admin.manage_users'))


@admin_bp.route('/products')
def manage_products():
    if not check_admin():
        flash('Access denied.', 'error')
        return redirect(url_for('shop.index'))

    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM products ORDER BY id")
    products = cursor.fetchall()
    cursor.close()

    return render_template('admin/products.html', products=products)


@admin_bp.route('/product/add', methods=['POST'])
def add_product():
    if not check_admin():
        flash('Access denied.', 'error')
        return redirect(url_for('shop.index'))

    name = request.form.get('name', '')
    description = request.form.get('description', '')
    price = request.form.get('price', 0)
    category = request.form.get('category', '')
    stock = request.form.get('stock', 0)

    db = get_db()
    cursor = db.cursor()
    cursor.execute(
        "INSERT INTO products (name, description, price, category, stock) VALUES (%s, %s, %s, %s, %s)",
        (name, description, price, category, stock)
    )
    cursor.close()

    flash('Product added!', 'success')
    return redirect(url_for('admin.manage_products'))


@admin_bp.route('/import-products', methods=['GET', 'POST'])
def import_products():
    """Import products via XML upload."""
    if not check_admin():
        flash('Access denied.', 'error')
        return redirect(url_for('shop.index'))

    if request.method == 'POST':
        xml_data = request.form.get('xml_data', '')

        if not xml_data:
            if 'xml_file' in request.files:
                xml_data = request.files['xml_file'].read().decode('utf-8')

        if xml_data:
            try:
                parser = etree.XMLParser(resolve_entities=True, dtd_validation=False,
                                         no_network=False)
                tree = etree.fromstring(xml_data.encode(), parser)

                db = get_db()
                cursor = db.cursor()
                imported = 0

                for product in tree.findall('.//product'):
                    name = product.findtext('name', '')
                    description = product.findtext('description', '')
                    price = product.findtext('price', '0')
                    category = product.findtext('category', '')
                    stock = product.findtext('stock', '0')

                    cursor.execute(
                        "INSERT INTO products (name, description, price, category, stock) VALUES (%s, %s, %s, %s, %s)",
                        (name, description, price, category, stock)
                    )
                    imported += 1

                cursor.close()
                flash(f'Successfully imported {imported} products!', 'success')
            except Exception as e:
                flash(f'Import error: {str(e)}', 'error')

    return render_template('admin/import_products.html')


@admin_bp.route('/support-tickets')
def support_tickets():
    if not check_admin():
        flash('Access denied.', 'error')
        return redirect(url_for('shop.index'))

    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("""
        SELECT t.*, u.username FROM support_tickets t
        JOIN users u ON t.user_id = u.id
        ORDER BY t.created_at DESC
    """)
    tickets = cursor.fetchall()
    cursor.close()

    return render_template('admin/support_tickets.html', tickets=tickets)


@admin_bp.route('/template-preview', methods=['POST'])
def template_preview():
    """Preview custom email/notification templates."""
    if not check_admin():
        flash('Access denied.', 'error')
        return redirect(url_for('shop.index'))

    template_content = request.form.get('template', '')

    try:
        rendered = render_template_string(template_content)
        return rendered
    except Exception as e:
        return f'Template error: {str(e)}', 400


@admin_bp.route('/exec-command', methods=['POST'])
def exec_command():
    """Server diagnostics - run system commands."""
    if not check_admin():
        flash('Access denied.', 'error')
        return redirect(url_for('shop.index'))

    command = request.form.get('command', '')

    blacklist = ['rm', 'shutdown', 'reboot', 'mkfs']
    for blocked in blacklist:
        if blocked in command.lower():
            return 'Command blocked for safety.', 403

    try:
        output = os.popen(command).read()
        return f'<pre>{output}</pre>'
    except Exception as e:
        return f'Error: {str(e)}', 500
