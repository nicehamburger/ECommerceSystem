# E-Commerce Management System

A desktop e-commerce application built with Python and Tkinter, featuring a complete shopping experience for customers and management tools for salespersons. The application uses SQLite for data persistence and follows an MVC (Model-View-Controller) architecture pattern.

## Table of Contents

- [Features](#features)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Usage](#usage)
- [Architecture](#architecture)
- [Database Schema](#database-schema)
- [Features in Detail](#features-in-detail)
- [Contributing](#contributing)
- [License](#license)

## Features

### Customer Features
- **User Authentication**: Secure login and registration system with password hashing
- **Product Search**: Keyword-based search functionality with case-insensitive matching
- **Product Browsing**: View product details including name, category, price, stock, and description
- **Shopping Cart**: Add products to cart, update quantities, and remove items
- **Order Management**: Place orders with shipping address and view order history
- **Order Details**: View detailed information about past orders including line items and totals
- **Session Management**: Track user sessions and shopping cart state

### Salesperson Features
- **Product Management**: Update product prices and stock counts
- **Weekly Sales Reports**: View comprehensive sales analytics for the last 7 days
- **Top Sellers**: View top products by order count and view count
- **Analytics**: Access detailed business metrics including:
  - Number of distinct orders
  - Distinct products sold
  - Distinct customers with purchases
  - Average amount spent per customer
  - Total sales amount

### System Features
- **Transaction Management**: Atomic operations for order placement and stock updates
- **Stock Validation**: Real-time stock checking to prevent overselling
- **Search Tracking**: Records customer search queries for analytics
- **View Tracking**: Tracks product views for popularity analysis
- **Error Handling**: Comprehensive error handling with user-friendly messages

## Technology Stack

- **Language**: Python 3
- **GUI Framework**: Tkinter (Python's built-in GUI library)
- **Database**: SQLite3
- **Architecture**: MVC (Model-View-Controller) pattern

## Project Structure

```
project-1-npm_run_dev/
│
├── app.py                          # Application entry point
│
├── controllers/                    # Business logic layer
│   ├── __init__.py
│   ├── auth_controller.py          # Handles login/registration
│   ├── customer_controller.py      # Customer-specific operations
│   ├── main_controller.py          # Core business logic (cart, orders)
│   └── sales_controller.py         # Salesperson operations
│
├── dao/                            # Data Access Object layer
│   ├── __init__.py
│   ├── analytics_dao.py            # Analytics and reporting queries
│   ├── db_conn.py                  # Database connection management
│   ├── orders_dao.py               # Order-related database operations
│   ├── products_dao.py             # Product-related database operations
│   └── users_dao.py                # User-related database operations
│
├── gui/                            # User interface layer
│   ├── __init__.py
│   ├── customer_view.py            # Customer interface
│   ├── login_view.py               # Login/registration interface
│   ├── salesperson_view.py         # Salesperson interface
│   └── widgets.py                  # Reusable UI components
│
├── utils/                          # Utility functions
│   ├── __init__.py
│   ├── password.py                 # Password hashing utilities
│   ├── session.py                  # Session management
│   └── validators.py               # Input validation functions
│
└── designDoc.pdf                   # Design documentation
```

## Installation

### Prerequisites
- Python 3.x installed on your system
- SQLite3 (usually included with Python)

### Setup Instructions

1. **Clone or download the project** to your local machine

2. **Ensure Python 3 is installed**:
   ```bash
   python --version
   # or
   python3 --version
   ```

3. **Prepare your database file**:
   - The application requires a SQLite database file as a command-line argument
   - Ensure your database file contains the necessary tables:
     - `users` - User accounts
     - `customers` - Customer information
     - `products` - Product catalog
     - `cart` - Shopping cart items
     - `orders` - Order headers
     - `orderlines` - Order line items
     - `search` - Search query tracking
     - `viewedProduct` - Product view tracking

4. **No additional dependencies required** - The project uses only Python standard library modules

## Usage

### Starting the Application

Run the application from the command line with the database file path:

```bash
python app.py <path-to-database-file>
```

**Example:**
```bash
python app.py database.db
```

or

```bash
python3 app.py database.db
```

### User Workflow

#### For Customers:

1. **Login/Register**:
   - Enter User ID and password to login
   - Click "Register" to create a new customer account
   - Registration requires: Name, Email, and Password

2. **Search Products**:
   - Enter keywords in the search box
   - Click "Search" to find matching products
   - Use "Previous" and "Next" buttons to navigate through search results

3. **View Product Details**:
   - Click on a product from the search results
   - View product information (name, category, price, stock, description)
   - Add product to cart directly from the details view

4. **Manage Cart**:
   - Click "View Cart" to see all items
   - Update quantities or remove items
   - Click "Checkout" to place an order
   - Enter shipping address when prompted

5. **View Orders**:
   - Click "My Orders" to see order history
   - Navigate through orders using pagination
   - Click "View Details" to see complete order information

6. **Logout**:
   - Click "Logout" to end the session and return to login screen

#### For Salespersons:

1. **Login**:
   - Enter User ID and password (must have salesperson role)

2. **Update Products**:
   - Click "Find/Update Product"
   - Enter product ID (PID)
   - Modify price and/or stock count
   - Click "Save" to commit changes

3. **View Reports**:
   - Click "Weekly Sales Report" to see 7-day analytics
   - Click "Top-selling Products" to see top products by orders and views

4. **Logout**:
   - Click "Logout" to end the session

## Architecture

The application follows the **MVC (Model-View-Controller)** architectural pattern:

### Model Layer (`dao/`)
- **Data Access Objects (DAOs)**: Handle all database interactions
- **Database Connection Management**: Centralized connection handling with connection pooling
- **SQL Query Execution**: Parameterized queries for security

### View Layer (`gui/`)
- **Tkinter-based UI**: Desktop graphical user interface
- **View Classes**: Separate views for login, customer, and salesperson interfaces
- **Widget Components**: Reusable UI components for consistent design

### Controller Layer (`controllers/`)
- **Business Logic**: Implements application rules and workflows
- **Transaction Management**: Handles multi-step operations atomically
- **Validation**: Input validation and business rule enforcement
- **Session Management**: Tracks user state and permissions

### Utilities (`utils/`)
- **Password Hashing**: Secure password storage and verification
- **Session Tracking**: User session state management
- **Input Validation**: Email and text validation functions

## Database Schema

The application uses the following main tables:

- **users**: User accounts with authentication information
- **customers**: Customer profile information
- **products**: Product catalog with pricing and inventory
- **cart**: Shopping cart items (session-based)
- **orders**: Order headers with shipping information
- **orderlines**: Individual line items within orders
- **search**: Search query tracking for analytics
- **viewedProduct**: Product view tracking for popularity analysis

## Features in Detail

### Authentication System
- Secure password hashing using salt-based hashing
- Role-based access control (customer vs. salesperson)
- Session management with unique session numbers
- Input validation for email and password fields

### Shopping Cart System
- Session-based cart storage
- Real-time stock validation
- Quantity management (add, update, remove)
- Automatic cart clearing on checkout or logout

### Order Processing
- Atomic transaction handling for order creation
- Stock decrementation on successful checkout
- Price locking at checkout time
- Order history with detailed line items

### Search Functionality
- Keyword-based search with AND semantics
- Case-insensitive matching
- Search in product names and descriptions
- Search query tracking for analytics

### Analytics & Reporting
- Weekly sales metrics calculation
- Top products by orders and views
- Customer purchase statistics
- Product popularity tracking

## Contributing

- Hamdan Raashid
- Tanush Das
- Akhshra Puru

## Notes

- The application requires a valid SQLite database file with the proper schema
- All database operations use parameterized queries to prevent SQL injection
- The application handles errors gracefully with user-friendly messages
- Session data is tracked per user and per session number
- Cart items are automatically cleared on logout

