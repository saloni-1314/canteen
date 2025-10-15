from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_session import Session
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from datetime import datetime
import os

app = Flask(__name__)

app.config['SECRET_KEY'] = os.environ.get('SESSION_SECRET', 'fallback-secret-key')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SESSION_TYPE'] = 'filesystem'
app.config['SESSION_FILE_DIR'] = '/tmp/flask_sessions'

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
Session(app)

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    vendor = db.relationship('Vendor', backref='owner', uselist=False, cascade='all, delete-orphan')
    orders = db.relationship('Order', backref='customer', lazy=True, cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')
    
    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)

class Vendor(db.Model):
    __tablename__ = 'vendors'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    image = db.Column(db.String(500))
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    menu_items = db.relationship('MenuItem', backref='vendor', lazy=True, cascade='all, delete-orphan')

class MenuItem(db.Model):
    __tablename__ = 'menu_items'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    price = db.Column(db.Float, nullable=False)
    image = db.Column(db.String(500))
    vendor_id = db.Column(db.Integer, db.ForeignKey('vendors.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Order(db.Model):
    __tablename__ = 'orders'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(50), default='Pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    items = db.relationship('OrderItem', backref='order', lazy=True, cascade='all, delete-orphan')

class OrderItem(db.Model):
    __tablename__ = 'order_items'
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    menu_item_id = db.Column(db.Integer, db.ForeignKey('menu_items.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False)
    
    menu_item = db.relationship('MenuItem', backref='order_items')

@app.route('/')
def home():
    vendors = Vendor.query.all()
    vendors_dict = {}
    for vendor in vendors:
        vendors_dict[vendor.id] = {
            'id': vendor.id,
            'name': vendor.name,
            'description': vendor.description,
            'image': vendor.image
        }
    return render_template('home.html', vendors=vendors_dict)

@app.route('/vendors')
def vendors():
    vendors = Vendor.query.all()
    vendors_dict = {}
    for vendor in vendors:
        vendors_dict[vendor.id] = {
            'id': vendor.id,
            'name': vendor.name,
            'description': vendor.description,
            'image': vendor.image,
            'menu': [{'id': item.id, 'name': item.name, 'price': item.price} for item in vendor.menu_items[:2]]
        }
    return render_template('vendors.html', vendors=vendors_dict)

@app.route('/menu/<int:vendor_id>')
def menu(vendor_id):
    vendor = Vendor.query.get_or_404(vendor_id)
    vendor_dict = {
        'id': vendor.id,
        'name': vendor.name,
        'description': vendor.description,
        'image': vendor.image,
        'menu': [
            {
                'id': item.id,
                'name': item.name,
                'price': item.price,
                'description': item.description,
                'image': item.image
            } for item in vendor.menu_items
        ]
    }
    return render_template('menu.html', vendor=vendor_dict)

@app.route('/add_to_cart', methods=['POST'])
def add_to_cart():
    if 'cart' not in session:
        session['cart'] = []
    
    vendor_id = int(request.form['vendor_id'])
    item_id = int(request.form['item_id'])
    quantity = int(request.form.get('quantity', 1))
    
    menu_item = MenuItem.query.get_or_404(item_id)
    vendor = Vendor.query.get_or_404(vendor_id)
    
    cart_item = {
        'vendor_id': vendor_id,
        'vendor_name': vendor.name,
        'item_id': item_id,
        'name': menu_item.name,
        'price': menu_item.price,
        'quantity': quantity,
        'total': menu_item.price * quantity
    }
    session['cart'].append(cart_item)
    session.modified = True
    flash(f'Added {menu_item.name} to cart!', 'success')
    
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
    
    if 'user' not in session:
        flash('Please login to place an order!', 'error')
        return redirect(url_for('login'))
    
    user = User.query.filter_by(username=session['user']['username']).first()
    cart_items = session['cart']
    cart_total = sum(item['total'] for item in cart_items)
    
    order = Order(user_id=user.id, total_amount=cart_total, status='Preparing')
    db.session.add(order)
    db.session.flush()
    
    for item in cart_items:
        order_item = OrderItem(
            order_id=order.id,
            menu_item_id=item['item_id'],
            quantity=item['quantity'],
            price=item['price']
        )
        db.session.add(order_item)
    
    db.session.commit()
    
    session['cart'] = []
    session.modified = True
    flash('Order placed successfully!', 'success')
    return render_template('order_confirmation.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        role = request.form['role']
        
        user = User.query.filter_by(username=username, role=role).first()
        
        if user and user.check_password(password):
            session['user'] = {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'role': user.role
            }
            flash(f'Welcome back, {username}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username, password, or role!', 'error')
    
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        role = request.form['role']
        
        if not all([username, email, password, confirm_password]):
            flash('Please fill in all fields!', 'error')
        elif password != confirm_password:
            flash('Passwords do not match!', 'error')
        elif User.query.filter_by(username=username).first():
            flash('Username already exists!', 'error')
        elif User.query.filter_by(email=email).first():
            flash('Email already exists!', 'error')
        else:
            user = User(username=username, email=email, role=role)
            user.set_password(password)
            db.session.add(user)
            
            if role == 'vendor':
                vendor = Vendor(
                    name=f"{username}'s Kitchen",
                    description="New vendor on campus",
                    image="https://images.unsplash.com/photo-1567521464027-f127ff144326?w=400&h=300&fit=crop",
                    user_id=user.id
                )
                db.session.add(vendor)
            
            db.session.commit()
            
            session['user'] = {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'role': user.role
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
        user = User.query.get(session['user']['id'])
        orders = Order.query.filter_by(user_id=user.id).order_by(Order.created_at.desc()).all()
        orders_list = []
        for order in orders:
            vendor_names = set()
            item_names = []
            for order_item in order.items:
                item_names.append(order_item.menu_item.name)
                vendor_names.add(order_item.menu_item.vendor.name)
            
            orders_list.append({
                'id': f'ORD{order.id:03d}',
                'date': order.created_at.strftime('%Y-%m-%d'),
                'vendor': ', '.join(vendor_names),
                'items': item_names,
                'total': order.total_amount,
                'status': order.status
            })
        return render_template('student_dashboard.html', orders=orders_list)
    
    elif user_role == 'vendor':
        user = User.query.get(session['user']['id'])
        vendor = user.vendor
        return render_template('vendor_dashboard.html', vendor=vendor)
    
    elif user_role == 'admin':
        vendors = Vendor.query.all()
        vendors_dict = {}
        for vendor in vendors:
            vendors_dict[vendor.id] = {
                'id': vendor.id,
                'name': vendor.name,
                'description': vendor.description,
                'image': vendor.image,
                'menu': vendor.menu_items
            }
        return render_template('admin_dashboard.html', vendors=vendors_dict)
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
    
    user = User.query.get(session['user']['id'])
    vendor = user.vendor
    
    menu_item = MenuItem(
        name=name,
        price=price,
        description=description,
        image="https://images.unsplash.com/photo-1567521464027-f127ff144326?w=300&h=200&fit=crop",
        vendor_id=vendor.id
    )
    db.session.add(menu_item)
    db.session.commit()
    
    flash(f'Menu item "{name}" added successfully!', 'success')
    return redirect(url_for('dashboard'))

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully!', 'info')
    return redirect(url_for('home'))

def init_db():
    with app.app_context():
        db.create_all()
        
        if User.query.count() == 0:
            admin = User(username='admin', email='admin@canteen.com', role='admin')
            admin.set_password('admin123')
            db.session.add(admin)
            
            vendor_user1 = User(username='pizzacorner', email='pizza@canteen.com', role='vendor')
            vendor_user1.set_password('vendor123')
            db.session.add(vendor_user1)
            
            vendor_user2 = User(username='burgerpalace', email='burger@canteen.com', role='vendor')
            vendor_user2.set_password('vendor123')
            db.session.add(vendor_user2)
            
            vendor_user3 = User(username='asiandelight', email='asian@canteen.com', role='vendor')
            vendor_user3.set_password('vendor123')
            db.session.add(vendor_user3)
            
            student = User(username='student', email='student@uni.edu', role='student')
            student.set_password('student123')
            db.session.add(student)
            
            db.session.commit()
            
            vendor1 = Vendor(
                name='Pizza Corner',
                description='Delicious wood-fired pizzas and Italian cuisine',
                image='https://images.unsplash.com/photo-1513104890138-7c749659a591?w=400&h=300&fit=crop',
                user_id=vendor_user1.id
            )
            db.session.add(vendor1)
            
            vendor2 = Vendor(
                name='Burger Palace',
                description='Juicy burgers and crispy fries made fresh daily',
                image='https://images.unsplash.com/photo-1571091718767-18b5b1457add?w=400&h=300&fit=crop',
                user_id=vendor_user2.id
            )
            db.session.add(vendor2)
            
            vendor3 = Vendor(
                name='Asian Delight',
                description='Authentic Asian cuisine with fresh ingredients',
                image='https://images.unsplash.com/photo-1617093727343-374698b1b08d?w=400&h=300&fit=crop',
                user_id=vendor_user3.id
            )
            db.session.add(vendor3)
            
            db.session.commit()
            
            items = [
                MenuItem(name='Margherita Pizza', price=12.99, description='Fresh tomatoes, mozzarella, and basil', 
                        image='https://images.unsplash.com/photo-1604382354936-07c5d9983bd3?w=300&h=200&fit=crop', vendor_id=vendor1.id),
                MenuItem(name='Pepperoni Pizza', price=15.99, description='Classic pepperoni with melted cheese',
                        image='https://images.unsplash.com/photo-1628840042765-356cda07504e?w=300&h=200&fit=crop', vendor_id=vendor1.id),
                MenuItem(name='Caesar Salad', price=8.99, description='Crisp romaine lettuce with parmesan and croutons',
                        image='https://images.unsplash.com/photo-1546793665-c74683f339c1?w=300&h=200&fit=crop', vendor_id=vendor1.id),
                MenuItem(name='Classic Cheeseburger', price=9.99, description='Beef patty with cheese, lettuce, and tomato',
                        image='https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=300&h=200&fit=crop', vendor_id=vendor2.id),
                MenuItem(name='Bacon Deluxe', price=12.99, description='Double beef patty with crispy bacon',
                        image='https://images.unsplash.com/photo-1553979459-d2229ba7433a?w=300&h=200&fit=crop', vendor_id=vendor2.id),
                MenuItem(name='Sweet Potato Fries', price=5.99, description='Crispy sweet potato fries with aioli dip',
                        image='https://images.unsplash.com/photo-1573080496219-bb080dd4f877?w=300&h=200&fit=crop', vendor_id=vendor2.id),
                MenuItem(name='Chicken Teriyaki Bowl', price=11.99, description='Grilled chicken with teriyaki sauce over rice',
                        image='https://images.unsplash.com/photo-1546833999-b9f581a1996d?w=300&h=200&fit=crop', vendor_id=vendor3.id),
                MenuItem(name='Vegetable Pad Thai', price=10.99, description='Stir-fried noodles with fresh vegetables',
                        image='https://images.unsplash.com/photo-1559314809-0f31657def5e?w=300&h=200&fit=crop', vendor_id=vendor3.id),
                MenuItem(name='Miso Soup', price=4.99, description='Traditional Japanese soup with tofu',
                        image='https://images.unsplash.com/photo-1606491956689-2ea866880c84?w=300&h=200&fit=crop', vendor_id=vendor3.id),
            ]
            
            for item in items:
                db.session.add(item)
            
            db.session.commit()
            print("Database initialized with sample data!")

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)
