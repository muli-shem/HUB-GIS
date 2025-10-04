#!/bin/bash

# Wait for database to be ready
echo "Waiting for database..."
while ! nc -z db 5432; do
  sleep 0.1
done
echo "Database started"

# Run migrations
echo "Running migrations..."
python manage.py migrate

# Create superuser if it doesn't exist
echo "Creating superuser..."
python manage.py shell << EOF
from django.contrib.auth import get_user_model
User = get_user_model()
if not User.objects.filter(email='admin@estatehub.com').exists():
    User.objects.create_superuser(
        email='admin@estatehub.com',
        password='admin123',
        first_name='Admin',
        last_name='User',
        role='admin'
    )
    print('Superuser created')
else:
    print('Superuser already exists')
EOF

# Load initial data if needed
echo "Loading initial data..."
python manage.py loaddata fixtures/initial_data.json 2>/dev/null || echo "No fixtures to load"

# Start the application
echo "Starting application..."
exec "$@"
