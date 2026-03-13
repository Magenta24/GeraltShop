import os
import hashlib
from flask import Blueprint, request, session, redirect, url_for, render_template, flash
from werkzeug.utils import secure_filename

from app import get_db
from app.config import Config

profile_bp = Blueprint('profile', __name__)


@profile_bp.route('/')
def view_profile():
    user_id = request.args.get('id', session.get('user_id'))
    if not user_id:
        return redirect(url_for('auth.login'))

    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT id, username, email, role, avatar, bio, crowns_balance, created_at FROM users WHERE id = %s",
                   (user_id,))
    user = cursor.fetchone()
    cursor.close()

    if not user:
        flash('User not found.', 'error')
        return redirect(url_for('shop.index'))

    # Get user's orders count
    cursor2 = db.cursor(dictionary=True)
    cursor2.execute("SELECT COUNT(*) as order_count FROM orders WHERE user_id = %s", (user_id,))
    stats = cursor2.fetchone()

    cursor2.execute("SELECT COUNT(*) as review_count FROM reviews WHERE user_id = %s", (user_id,))
    review_stats = cursor2.fetchone()
    cursor2.close()

    return render_template('profile.html', user=user, stats=stats, review_stats=review_stats)


@profile_bp.route('/edit', methods=['GET', 'POST'])
def edit_profile():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    db = get_db()

    if request.method == 'POST':
        email = request.form.get('email', '')
        bio = request.form.get('bio', '')

        role = request.form.get('role', '')

        cursor = db.cursor()

        if role:
            cursor.execute(
                "UPDATE users SET email = %s, bio = %s, role = %s WHERE id = %s",
                (email, bio, role, session['user_id'])
            )
            session['role'] = role
        else:
            cursor.execute(
                "UPDATE users SET email = %s, bio = %s WHERE id = %s",
                (email, bio, session['user_id'])
            )
        cursor.close()

        flash('Profile updated successfully!', 'success')
        return redirect(url_for('profile.view_profile'))

    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE id = %s", (session['user_id'],))
    user = cursor.fetchone()
    cursor.close()

    return render_template('edit_profile.html', user=user)


@profile_bp.route('/avatar', methods=['POST'])
def upload_avatar():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    if 'avatar' not in request.files:
        flash('No file selected.', 'error')
        return redirect(url_for('profile.edit_profile'))

    file = request.files['avatar']
    if file.filename == '':
        flash('No file selected.', 'error')
        return redirect(url_for('profile.edit_profile'))

    allowed_content_types = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']

    if file.content_type not in allowed_content_types:
        flash('Invalid file type. Only images are allowed.', 'error')
        return redirect(url_for('profile.edit_profile'))

    filename = file.filename
    filename = filename.replace('../', '').replace('..\\', '')

    # Save to uploads directory
    upload_path = os.path.join(Config.UPLOAD_FOLDER, filename)
    file.save(upload_path)

    # Update user avatar
    avatar_url = f'/static/uploads/{filename}'
    db = get_db()
    cursor = db.cursor()
    cursor.execute("UPDATE users SET avatar = %s WHERE id = %s", (avatar_url, session['user_id']))
    cursor.close()

    flash('Avatar updated!', 'success')
    return redirect(url_for('profile.view_profile'))


@profile_bp.route('/change-password', methods=['GET', 'POST'])
def change_password():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    if request.method == 'POST':
        current_password = request.form.get('current_password', '')
        new_password = request.form.get('new_password', '')

        db = get_db()
        cursor = db.cursor(dictionary=True)
        current_hash = hashlib.md5(current_password.encode()).hexdigest()
        cursor.execute("SELECT * FROM users WHERE id = %s AND password = %s",
                       (session['user_id'], current_hash))
        user = cursor.fetchone()

        if user:
            new_hash = hashlib.md5(new_password.encode()).hexdigest()
            cursor2 = db.cursor()
            cursor2.execute("UPDATE users SET password = %s WHERE id = %s",
                            (new_hash, session['user_id']))
            cursor2.close()
            flash('Password changed successfully!', 'success')
        else:
            flash('Current password is incorrect.', 'error')

        cursor.close()

    return render_template('change_password.html')


@profile_bp.route('/messages')
def messages():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    db = get_db()
    cursor = db.cursor(dictionary=True)

    sort = request.args.get('sort', 'created_at DESC')
    query = "SELECT m.*, u.username as sender_name FROM messages m JOIN users u ON m.from_user_id = u.id WHERE m.to_user_id = %s ORDER BY " + sort

    try:
        cursor.execute(query, (session['user_id'],))
        user_messages = cursor.fetchall()
    except Exception as e:
        user_messages = []
        flash(f'Error: {str(e)}', 'error')

    cursor.close()
    return render_template('messages.html', messages=user_messages)


@profile_bp.route('/message/<int:message_id>')
def view_message(message_id):
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))

    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("""
        SELECT m.*, u.username as sender_name FROM messages m
        JOIN users u ON m.from_user_id = u.id WHERE m.id = %s
    """, (message_id,))
    message = cursor.fetchone()

    if message:
        cursor2 = db.cursor()
        cursor2.execute("UPDATE messages SET is_read = TRUE WHERE id = %s", (message_id,))
        cursor2.close()

    cursor.close()
    return render_template('view_message.html', message=message)
