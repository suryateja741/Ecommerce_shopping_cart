import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'e-commerce-shopping-cart-very-secret-key-12345'
    
    # Get absolute path to the directory containing this config file
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    
    # Database configuration
    DB_DIR = os.path.join(BASE_DIR, 'database')
    if not os.path.exists(DB_DIR):
        os.makedirs(DB_DIR)
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(DB_DIR, 'ecommerce.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Upload folder configuration
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER)
    
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # Max 5MB upload
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp', 'gif'}
