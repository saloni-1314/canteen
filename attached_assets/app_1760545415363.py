from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_session import Session
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
import os

# Initialize Flask app first
app = Flask(__name__)

# Configure PostgreSQL database
app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://canteen_user:password123@localhost:5432/canteenconnect'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize the database
db = SQLAlchemy(app)


app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SESSION_SECRET', 'fallback-secret-key')
app.config['SESSION_TYPE'] = 'filesystem'
app.config['SESSION_FILE_DIR'] = '/tmp/flask_sessions'
Session(app)

# Sample data - vendors, menu items, and orders
VENDORS = {
    1: {
        'id': 1,
        'name': 'Pizza Corner',
        'description': 'Delicious wood-fired pizzas and Italian cuisine',
        'image': 'https://images.unsplash.com/photo-1513104890138-7c749659a591?w=400&h=300&fit=crop',
        'menu': [
            {
                'id': 1,
                'name': 'Margherita Pizza',
                'price': 12.99,
                'description': 'Fresh tomatoes, mozzarella, and basil',
                'image': 'https://images.unsplash.com/photo-1604382354936-07c5d9983bd3?w=300&h=200&fit=crop'
            },
            {
                'id': 2,
                'name': 'Pepperoni Pizza',
                'price': 15.99,
                'description': 'Classic pepperoni with melted cheese',
                'image': 'https://images.unsplash.com/photo-1628840042765-356cda07504e?w=300&h=200&fit=crop'
            },
            {
                'id': 3,
                'name': 'Caesar Salad',
                'price': 8.99,
                'description': 'Crisp romaine lettuce with parmesan and croutons',
                'image': 'https://images.unsplash.com/photo-1546793665-c74683f339c1?w=300&h=200&fit=crop'
            }
        ]
    },
    2: {
        'id': 2,
        'name': 'Burger Palace',
        'description': 'Juicy burgers and crispy fries made fresh daily',
        'image': 'https://images.unsplash.com/photo-1571091718767-18b5b1457add?w=400&h=300&fit=crop',
        'menu': [
            {
                'id': 4,
                'name': 'Classic Cheeseburger',
                'price': 9.99,
                'description': 'Beef patty with cheese, lettuce, and tomato',
                'image': 'https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=300&h=200&fit=crop'
            },
            {
                'id': 5,
                'name': 'Bacon Deluxe',
                'price': 12.99,
                'description': 'Double beef patty with crispy bacon',
                'image': 'https://images.unsplash.com/photo-1553979459-d2229ba7433a?w=300&h=200&fit=crop'
            },
            {
                'id': 6,
                'name': 'Sweet Potato Fries',
                'price': 5.99,
                'description': 'Crispy sweet potato fries with aioli dip',
                'image': 'https://images.unsplash.com/photo-1573080496219-bb080dd4f877?w=300&h=200&fit=crop'
            }
        ]
    },
    3: {
        'id': 3,
        'name': 'Asian Delight',
        'description': 'Authentic Asian cuisine with fresh ingredients',
        'image': 'https://images.unsplash.com/photo-1617093727343-374698b1b08d?w=400&h=300&fit=crop',
        'menu': [
            {
                'id': 7,
                'name': 'Chicken Teriyaki Bowl',
                'price': 11.99,
                'description': 'Grilled chicken with teriyaki sauce over rice',
                'image': 'https://images.unsplash.com/photo-1546833999-b9f581a1996d?w=300&h=200&fit=crop'
            },
            {
                'id': 8,
                'name': 'Vegetable Pad Thai',
                'price': 10.99,
                'description': 'Stir-fried noodles with fresh vegetables',
                'image': 'https://images.unsplash.com/photo-1559314809-0f31657def5e?w=300&h=200&fit=crop'
            },
            {
                'id': 9,
                'name': 'Miso Soup',
                'price': 4.99,
                'description': 'Traditional Japanese soup with tofu',
                'image': 'https://images.unsplash.com/photo-1606491956689-2ea866880c84?w=300&h=200&fit=crop'
            }
        ]
    }
}

