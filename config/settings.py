import os
from dotenv import load_dotenv

# Określamy ścieżkę do pliku .env (który leży w głównym katalogu projektu)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
dotenv_path = os.path.join(BASE_DIR, '.env')

# Ładujemy zmienne z pliku .env
load_dotenv(dotenv_path)

# Pobieramy zmienną PRODUCTION (domyślnie 'false')
production_env = os.getenv('PRODUCTION', 'false').lower()

# Sprawdzamy, czy to prawda (obsługuje: true, 1, t)
is_production = production_env in ('true', '1', 't')

# Ustawiamy odpowiedni moduł ustawień
if is_production:
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.production')
else:
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.development')