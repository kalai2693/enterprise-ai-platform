# Multi-Tenant Enterprise AI Operations & Knowledge Platform

## 1. Project Overview

A backend platform for enterprise knowledge management, document processing, AI-powered question answering, integrations, webhooks, and approval workflows.

The application uses tenant-based data separation, JWT authentication, role-based access control, PostgreSQL, vector search, and background processing.

## 2. Technology Stack

- Python and FastAPI
- PostgreSQL and SQLAlchemy
- Alembic database migrations
- pgvector for vector embeddings
- MongoDB
- Qdrant
- Redis and Celery
- Ollama for local LLM inference
- Docker and Docker Compose
- JWT authentication
- Pytest

## 3. Implemented Features

### Multi-Tenant Management
- Tenant management APIs.
- Tenant-specific user management.
- Tenant-filtered document retrieval.
- Tenant-level data separation.

### Authentication and Authorization
- JWT-based authentication.
- User login and profile endpoints.
- Role-based access control.
- Admin, Manager, and User roles.
- Protected API endpoints.

### Document Management
- PDF, TXT, and DOCX uploads.
- File validation and size restrictions.
- Tenant-specific document storage.
- Document listing.
- Text extraction.
- OCR processing for scanned PDFs.
- Document chunking and embeddings.

### AI-Powered Knowledge Retrieval
- Vector-based document search.
- PostgreSQL keyword search.
- Combined vector and keyword retrieval.
- Tenant-filtered retrieval.
- Retrieval-Augmented Generation (RAG).
- Context-based AI responses.
- Source references in responses.

### AI Agent and Guardrails
- Enterprise Knowledge Agent.
- Document-based question answering.
- Input validation.
- Prompt-injection protection.
- Source information returned with answers.

### Connector Integration
- Connector registration and management.
- Mock connector provider.
- Salesforce connector implementation.
- OAuth authentication support.
- Connector record synchronization.
- Pagination utilities.
- Retry handling utilities.

Note: Live Salesforce integration requires valid Salesforce credentials and has not been verified as an end-to-end production integration.

### Webhook Management
- Webhook signature verification.
- Event validation.
- Duplicate event protection.
- Background event processing.

### Approval Workflow
- Approval request creation.
- Approval request listing.
- Approval decisions.
- Tenant-filtered approval access.
- Protection against self-approval.
- Prevention of repeated decisions.

## 4. API Documentation

After starting the application, open:

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- Health check: http://127.0.0.1:8000/health

Main API groups include:

- Tenants
- Users
- Authentication
- Profile
- Admin
- Documents
- RAG
- AI Agents
- Connectors
- Approvals
- Webhooks

## 5. Running the Project

### Prerequisites

- Python
- Docker Desktop
- Docker Compose
- Ollama with the configured model available

### Setup

Clone the repository:

```bash
git clone https://github.com/kalai2693/enterprise-ai-platform.git
cd enterprise-ai-platform
```

Create and configure the environment file:

```bash
copy .env.example .env
```

Update the environment variables in `.env` according to your local configuration.

Build and start the services:

```bash
docker compose up --build -d
```

Check running containers:

```bash
docker compose ps
```

Check application health:

```text
http://127.0.0.1:8000/health
```

Database migrations should be applied using the project's configured Alembic environment before using the application.

## 6. Running Tests

Activate the Python virtual environment and run:

```bash
pytest -q
```

The project test suite previously completed successfully with:

**49 passed in 13.73 seconds**

This is the recorded test result at the time of project verification.

## 7. Security Considerations

- JWT-based authentication.
- Role-based authorization.
- Tenant filtering in document retrieval.
- Input validation and prompt-injection guardrails.
- Webhook HMAC signature verification.
- Duplicate webhook event protection.
- Environment-based configuration for secrets.

Production deployment should additionally include comprehensive tenant-isolation testing, secret management, monitoring, rate limiting, and security reviews.

## 8. Current Scope and Limitations

This repository contains a working backend implementation and core enterprise AI workflows.

The following areas require additional implementation or production validation:

- Live integration testing with external Salesforce credentials.
- Additional enterprise connectors.
- Comprehensive cross-tenant security testing.
- Advanced hybrid search ranking and reranking.
- Formal RAG evaluation using a golden-question dataset.
- Multi-agent orchestration.
- Production AWS deployment and monitoring.
- Frontend user interface.
- Additional security and performance testing.

## 9. Repository

GitHub:

https://github.com/kalai2693/enterprise-ai-platform

## 10. Project Summary

The platform demonstrates a multi-tenant enterprise backend with document ingestion, OCR, vector and keyword retrieval, RAG-based question answering, AI guardrails, connector functionality, webhook processing, and approval workflows.

It provides a foundation for further development into a production-ready enterprise AI operations and knowledge platform.


