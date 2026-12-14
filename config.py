import os
class Config:
    MYSQL_HOST = os.getenv('MYSQLHOST', 'localhost')
    MYSQL_USER = os.getenv('MYSQLUSER', 'root')
    MYSQL_PASSWORD = os.getenv('MYSQLPASSWORD', '')
    MYSQL_DB = os.getenv('MYSQLDATABASE', 'faculty_leave')
    MYSQL_PORT = int(os.getenv('MYSQLPORT', 3306))
    SECRET_KEY = os.getenv(
        'SECRET_KEY')
    BASE_DIR = os.path.abspath(
        os.path.dirname(__file__)
    )
    UPLOAD_FOLDER = os.path.join(
        BASE_DIR,
        'uploads'
    )
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024