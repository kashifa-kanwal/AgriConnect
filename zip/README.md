# AgriConnect - Agricultural BNPL Platform

AgriConnect is a comprehensive Buy Now, Pay Later (BNPL) platform designed specifically for the agricultural sector in Pakistan. It bridges the gap between Farmers and Suppliers, enabling farmers to purchase essential agricultural inputs on credit while ensuring suppliers receive guaranteed payments.

## Features

### Farmer Portal
- **Dashboard**: Overview of credit limit, active orders, and upcoming installments
- **Product Catalog**: Browse and purchase seeds, fertilizers, and machinery
- **BNPL Checkout**: Flexible installment plans tailored to crop cycles
- **Order Tracking**: Real-time status of orders and deliveries
- **Insurance**: Crop and livestock insurance policies
- **Urdu Support**: Fully localized interface for accessibility

### Supplier Portal
- **Inventory Management**: Add, update, and manage product listings
- **Order Management**: Process incoming orders and track fulfillment
- **Financial Analytics**: Track revenue, sales trends, and pending payments
- **KYC Verification**: Secure business verification process

### Admin Portal
- **User Management**: Approve/Reject Farmer and Supplier registrations
- **KYC Verification**: Review and verify user documents
- **Risk & Credit Management**: Risk scoring and credit limit management with audit trails
- **Blacklist Management**: Manage defaulting users with category-based blacklisting
- **System Analytics**: Monitor platform performance and metrics

## Technology Stack

- **Frontend**: Next.js 14, TailwindCSS, TypeScript
- **Backend**: FastAPI (Python), SQLAlchemy
- **Database**: PostgreSQL
- **Authentication**: JWT (JSON Web Tokens)
- **Containerization**: Docker & Docker Compose

---

## Quick Start with Docker (Recommended)

The easiest way to run AgriConnect is using Docker. This will automatically set up the database, run migrations, and start all services.

### Prerequisites
- [Docker](https://docs.docker.com/get-docker/) installed
- [Docker Compose](https://docs.docker.com/compose/install/) installed

### Steps

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd agriconnect
   ```

2. **Start all services**
   ```bash
   docker-compose up --build
   ```

3. **Access the application**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

4. **Default Login Credentials**

   | Role | Username | Password |
   |------|----------|----------|
   | Admin | admin | adminpassword |
   | Farmer | ahmed_farmer | farmer123 |
   | Supplier | ali_seeds | supplier123 |

### Docker Commands

```bash
# Start services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down

# Reset database (removes all data)
docker-compose down -v
docker-compose up --build

# Rebuild specific service
docker-compose up --build backend
docker-compose up --build frontend
```

---

## Manual Setup (Development)

### Prerequisites
- Node.js 18+ & npm
- Python 3.11+
- PostgreSQL 14+

### Database Setup

1. **Create PostgreSQL database**
   ```bash
   createdb bnpl
   ```

2. **Run migrations** (tables are auto-created by SQLAlchemy)

### Backend Setup

1. **Navigate to backend directory**
   ```bash
   cd newfyp
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set environment variables**
   ```bash
   export DATABASE_URL="postgresql://username@localhost:5432/bnpl"
   ```

5. **Initialize database**
   ```bash
   python scripts/init_db.py
   ```

6. **Run the server**
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

### Frontend Setup

1. **Navigate to frontend directory**
   ```bash
   cd agriconnect-app
   ```

2. **Install dependencies**
   ```bash
   npm install
   ```

3. **Set environment variables**
   ```bash
   export NEXT_PUBLIC_API_URL="http://localhost:8000"
   ```

4. **Run development server**
   ```bash
   npm run dev
   ```

---

## Project Structure

```
agriconnect/
├── agriconnect-app/          # Next.js Frontend
│   ├── src/
│   │   ├── app/              # App router pages
│   │   │   ├── admin/        # Admin portal pages
│   │   │   ├── farmer/       # Farmer portal pages
│   │   │   ├── supplier/     # Supplier portal pages
│   │   │   └── login/        # Authentication pages
│   │   ├── lib/              # Utilities and contexts
│   │   └── types/            # TypeScript types
│   ├── Dockerfile
│   └── package.json
│
├── newfyp/                   # FastAPI Backend
│   ├── app/
│   │   ├── routes/           # API endpoints
│   │   ├── models.py         # SQLAlchemy models
│   │   ├── schemas.py        # Pydantic schemas
│   │   ├── auth.py           # Authentication logic
│   │   └── main.py           # Application entry
│   ├── scripts/
│   │   ├── init_db.py        # Database initialization
│   │   └── start.sh          # Docker startup script
│   ├── Dockerfile
│   └── requirements.txt
│
├── docker-compose.yml        # Docker orchestration
└── README.md
```

## API Documentation

Once the backend is running, access the interactive API docs:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Environment Variables

### Backend
| Variable | Description | Default |
|----------|-------------|---------|
| DATABASE_URL | PostgreSQL connection string | postgresql://postgres:postgres123@db:5432/bnpl |
| SECRET_KEY | JWT secret key | (auto-generated) |

### Frontend
| Variable | Description | Default |
|----------|-------------|---------|
| NEXT_PUBLIC_API_URL | Backend API URL | http://localhost:8000 |

## License

Proprietary software. All rights reserved.
