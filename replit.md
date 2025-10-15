# Multi-Vendor Campus Canteen Ordering System

## Overview
A fully functional Flask web application for campus canteen ordering with PostgreSQL database backend, complete user authentication, and role-based access control. The application allows students to browse vendors, view menus, add items to cart, and place orders with persistent data storage. Vendors can manage their menu items, and admins can oversee the entire system.

## Recent Changes
- **2025-10-15**: Complete database integration and authentication system
  - Integrated PostgreSQL database with SQLAlchemy ORM
  - Implemented secure user authentication with bcrypt password hashing
  - Created database models for User, Vendor, MenuItem, Order, and OrderItem
  - Added database initialization script with seed data
  - Implemented complete order workflow with database persistence
  - Updated all routes to use database instead of in-memory data
  - Added proper role-based access control and authorization
  - Created vendor CRUD operations for menu management
  - Implemented real order tracking for students
  - **Fixed type checker errors**: Added TYPE_CHECKING type stubs for SQLAlchemy models to resolve LSP diagnostics

- **2024-09-24**: Initial implementation of Multi-Vendor Campus Canteen Ordering System
  - Created Flask application with session-based cart management
  - Implemented Bootstrap-styled responsive design with food-themed styling
  - Added role-based authentication (Student/Vendor/Admin) with demo functionality
  - Created comprehensive dashboard system for all user types
  - Integrated stock food images throughout the application
  - Set up complete navigation flow between all pages

## Features Implemented
### Frontend (UI/UX)
- **Home Page**: Attractive food-themed landing page with vendor showcase and hero section
- **Vendor Pages**: Dynamic vendor listings with menu previews from database
- **Menu Pages**: Detailed menu displays with food images, descriptions, and pricing
- **Shopping Cart**: Session-based cart with order summary and checkout functionality
- **Authentication**: Login/signup forms with secure password handling and validation
- **Dashboards**: Role-specific dashboards (Student, Vendor, Admin) with real data
- **Responsive Design**: Bootstrap 5 with custom CSS for mobile-friendly experience

### Backend (Full Implementation)
- **Database Models**:
  - User: Authentication and user management with password hashing
  - Vendor: Restaurant/food vendor information linked to users
  - MenuItem: Menu items with pricing and descriptions
  - Order: Customer orders with status tracking
  - OrderItem: Individual items within orders with quantities

- **Authentication System**:
  - Secure password hashing using Flask-Bcrypt
  - Role-based access control (Student, Vendor, Admin)
  - Session management with Flask-Session
  - Protected routes with user authorization

- **Order Management**:
  - Complete order placement workflow
  - Database persistence for all orders
  - Order history tracking for students
  - Order status updates (Pending, Preparing, Ready, Delivered)

- **Vendor Management**:
  - CRUD operations for menu items
  - Real-time menu updates stored in database
  - Automatic vendor profile creation on signup
  - Vendor dashboard with menu management

- **Admin Features**:
  - System-wide vendor oversight
  - Database-backed analytics and statistics
  - User and vendor management capabilities

## Project Architecture
```
├── app.py                 # Main Flask application with database models and routes
├── templates/             # Jinja2 HTML templates
│   ├── base.html         # Base template with Bootstrap and styling
│   ├── home.html         # Landing page with hero section
│   ├── vendors.html      # Vendor listing page
│   ├── menu.html         # Individual vendor menu page
│   ├── cart.html         # Shopping cart and checkout
│   ├── login.html        # Login form
│   ├── signup.html       # Registration form
│   ├── student_dashboard.html    # Student dashboard with order history
│   ├── vendor_dashboard.html     # Vendor menu management dashboard
│   ├── admin_dashboard.html      # Admin control panel
│   └── order_confirmation.html   # Order success page
├── .gitignore            # Git ignore file for Python projects
├── pyproject.toml        # Python project configuration with uv
├── uv.lock              # Locked dependencies
└── replit.md            # Project documentation (this file)
```

## Technology Stack
- **Backend**: 
  - Flask 3.1.2 (Web framework)
  - Flask-Session 0.8.0 (Session management)
  - Flask-SQLAlchemy 3.1.1 (ORM)
  - Flask-Bcrypt 1.0.1 (Password hashing)
  - PostgreSQL (Database via Replit)
  - psycopg2-binary 2.9.11 (PostgreSQL adapter)

- **Frontend**: 
  - Bootstrap 5 (UI framework)
  - Font Awesome 6 (Icons)
  - Custom CSS (Food-themed styling)
  - Jinja2 (Templating)

- **Environment**: 
  - Python 3.11
  - Database URL from environment variables
  - SESSION_SECRET for secure sessions

## Database Schema

### Users Table
- id (Primary Key)
- username (Unique)
- email (Unique)
- password_hash (Bcrypt)
- role (Student/Vendor/Admin)
- created_at

### Vendors Table
- id (Primary Key)
- name
- description
- image URL
- user_id (Foreign Key to Users)
- created_at

### Menu Items Table
- id (Primary Key)
- name
- description
- price
- image URL
- vendor_id (Foreign Key to Vendors)
- created_at

### Orders Table
- id (Primary Key)
- user_id (Foreign Key to Users)
- total_amount
- status
- created_at

### Order Items Table
- id (Primary Key)
- order_id (Foreign Key to Orders)
- menu_item_id (Foreign Key to Menu Items)
- quantity
- price

## Demo Accounts
The system is pre-populated with demo accounts for testing:

- **Admin Account**:
  - Username: admin
  - Password: admin123
  - Role: Admin

- **Vendor Accounts**:
  - Pizza Corner: username: pizzacorner, password: vendor123
  - Burger Palace: username: burgerpalace, password: vendor123
  - Asian Delight: username: asiandelight, password: vendor123

- **Student Account**:
  - Username: student
  - Password: student123
  - Role: Student

## Current State
✅ **Fully Functional Production-Ready System**
- PostgreSQL database fully integrated
- User authentication with bcrypt password hashing
- All routes use database for data persistence
- Complete order workflow from cart to database
- Vendor menu management with CRUD operations
- Student order history from database
- Admin dashboard with real vendor data
- Role-based access control implemented
- Database initialization with seed data
- Flask server running on port 5000

## Next Phase Considerations
- Payment gateway integration with Stripe
- Real-time order status updates with WebSockets
- Email notifications for order confirmations
- Advanced analytics dashboard with sales reports
- Image upload functionality for vendors
- Review and rating system for menu items
- Order scheduling and time slot selection
- Multi-location campus support
- Mobile app development
- Inventory management for vendors
