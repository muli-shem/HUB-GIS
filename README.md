# EstateHub - Real Estate Platform Backend

A comprehensive Django-based real estate platform with geospatial features, real-time messaging, payment processing, and booking management.

## Features

- **User Management**: Multi-role authentication (Admin, Agent, Seller, Buyer)
- **Property Management**: CRUD operations with PostGIS geospatial support
- **Payment Processing**: Stripe, PayPal, and M-Pesa integration
- **Real-time Messaging**: WebSocket-based chat system
- **Booking System**: Property viewing appointments with conflict detection
- **Commission Management**: Agent commission tracking and payouts
- **Notifications**: Real-time push notifications
- **Media Management**: Cloudinary integration for images and videos

## Tech Stack

- **Backend**: Django 4.2, Django REST Framework
- **Database**: PostgreSQL with PostGIS extension
- **Cache/Queue**: Redis, Celery
- **Real-time**: Django Channels, WebSockets
- **File Storage**: Cloudinary
- **Payment**: Stripe, PayPal, M-Pesa APIs
- **Deployment**: Docker, Docker Compose, Nginx

## Quick Start with Docker

1. **Clone the repository**
   \`\`\`bash
   git clone <repository-url>
   cd estatehub-backend
   \`\`\`

2. **Environment Setup**
   \`\`\`bash
   cp .env.example .env
   # Edit .env with your configuration
   \`\`\`

3. **Run with Docker Compose**
   \`\`\`bash
   docker-compose up -d --build
   \`\`\`

4. **Create sample data**
   \`\`\`bash
   docker-compose exec web python scripts/setup_database.py
   \`\`\`

5. **Access the application**
   - API: http://localhost:8000/api/v1/
   - Admin: http://localhost:8000/admin/
   - API Docs: http://localhost:8000/api/docs/

## Development Setup

1. **Install dependencies**
   \`\`\`bash
   pip install -r requirements.txt
   \`\`\`

2. **Database setup**
   \`\`\`bash
   python manage.py migrate
   python manage.py createsuperuser
   \`\`\`

3. **Run development server**
   \`\`\`bash
   python manage.py runserver
   \`\`\`

4. **Run Celery worker (separate terminal)**
   \`\`\`bash
   celery -A estatehub worker --loglevel=info
   \`\`\`

## API Endpoints

### Authentication
- `POST /api/v1/auth/register/` - User registration
- `POST /api/v1/auth/login/` - User login
- `POST /api/v1/auth/refresh/` - Token refresh
- `POST /api/v1/auth/logout/` - User logout

### Properties
- `GET /api/v1/properties/` - List properties
- `POST /api/v1/properties/` - Create property
- `GET /api/v1/properties/{id}/` - Property details
- `GET /api/v1/properties/nearby/` - Find nearby properties

### Bookings
- `GET /api/v1/bookings/` - List bookings
- `POST /api/v1/bookings/` - Create booking
- `POST /api/v1/bookings/{id}/confirm/` - Confirm booking

### Payments
- `POST /api/v1/payments/stripe/create/` - Create Stripe payment
- `POST /api/v1/payments/paypal/create/` - Create PayPal payment
- `GET /api/v1/payments/wallet/` - Get wallet balance

## Environment Variables

See `.env.example` for all required environment variables.

## Deployment

### Production Deployment

1. **Set environment variables**
2. **Run with Docker Compose**
   \`\`\`bash
   docker-compose -f docker-compose.yml up -d
   \`\`\`

### Health Checks

- Health endpoint: `GET /health/`
- Database connectivity and service status

## Testing

\`\`\`bash
python manage.py test
\`\`\`

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

This project is licensed under the MIT License.
