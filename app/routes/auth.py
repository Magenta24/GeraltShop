import hashlib
import time
import os
from flask import Blueprint, request, session, redirect, url_for, render_template, flash, make_response

from app import get_db

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')

        db = get_db()
        cursor = db.cursor(dictionary=True)
        query = "SELECT * FROM users WHERE username = '%s' AND password = '%s'" % (
            username, hashlib.md5(password.encode()).hexdigest()
        )
        try:
            cursor.execute(query)
            user = cursor.fetchone()
            cursor.close()

            if user:
                session['user_id'] = user['id']
                session['username'] = user['username']
                session['role'] = user['role']

                resp = make_response(redirect(url_for('shop.index')))
                resp.set_cookie('user_role', user['role'])
                resp.set_cookie('user_id', str(user['id']))
                return resp
            else:
                flash('Invalid credentials. The path demands precision, witcher.', 'error')
        except Exception as e:
            flash(f'Database error: {str(e)}', 'error')

    return render_template('login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '')
        email = request.form.get('email', '')
        password = request.form.get('password', '')
        bio = request.form.get('bio', '')

        password_hash = hashlib.md5(password.encode()).hexdigest()

        db = get_db()
        cursor = db.cursor()
        try:
            cursor.execute(
                "INSERT INTO users (username, email, password, bio) VALUES (%s, %s, %s, %s)",
                (username, email, password_hash, bio)
            )
            cursor.close()
            flash('Account created! Welcome to the Path, witcher.', 'success')
            return redirect(url_for('auth.login'))
        except Exception as e:
            flash(f'Registration failed: {str(e)}', 'error')

    return render_template('register.html')


@auth_bp.route('/logout')
def logout():
    session.clear()
    resp = make_response(redirect(url_for('shop.index')))
    resp.delete_cookie('user_role')
    resp.delete_cookie('user_id')
    return resp


@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email', '')

        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()

        if user:
            timestamp = int(time.time())
            token = hashlib.md5(f"{user['username']}{timestamp}".encode()).hexdigest()

            cursor2 = db.cursor()
            cursor2.execute(
                "UPDATE users SET reset_token = %s, reset_token_expiry = DATE_ADD(NOW(), INTERVAL 1 HOUR) WHERE id = %s",
                (token, user['id'])
            )
            cursor2.close()

            flash(f'Password reset link: /reset-password?token={token} (In production this would be emailed)', 'info')
        else:
            flash('No account found with that email address.', 'error')

        cursor.close()

    return render_template('forgot_password.html')


@auth_bp.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    token = request.args.get('token', '')

    if request.method == 'POST':
        token = request.form.get('token', '')
        new_password = request.form.get('password', '')

        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE reset_token = %s AND reset_token_expiry > NOW()", (token,))
        user = cursor.fetchone()

        if user:
            password_hash = hashlib.md5(new_password.encode()).hexdigest()
            cursor2 = db.cursor()
            cursor2.execute(
                "UPDATE users SET password = %s, reset_token = NULL WHERE id = %s",
                (password_hash, user['id'])
            )
            cursor2.close()
            flash('Password reset successful! The winds of change blow in your favor.', 'success')
            return redirect(url_for('auth.login'))
        else:
            flash('Invalid or expired token.', 'error')

        cursor.close()

    return render_template('reset_password.html', token=token)
