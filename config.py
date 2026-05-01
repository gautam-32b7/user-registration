import os

from dotenv import load_dotenv

load_dotenv() # loads the .env files

DATABASE_URL = os.getenv('DATABASE_URL')