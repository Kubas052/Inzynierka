import os
from dotenv import load_dotenv
from pathlib import Path

# Ścieżka do głównego katalogu
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(os.path.join(BASE_DIR, '.env'))

# default = false
production = os.getenv('PRODUCTION', 'false').lower() in ('true', '1', 't')

if production:
    from .production import *
else:
    from .development import *