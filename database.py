import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base

def load_env():
    if os.path.exists('.env'):
        with open('.env', encoding='utf-8') as f:
            for line in f:
                if '=' in line and not line.startswith('#'):
                    k, v = line.strip().split('=', 1)
                    os.environ.setdefault(k, v.strip('"'))

load_env()

ADMIN_DB_URL = os.getenv('ADMIN_DB_URL', 'postgresql+psycopg2://postgres:1234@localhost:5432/service_center_db')
APP_DB_URL = os.getenv('APP_DB_URL', 'postgresql+psycopg2://sc_app_user:sc_app_pass@localhost:5432/service_center_db')

engine_admin = create_engine(ADMIN_DB_URL, echo=False)
engine_app = create_engine(APP_DB_URL, echo=False)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine_app)
Base = declarative_base()
