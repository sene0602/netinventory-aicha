import os

class Config:
    SECRET_KEY = 'netinventory-aicha-secret-2026'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'mysql+pymysql://aicha:aicha123@127.0.0.1:3307/netinventory'
    SQLALCHEMY_TRACK_MODIFICATIONS = False