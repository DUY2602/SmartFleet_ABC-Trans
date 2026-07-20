# SmartFleet_ABC-Trans

**Smart Fleet Management System** — A full-stack logistics platform built with FastAPI (backend), Flask (frontend), and Supabase (database).

## System Overview

This system manages the complete 5-phase logistics workflow:

1. **Order & Approval** — Create, validate, and approve transport orders.
2. **Payment Processing** — Handle payment transactions, invoicing, and financial reconciliation.
3. **Fleet Dispatch** — Assign vehicles and drivers to approved orders.
4. **Tracking & Execution** — Real-time GPS tracking, status updates, and trip monitoring.
5. **Finalize Payment & Reporting** — Complete financial settlement and generate operational reports.

## Project Structure

| Directory | Purpose |
|-----------|---------|
| `backend/` | FastAPI application — API layer, business logic, database models, and services |
| `frontend/` | Flask web application — UI routes, templates, static assets, and client-side logic |
| `requirements.txt` | Python dependencies for the entire project |
| `.env.example` | Environment variable template (Supabase URL, API keys, etc.) |

## Tech Stack

- **Backend:** Python, FastAPI, SQLAlchemy, Pydantic
- **Frontend:** Python, Flask, Jinja2, HTML/CSS/JS
- **Database:** Supabase (PostgreSQL)
- **Infrastructure:** Docker, Kubernetes (optional deployment)

## Getting Started

1. Clone the repository.
2. Copy `.env.example` to `.env` and fill in your credentials.
3. Install dependencies: `pip install -r requirements.txt`
4. Run the backend: `uvicorn backend.app.main:app --reload`
5. Run the frontend: `python -m frontend`