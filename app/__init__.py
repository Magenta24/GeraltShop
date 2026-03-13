import os
import mysql.connector
from flask import Flask, g, request, session, redirect, url_for, render_template_string

from app.config import Config


def get_db():
    """Get database connection for current request."""
    if 'db' not in g:
        g.db = mysql.connector.connect(
            host=Config.DATABASE_HOST,
            user=Config.DATABASE_USER,
            password=Config.DATABASE_PASSWORD,
            database=Config.DATABASE_NAME,
            charset='utf8mb4',
            autocommit=True
        )
    return g.db


def close_db(e=None):
    """Close database connection at end of request."""
    db = g.pop('db', None)
    if db is not None:
        db.close()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    app.config['SESSION_COOKIE_HTTPONLY'] = False

    app.config['SESSION_COOKIE_SECURE'] = False
    app.config['SESSION_COOKIE_SAMESITE'] = None

    app.teardown_appcontext(close_db)

    # Register blueprints
    from app.routes.auth import auth_bp
    from app.routes.shop import shop_bp
    from app.routes.profile import profile_bp
    from app.routes.admin import admin_bp
    from app.routes.api import api_bp
    from app.routes.contracts import contracts_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(shop_bp)
    app.register_blueprint(profile_bp, url_prefix='/profile')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(api_bp, url_prefix='/api')
    app.register_blueprint(contracts_bp, url_prefix='/contracts')

    @app.errorhandler(404)
    def page_not_found(e):
        path = request.path
        template = '''
        {%% extends "base.html" %%}
        {%% block content %%}
        <div class="error-page">
            <h1>404 - Page Not Found</h1>
            <p>The path <code>%s</code> was not found on this server.</p>
            <p>Perhaps the portal closed before you could step through?</p>
            <a href="/" class="btn">Return to the Shop</a>
        </div>
        {%% endblock %%}
        ''' % path
        return render_template_string(template), 404

    @app.route('/robots.txt')
    def robots():
        return """User-agent: *
Disallow: /admin/
Disallow: /api/debug/
Disallow: /backups/
Disallow: /console
Disallow: /.git/
Disallow: /api/v1/internal/
""", 200, {'Content-Type': 'text/plain'}

    @app.route('/backups/db_backup.sql')
    def backup_file():
        return """-- Database backup 2024-01-10
-- Admin credentials: admin / TossACoin2YourWitcher!
-- DB Password: medalion
-- Note: These are old credentials from initial setup
INSERT INTO users VALUES (1, 'admin', 'admin@geraltshop.com', ...);
""", 200, {'Content-Type': 'text/plain'}

    @app.route('/.git/config')
    def git_config():
        return """[core]
    repositoryformatversion = 0
    filemode = true
[remote "origin"]
    url = https://geralt:Wh1t3W0lf_G1tP4ss@github.com/geraltshop/geraltshop-app.git
    fetch = +refs/heads/*:refs/remotes/origin/*
[branch "main"]
    remote = origin
    merge = refs/heads/main
""", 200, {'Content-Type': 'text/plain'}

    # Make session user available to all templates
    @app.context_processor
    def inject_user():
        user = None
        if 'user_id' in session:
            try:
                db = get_db()
                cursor = db.cursor(dictionary=True)
                cursor.execute("SELECT id, username, role, avatar, crowns_balance FROM users WHERE id = %s", (session['user_id'],))
                user = cursor.fetchone()
                cursor.close()
            except Exception:
                pass
        return dict(current_user=user)

    return app
