# AgriConnect - Docker Setup Guide

Quick setup guide to run the entire AgriConnect BNPL platform using Docker.

## Prerequisites

- [Docker](https://docs.docker.com/get-docker/) installed
- [Docker Compose](https://docs.docker.com/compose/install/) installed

## Quick Start (One Command!)

```bash
# Clone/download the project, then run:
docker-compose up --build
```

That's it! Wait for all services to start, then access:

| Service | URL |
|---------|-----|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |

## Services

The docker-compose setup includes:

1. **PostgreSQL Database** (port 5432)
   - User: `postgres`
   - Password: `postgres123`
   - Database: `bnpl`

2. **FastAPI Backend** (port 8000)
   - Python 3.11
   - Auto-reloads on code changes

3. **Next.js Frontend** (port 3000)
   - Node.js 20
   - Auto-reloads on code changes

## Common Commands

```bash
# Start all services
docker-compose up

# Start in background (detached mode)
docker-compose up -d

# Rebuild containers (after dependency changes)
docker-compose up --build

# Stop all services
docker-compose down

# Stop and remove volumes (reset database)
docker-compose down -v

# View logs
docker-compose logs -f

# View logs for specific service
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f db
```

## First Time Setup

After starting the containers, create an admin account:

```bash
# Connect to the database
docker-compose exec db psql -U postgres -d bnpl

# Run this SQL to create admin:
INSERT INTO admins (username, password, email)
VALUES ('admin', 'admin123', 'admin@agriconnect.com');

# Exit psql
\q
```

## Default Accounts

After setup, use these credentials:

| Role | Username | Password |
|------|----------|----------|
| Admin | admin | admin123 |

New farmers/suppliers need admin approval after signup.

## Troubleshooting

### Port already in use
```bash
# Check what's using the port
lsof -i :3000
lsof -i :8000

# Kill the process or change ports in docker-compose.yml
```

### Database connection issues
```bash
# Restart just the database
docker-compose restart db

# Check database logs
docker-compose logs db
```

### Frontend not loading
```bash
# Rebuild frontend container
docker-compose up --build frontend
```

### Reset everything
```bash
# Stop containers and remove volumes
docker-compose down -v

# Rebuild fresh
docker-compose up --build
```

## Development

Code changes are automatically detected:
- **Backend**: Uvicorn auto-reloads on Python file changes
- **Frontend**: Next.js hot-reloads on file changes

## Project Structure

```
agriconnect/
├── docker-compose.yml      # Docker orchestration
├── agriconnect-app/        # Next.js Frontend
│   ├── Dockerfile
│   └── src/
└── newfyp/                 # FastAPI Backend
    ├── Dockerfile
    └── app/
```

## Environment Variables

### Backend (set in docker-compose.yml)
- `DATABASE_URL`: PostgreSQL connection string

### Frontend (set in docker-compose.yml)
- `NEXT_PUBLIC_API_URL`: Backend API URL

## Support

For issues, check the logs first:
```bash
docker-compose logs -f
```