# Sample past orders for student dashboard
SAMPLE_ORDERS = [
    {
        'id': 'ORD001',
        'date': '2024-01-15',
        'vendor': 'Pizza Corner',
        'items': ['Margherita Pizza', 'Caesar Salad'],
        'total': 21.98,
        'status': 'Delivered'
    },
    {
        'id': 'ORD002',
        'date': '2024-01-14',
        'vendor': 'Burger Palace',
        'items': ['Classic Cheeseburger', 'Sweet Potato Fries'],
        'total': 15.98,
        'status': 'Delivered'
    },
    {
        'id': 'ORD003',
        'date': '2024-01-13',
        'vendor': 'Asian Delight',
        'items': ['Chicken Teriyaki Bowl'],
        'total': 11.99,
        'status': 'Delivered'
    }
]

@app.route('/')
def home():
    return render_template('home.html', vendors=VENDORS)

@app.route('/vendors')
def vendors():
    return render_template('vendors.html', vendors=VENDORS)

@app.route('/menu/<int:vendor_id>')
def menu(vendor_id):
    vendor = VENDORS.get(vendor_id)
    if not vendor:
        flash('Vendor not found!', 'error')
        return redirect(url_for('vendors'))
    return render_template('menu.html', vendor=vendor)

@app.route('/add_to_cart', methods=['POST'])
def add_to_cart():
    if 'cart' not in session:
        session['cart'] = []
    
    vendor_id = int(request.form['vendor_id'])
    item_id = int(request.form['item_id'])
    quantity = int(request.form.get('quantity', 1))
    
    # Find the item in the vendor's menu
    vendor = VENDORS.get(vendor_id)
    if vendor:
        for item in vendor['menu']:
            if item['id'] == item_id:
                cart_item = {
                    'vendor_id': vendor_id,
                    'vendor_name': vendor['name'],
                    'item_id': item_id,
                    'name': item['name'],
                    'price': item['price'],
                    'quantity': quantity,
                    'total': item['price'] * quantity
                }
                session['cart'].append(cart_item)
                session.modified = True
                flash(f'Added {item["name"]} to cart!', 'success')
                break
    
    return redirect(url_for('menu', vendor_id=vendor_id))

@app.route('/cart')
def cart():
    cart_items = session.get('cart', [])
    cart_total = sum(item['total'] for item in cart_items)
    return render_template('cart.html', cart_items=cart_items, cart_total=cart_total)

@app.route('/remove_from_cart/<int:index>')
def remove_from_cart(index):
    if 'cart' in session and 0 <= index < len(session['cart']):
        removed_item = session['cart'].pop(index)
        session.modified = True
        flash(f'Removed {removed_item["name"]} from cart!', 'info')
    return redirect(url_for('cart'))

@app.route('/place_order', methods=['POST'])
def place_order():
    if 'cart' not in session or not session['cart']:
        flash('Your cart is empty!', 'error')
        return redirect(url_for('cart'))
    
    # Clear the cart and show success message
    session['cart'] = []
    session.modified = True
    return render_template('order_confirmation.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        role = request.form['role']
        
        # Simple mock authentication
        if username and password:
            session['user'] = {
                'username': username,
                'role': role
            }
            flash(f'Welcome back, {username}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Please enter both username and password!', 'error')
    
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        role = request.form['role']
        
        # Basic validation
        if not all([username, email, password, confirm_password]):
            flash('Please fill in all fields!', 'error')
        elif password != confirm_password:
            flash('Passwords do not match!', 'error')
        else:
            session['user'] = {
                'username': username,
                'email': email,
                'role': role
            }
            flash(f'Account created successfully! Welcome, {username}!', 'success')
            return redirect(url_for('dashboard'))
    
    return render_template('signup.html')

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        flash('Please log in to access your dashboard!', 'error')
        return redirect(url_for('login'))
    
    user_role = session['user']['role']
    
    if user_role == 'student':
        return render_template('student_dashboard.html', orders=SAMPLE_ORDERS)
    elif user_role == 'vendor':
        return render_template('vendor_dashboard.html')
    elif user_role == 'admin':
        return render_template('admin_dashboard.html', vendors=VENDORS)
    else:
        flash('Invalid role!', 'error')
        return redirect(url_for('home'))

@app.route('/add_menu_item', methods=['POST'])
def add_menu_item():
    if 'user' not in session or session['user']['role'] != 'vendor':
        flash('Access denied!', 'error')
        return redirect(url_for('login'))
    
    name = request.form['name']
    price = float(request.form['price'])
    description = request.form['description']
    
    # For demo purposes, just show a success message
    # In a real app, this would save to a database
    flash(f'Menu item "{name}" added successfully!', 'success')
    return redirect(url_for('dashboard'))

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully!', 'info')
    return redirect(url_for('home'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)