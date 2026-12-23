# AI-Based Comment-to-Ticket System for Automated Support Management

## Project Overview

This project is an AI-based support management application developed as part of a Bachelor's thesis. It analyses user comments, identifies relevant information and helps convert comments into structured support tickets.

## Main Features

- User authentication and access management
- Comment submission and management
- AI-based comment classification
- Sentiment and priority analysis
- Confidence score assessment
- AI-generated ticket titles and suggested replies
- Automatic support ticket creation
- Ticket status and priority management
- Dashboard and application settings

## Technologies Used

### Frontend
- HTML
- CSS
- JavaScript

### Backend
- Python
- FastAPI
- Uvicorn
- SQLAlchemy

### Database
- PostgreSQL

### AI Integration
- Groq API
- GPT-OSS-20B model

## Project Structure

- `backend/` – Backend application, API routes, database models and AI integration.
- `frontend/` – Frontend application containing HTML, CSS and JavaScript files.
- `README.md` – Project documentation.

## System Architecture

The application follows a client-server architecture. The frontend communicates with the FastAPI backend, which handles application logic, database operations and communication with the external AI service. PostgreSQL is used to store application data.

## Running the Application

The application is designed to run in a local development environment.

The backend requires Python, PostgreSQL and the necessary environment configuration. The frontend can be opened using a local development server.

Refer to the project configuration and source files for the required setup instructions.

## Project Purpose

The system demonstrates how artificial intelligence can support comment analysis, classification and automated support ticket management.

## Author

**Ahammad Yazeen**

Bachelor's Thesis Project  
Informatics Systems  
Vytautas Magnus University  
2026
