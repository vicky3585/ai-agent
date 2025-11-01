
# SaaS Starter Template

A production-ready SaaS starter template with authentication, billing, and database integration.

## Tech Stack

**Backend:**
- Node.js + Express
- PostgreSQL database
- JWT authentication
- Stripe integration (placeholder)

**Frontend:**
- React + Vite
- Modern UI components
- Responsive design

**DevOps:**
- Docker & Docker Compose
- Jest/Pytest tests
- Environment configuration

## Quick Start

### Prerequisites
- Node.js 18+
- PostgreSQL 14+
- Docker (optional)

### Setup

1. **Clone and Install:**
```bash
npm install
cd frontend && npm install && cd ..
```

2. **Configure Environment:**
```bash
cp .env.example .env
# Edit .env with your credentials
```

3. **Database Setup:**
```bash
# Create database
createdb saas_starter

# Run migrations
npm run migrate
```

4. **Start Development:**
```bash
# Start backend (port 3000)
npm run dev

# Start frontend (port 5173)
cd frontend && npm run dev
```

5. **Run Tests:**
```bash
npm test
```

## Project Structure

```
.
├── backend/
│   ├── src/
│   │   ├── routes/          # API routes
│   │   ├── models/          # Database models
│   │   ├── middleware/      # Express middleware
│   │   ├── services/        # Business logic
│   │   └── utils/           # Utilities
│   ├── tests/               # Backend tests
│   └── server.js            # Entry point
├── frontend/
│   ├── src/
│   │   ├── components/      # React components
│   │   ├── pages/           # Page components
│   │   ├── services/        # API services
│   │   └── utils/           # Utilities
│   └── tests/               # Frontend tests
├── docker-compose.yml       # Docker setup
└── .env.example             # Environment template
```

## Features

### Authentication
- User registration and login
- JWT token-based auth
- Password hashing
- Protected routes

### Billing (Stub)
- Stripe integration placeholder
- Subscription management skeleton
- Payment webhook handlers

### Database
- PostgreSQL with proper migrations
- User and subscription models
- Connection pooling

### Testing
- Unit tests with Jest
- API endpoint tests
- 80%+ code coverage target

## API Endpoints

### Auth
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login user
- `GET /api/auth/me` - Get current user

### Users
- `GET /api/users/profile` - Get user profile
- `PUT /api/users/profile` - Update profile

### Billing (Placeholder)
- `POST /api/billing/create-checkout` - Create Stripe checkout
- `POST /api/billing/webhook` - Stripe webhook handler

## Environment Variables

See `.env.example` for all required environment variables:
- Database credentials
- JWT secret
- Stripe keys (optional)
- Email service config (optional)

## Deployment

### Docker
```bash
docker-compose up --build
```

### Production
1. Set NODE_ENV=production
2. Configure production database
3. Set up proper secrets management
4. Enable SSL/HTTPS
5. Configure CDN for static assets

## Next Steps

1. **Customize Authentication:**
   - Add OAuth providers (Google, GitHub)
   - Implement password reset flow
   - Add email verification

2. **Implement Billing:**
   - Connect real Stripe account
   - Add subscription tiers
   - Create billing dashboard

3. **Enhance Features:**
   - Add user dashboard
   - Implement team/organization support
   - Add admin panel

4. **Production Hardening:**
   - Set up monitoring (e.g., Sentry)
   - Configure rate limiting
   - Add comprehensive logging
   - Set up CI/CD pipeline

## License

MIT
