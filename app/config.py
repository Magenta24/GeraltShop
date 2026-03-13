import os


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'wind_is_howling')
    JWT_SECRET = os.environ.get('JWT_SECRET', 'igni_aard_yrden')
    DATABASE_HOST = os.environ.get('DATABASE_HOST', 'localhost')
    DATABASE_USER = os.environ.get('DATABASE_USER', 'witcher')
    DATABASE_PASSWORD = os.environ.get('DATABASE_PASSWORD', 'medalion')
    DATABASE_NAME = os.environ.get('DATABASE_NAME', 'geraltshop')
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB

    BACKUP_PATH = '/app/backups'
