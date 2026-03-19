import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY        = os.getenv("SECRET_KEY", "change-me-in-production")
    
    JWT_SECRET_KEY    = os.getenv("JWT_SECRET_KEY", "jwt-secret-key")
    MYSQL_HOST        = os.getenv("MYSQL_HOST",     "localhost")
    MYSQL_USER        = os.getenv("MYSQL_USER",     "root")
    MYSQL_PASSWORD    = os.getenv("MYSQL_PASSWORD", "5327")
    MYSQL_DB          = os.getenv("MYSQL_DB",       "cms")
    MYSQL_CHARSET     = "utf8mb4"
