release: python manage.py migrate --noinput
web: gunicorn superapp.wsgi --bind 0.0.0.0:$PORT --workers 2
