
# CRM App Template

A Customer Relationship Management (CRM) application with customer management, invoice generation, and PDF export capabilities.

## Features

- 🔐 **Authentication System**: Secure login/logout
- 👥 **Customer Management**: Complete CRUD operations
- 📄 **Invoice Management**: Create, view, and manage invoices
- 📑 **PDF Generation**: Export invoices as PDF documents
- 🗄️ **Database**: PostgreSQL with proper schema design
- ✅ **Testing**: Comprehensive unit and integration tests

## Tech Stack

- **Backend**: Python + FastAPI
- **Database**: PostgreSQL
- **PDF Generation**: ReportLab
- **Testing**: Pytest
- **API Documentation**: Auto-generated with FastAPI

## Quick Start

### Prerequisites
- Python 3.9+
- PostgreSQL 14+

### Installation

1. **Create Virtual Environment:**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. **Install Dependencies:**
```bash
pip install -r requirements.txt
```

3. **Configure Environment:**
```bash
cp .env.example .env
# Edit .env with your database credentials
```

4. **Initialize Database:**
```bash
python scripts/init_db.py
```

5. **Run Application:**
```bash
uvicorn main:app --reload --port 8000
```

6. **Run Tests:**
```bash
pytest tests/ -v --cov=src
```

## Project Structure

```
.
├── src/
│   ├── routes/          # API endpoints
│   │   ├── auth.py      # Authentication
│   │   ├── customers.py # Customer CRUD
│   │   └── invoices.py  # Invoice management
│   ├── models/          # Pydantic models
│   ├── services/        # Business logic
│   │   └── pdf_generator.py  # PDF generation
│   └── utils/           # Utilities
├── tests/               # Test suite
├── scripts/             # Database scripts
├── main.py              # Application entry
└── .env.example         # Environment template
```

## API Endpoints

### Authentication
- `POST /api/auth/login` - User login
- `POST /api/auth/logout` - User logout
- `GET /api/auth/me` - Get current user

### Customers
- `GET /api/customers` - List all customers
- `GET /api/customers/{id}` - Get customer by ID
- `POST /api/customers` - Create new customer
- `PUT /api/customers/{id}` - Update customer
- `DELETE /api/customers/{id}` - Delete customer

### Invoices
- `GET /api/invoices` - List all invoices
- `GET /api/invoices/{id}` - Get invoice by ID
- `POST /api/invoices` - Create new invoice
- `GET /api/invoices/{id}/pdf` - Generate PDF for invoice

## Database Schema

### Users Table
```sql
- id (UUID, Primary Key)
- email (VARCHAR, Unique)
- password_hash (VARCHAR)
- full_name (VARCHAR)
- created_at (TIMESTAMP)
```

### Customers Table
```sql
- id (UUID, Primary Key)
- name (VARCHAR)
- email (VARCHAR)
- phone (VARCHAR)
- company (VARCHAR)
- address (TEXT)
- created_at (TIMESTAMP)
- updated_at (TIMESTAMP)
```

### Invoices Table
```sql
- id (UUID, Primary Key)
- invoice_number (VARCHAR, Unique)
- customer_id (UUID, Foreign Key)
- amount (DECIMAL)
- tax (DECIMAL)
- total (DECIMAL)
- status (VARCHAR)
- issue_date (DATE)
- due_date (DATE)
- items (JSONB)
- notes (TEXT)
- created_at (TIMESTAMP)
```

## API Documentation

Once running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Testing

Run the full test suite:
```bash
pytest tests/ -v --cov=src --cov-report=html
```

Test coverage report will be in `htmlcov/index.html`

## Environment Variables

See `.env.example` for all configuration options:
- Database connection settings
- JWT authentication secrets
- PDF generation settings

## Development

### Adding New Features

1. **Add Route**: Create endpoint in `src/routes/`
2. **Add Model**: Define Pydantic model in `src/models/`
3. **Add Service**: Implement business logic in `src/services/`
4. **Add Tests**: Write tests in `tests/`

### Code Quality

```bash
# Format code
black src/ tests/

# Lint
pylint src/

# Type checking
mypy src/
```

## Production Deployment

1. Set `DEBUG=False` in environment
2. Use production database credentials
3. Set strong JWT secret
4. Enable HTTPS
5. Configure proper CORS settings
6. Set up monitoring and logging
7. Use gunicorn or uvicorn workers

Example production command:
```bash
gunicorn main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

## Next Steps

- [ ] Add email notifications for invoices
- [ ] Implement payment tracking
- [ ] Add customer activity timeline
- [ ] Create sales dashboard
- [ ] Add multi-user support with roles
- [ ] Implement invoice templates
- [ ] Add recurring invoices
- [ ] Export data to Excel/CSV

## License

MIT
