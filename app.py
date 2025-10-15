from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_session import Session
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from datetime import datetime
import os
import time
from sqlalchemy import text
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from typing import TYPE_CHECKING, Optional

app = Flask(__name__)

app.config['SECRET_KEY'] = os.environ.get('SESSION_SECRET',
                                          'fallback-secret-key')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL',
                                                       'sqlite:///canteen.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'pool_recycle': 300,
    'pool_pre_ping': True,
    'pool_reset_on_return': 'rollback'
}
app.config['SESSION_TYPE'] = 'filesystem'
app.config['SESSION_FILE_DIR'] = '/tmp/flask_sessions'

# Initialize extensions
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

    vendor = db.relationship('Vendor',
                             backref='owner',
                             uselist=False,
                             cascade='all, delete-orphan')
    orders = db.relationship('Order',
                             backref='customer',
                             lazy=True,
                             cascade='all, delete-orphan')

    if TYPE_CHECKING:
        def __init__(self, *, username: str, email: str, role: str, password_hash: str = '') -> None: ...

    def set_password(self, password):
        self.password_hash = bcrypt.generate_password_hash(password).decode(
            'utf-8')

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

    menu_items = db.relationship('MenuItem',
                                 backref='vendor',
                                 lazy=True,
                                 cascade='all, delete-orphan')

    if TYPE_CHECKING:
        def __init__(self, *, name: str, description: str, image: str, user_id: int) -> None: ...


class MenuItem(db.Model):
    __tablename__ = 'menu_items'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    price = db.Column(db.Float, nullable=False)
    image = db.Column(db.String(500))
    vendor_id = db.Column(db.Integer,
                          db.ForeignKey('vendors.id'),
                          nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    if TYPE_CHECKING:
        def __init__(self, *, name: str, description: str, price: float, image: str, vendor_id: int) -> None: ...


class Order(db.Model):
    __tablename__ = 'orders'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(50), default='Pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    items = db.relationship('OrderItem',
                            backref='order',
                            lazy=True,
                            cascade='all, delete-orphan')

    if TYPE_CHECKING:
        def __init__(self, *, user_id: int, total_amount: float, status: str = 'Pending') -> None: ...


class OrderItem(db.Model):
    __tablename__ = 'order_items'
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer,
                         db.ForeignKey('orders.id'),
                         nullable=False)
    menu_item_id = db.Column(db.Integer,
                             db.ForeignKey('menu_items.id'),
                             nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False)

    menu_item = db.relationship('MenuItem', backref='order_items')

    if TYPE_CHECKING:
        def __init__(self, *, order_id: int, menu_item_id: int, quantity: int, price: float) -> None: ...


def get_db_session():
    """Get a database session with error handling"""
    try:
        # Test connection with proper text() wrapper
        db.session.execute(text('SELECT 1'))
        return db.session
    except OperationalError:
        db.session.remove()
        # Try to create a new session
        return db.session


def safe_db_operation(func, *args, **kwargs):
    """Wrapper for database operations with error handling"""
    max_retries = 3
    for attempt in range(max_retries):
        try:
            return func(*args, **kwargs)
        except OperationalError as e:
            if attempt < max_retries - 1:
                time.sleep(1)  # Wait before retry
                db.session.remove()  # Remove broken session
                continue
            else:
                raise e
        except Exception as e:
            raise e


def safe_query_all(query):
    """Safe wrapper for query.all() operations"""
    result = safe_db_operation(lambda: query.all())
    return result if result is not None else []


def safe_query_get(query, id):
    """Safe wrapper for query.get() operations"""
    return safe_db_operation(lambda: query.get(id))


def safe_query_first(query):
    """Safe wrapper for query.first() operations"""
    return safe_db_operation(lambda: query.first())


def safe_query_get_or_404(query, id):
    """Safe wrapper for query.get_or_404() operations"""
    return safe_db_operation(lambda: query.get_or_404(id))


@app.route('/')
def home():
    try:
        get_db_session()  # Test connection
        vendors = safe_query_all(Vendor.query)
        vendors_dict = {}
        for vendor in vendors:
            vendors_dict[vendor.id] = {
                'id': vendor.id,
                'name': vendor.name,
                'description': vendor.description,
                'image': vendor.image
            }
        return render_template('home.html', vendors=vendors_dict)
    except OperationalError as e:
        flash('Database connection error. Please try again.', 'error')
        return render_template('home.html', vendors={})
    except Exception as e:
        flash('An error occurred. Please try again.', 'error')
        return render_template('home.html', vendors={})


@app.route('/vendors')
def vendors():
    try:
        get_db_session()  # Test connection
        vendors = safe_query_all(Vendor.query)
        vendors_dict = {}
        for vendor in vendors:
            vendors_dict[vendor.id] = {
                'id':
                vendor.id,
                'name':
                vendor.name,
                'description':
                vendor.description,
                'image':
                vendor.image,
                'menu': [{
                    'id': item.id,
                    'name': item.name,
                    'price': item.price
                } for item in vendor.menu_items[:2]]
            }
        return render_template('vendors.html', vendors=vendors_dict)
    except OperationalError as e:
        flash('Database connection error. Please try again.', 'error')
        return render_template('vendors.html', vendors={})
    except Exception as e:
        flash('An error occurred. Please try again.', 'error')
        return render_template('vendors.html', vendors={})


@app.route('/menu/<int:vendor_id>')
def menu(vendor_id):
    try:
        get_db_session()  # Test connection
        vendor = safe_query_get_or_404(Vendor.query, vendor_id)
        assert vendor is not None  # type: ignore[misc]
        vendor_dict = {
            'id':
            vendor.id,
            'name':
            vendor.name,
            'description':
            vendor.description,
            'image':
            vendor.image,
            'menu': [{
                'id': item.id,
                'name': item.name,
                'price': item.price,
                'description': item.description,
                'image': item.image
            } for item in vendor.menu_items]
        }
        return render_template('menu.html', vendor=vendor_dict)
    except OperationalError as e:
        flash('Database connection error. Please try again.', 'error')
        return redirect(url_for('vendors'))
    except Exception as e:
        flash('An error occurred. Please try again.', 'error')
        return redirect(url_for('vendors'))


@app.route('/add_to_cart', methods=['POST'])
def add_to_cart():
    if 'cart' not in session:
        session['cart'] = []

    try:
        vendor_id = int(request.form['vendor_id'])
        item_id = int(request.form['item_id'])
        quantity = int(request.form.get('quantity', 1))

        get_db_session()  # Test connection
        menu_item = safe_query_get_or_404(MenuItem.query, item_id)
        vendor = safe_query_get_or_404(Vendor.query, vendor_id)
        assert menu_item is not None and vendor is not None  # type: ignore[misc]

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
    except (OperationalError, ValueError) as e:
        flash('Error adding item to cart. Please try again.', 'error')
        return redirect(url_for('vendors'))
    except Exception as e:
        flash('An error occurred. Please try again.', 'error')
        return redirect(url_for('vendors'))


@app.route('/cart')
def cart():
    cart_items = session.get('cart', [])
    cart_total = sum(item['total'] for item in cart_items)
    return render_template('cart.html',
                           cart_items=cart_items,
                           cart_total=cart_total)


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

    try:
        get_db_session()  # Test connection
        user = safe_query_first(
            User.query.filter_by(username=session['user']['username']))
        if not user:
            flash('User not found!', 'error')
            return redirect(url_for('login'))

        cart_items = session['cart']
        cart_total = sum(item['total'] for item in cart_items)

        order = Order(user_id=user.id,
                      total_amount=cart_total,
                      status='Preparing')
        db.session.add(order)
        db.session.flush()

        for item in cart_items:
            order_item = OrderItem(order_id=order.id,
                                   menu_item_id=item['item_id'],
                                   quantity=item['quantity'],
                                   price=item['price'])
            db.session.add(order_item)

        db.session.commit()

        session['cart'] = []
        session.modified = True
        flash('Order placed successfully!', 'success')
        return render_template('order_confirmation.html')
    except OperationalError as e:
        db.session.rollback()
        flash('Database error placing order. Please try again.', 'error')
        return redirect(url_for('cart'))
    except Exception as e:
        db.session.rollback()
        flash('Error placing order. Please try again.', 'error')
        return redirect(url_for('cart'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        role = request.form['role']

        try:
            get_db_session()  # Test connection
            user = safe_query_first(
                User.query.filter_by(username=username, role=role))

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
        except OperationalError as e:
            flash('Database connection error. Please try again.', 'error')
        except Exception as e:
            flash('An error occurred. Please try again.', 'error')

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
        else:
            try:
                get_db_session()  # Test connection

                # Check if username exists
                if safe_query_first(User.query.filter_by(username=username)):
                    flash('Username already exists!', 'error')
                elif safe_query_first(User.query.filter_by(email=email)):
                    flash('Email already exists!', 'error')
                else:
                    user = User(username=username, email=email, role=role)
                    user.set_password(password)
                    db.session.add(user)
                    db.session.flush()

                    if role == 'vendor':
                        vendor = Vendor(
                            name=f"{username}'s Kitchen",
                            description="New vendor on campus",
                            image=
                            "https://images.unsplash.com/photo-1567521464027-f127ff144326?w=400&h=300&fit=crop",
                            user_id=user.id)
                        db.session.add(vendor)

                    db.session.commit()

                    session['user'] = {
                        'id': user.id,
                        'username': user.username,
                        'email': user.email,
                        'role': user.role
                    }
                    flash(
                        f'Account created successfully! Welcome, {username}!',
                        'success')
                    return redirect(url_for('dashboard'))
            except OperationalError as e:
                db.session.rollback()
                flash('Database connection error. Please try again.', 'error')
            except Exception as e:
                db.session.rollback()
                flash('Error creating account. Please try again.', 'error')

    return render_template('signup.html')


@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        flash('Please log in to access your dashboard!', 'error')
        return redirect(url_for('login'))

    user_role = session['user']['role']

    try:
        get_db_session()  # Test connection

        if user_role == 'student':
            user = safe_query_get(User.query, session['user']['id'])
            if not user:
                flash('User not found!', 'error')
                return redirect(url_for('login'))

            orders = safe_db_operation(lambda: Order.query.filter_by(
                user_id=user.id).order_by(Order.created_at.desc()).all())
            if orders is None:
                orders = []
            orders_list = []
            for order in orders:
                vendor_names = set()
                item_names = []
                for order_item in order.items:
                    item_names.append(
                        f"{order_item.menu_item.name} (x{order_item.quantity})"
                    )
                    vendor_names.add(order_item.menu_item.vendor.name)

                orders_list.append({
                    'id':
                    f'ORD{order.id:03d}',
                    'date':
                    order.created_at.strftime('%Y-%m-%d'),
                    'vendor':
                    ', '.join(vendor_names),
                    'items':
                    ', '.join(item_names),
                    'total':
                    order.total_amount,
                    'status':
                    order.status
                })
            return render_template('student_dashboard.html',
                                   orders=orders_list)

        elif user_role == 'vendor':
            user = safe_query_get(User.query, session['user']['id'])
            if not user:
                flash('User not found!', 'error')
                return redirect(url_for('login'))

            vendor = user.vendor
            if not vendor:
                flash('Vendor profile not found!', 'error')
                return redirect(url_for('home'))

            return render_template('vendor_dashboard.html', vendor=vendor)

        elif user_role == 'admin':
            vendors = safe_query_all(Vendor.query)
            vendors_dict = {}
            for vendor in vendors:
                vendors_dict[vendor.id] = {
                    'id': vendor.id,
                    'name': vendor.name,
                    'description': vendor.description,
                    'image': vendor.image,
                    'menu': vendor.menu_items
                }
            return render_template('admin_dashboard.html',
                                   vendors=vendors_dict)
        else:
            flash('Invalid role!', 'error')
            return redirect(url_for('home'))
    except OperationalError as e:
        flash('Database connection error. Please try again.', 'error')
        return redirect(url_for('home'))
    except Exception as e:
        flash('An error occurred. Please try again.', 'error')
        return redirect(url_for('home'))


@app.route('/add_menu_item', methods=['POST'])
def add_menu_item():
    if 'user' not in session or session['user']['role'] != 'vendor':
        flash('Access denied!', 'error')
        return redirect(url_for('login'))

    name = request.form['name']
    price = request.form['price']
    description = request.form['description']

    if not name or not price:
        flash('Name and price are required!', 'error')
        return redirect(url_for('dashboard'))

    try:
        price = float(price)
    except ValueError:
        flash('Invalid price format!', 'error')
        return redirect(url_for('dashboard'))

    try:
        get_db_session()  # Test connection
        user = safe_query_get(User.query, session['user']['id'])
        if not user:
            flash('User not found!', 'error')
            return redirect(url_for('login'))

        vendor = user.vendor
        if not vendor:
            flash('Vendor profile not found!', 'error')
            return redirect(url_for('dashboard'))

        menu_item = MenuItem(
            name=name,
            price=price,
            description=description,
            image=
            "https://images.unsplash.com/photo-1567521464027-f127ff144326?w=300&h=200&fit=crop",
            vendor_id=vendor.id)
        db.session.add(menu_item)
        db.session.commit()

        flash(f'Menu item "{name}" added successfully!', 'success')
        return redirect(url_for('dashboard'))
    except OperationalError as e:
        db.session.rollback()
        flash('Database connection error. Please try again.', 'error')
        return redirect(url_for('dashboard'))
    except Exception as e:
        db.session.rollback()
        flash('Error adding menu item. Please try again.', 'error')
        return redirect(url_for('dashboard'))


@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully!', 'info')
    return redirect(url_for('home'))


def init_db():
    with app.app_context():
        try:
            db.create_all()

            if User.query.count() == 0:
                admin = User(username='admin',
                             email='admin@canteen.com',
                             role='admin')
                admin.set_password('admin123')
                db.session.add(admin)

                vendor_user1 = User(username='pizzacorner',
                                    email='pizza@canteen.com',
                                    role='vendor')
                vendor_user1.set_password('vendor123')
                db.session.add(vendor_user1)

                vendor_user2 = User(username='burgerpalace',
                                    email='burger@canteen.com',
                                    role='vendor')
                vendor_user2.set_password('vendor123')
                db.session.add(vendor_user2)

                vendor_user3 = User(username='asiandelight',
                                    email='asian@canteen.com',
                                    role='vendor')
                vendor_user3.set_password('vendor123')
                db.session.add(vendor_user3)

                student = User(username='student',
                               email='student@uni.edu',
                               role='student')
                student.set_password('student123')
                db.session.add(student)

                db.session.commit()

                vendor1 = Vendor(
                    name='Pizza Corner',
                    description=
                    'Delicious wood-fired pizzas and Italian cuisine',
                    image=
                    'https://images.unsplash.com/photo-1513104890138-7c749659a591?w=400&h=300&fit=crop',
                    user_id=vendor_user1.id)
                db.session.add(vendor1)

                vendor2 = Vendor(
                    name='Burger Palace',
                    description=
                    'Juicy burgers and crispy fries made fresh daily',
                    image=
                    'https://images.unsplash.com/photo-1571091718767-18b5b1457add?w=400&h=300&fit=crop',
                    user_id=vendor_user2.id)
                db.session.add(vendor2)

                vendor3 = Vendor(
                    name='Asian Delight',
                    description=
                    'Authentic Asian cuisine with fresh ingredients',
                    image=
                    'https://images.unsplash.com/photo-1617093727343-374698b1b08d?w=400&h=300&fit=crop',
                    user_id=vendor_user3.id)
                db.session.add(vendor3)

                db.session.commit()

                # Updated menu items with working image URLs
                items = [
                    # Pizza Corner items
                    MenuItem(
                        name='Margherita Pizza',
                        price=12.99,
                        description='Fresh tomatoes, mozzarella, and basil',
                        image=
                        'https://images.unsplash.com/photo-1604382354936-07c5d9983bd3?w=300&h=200&fit=crop',
                        vendor_id=vendor1.id),
                    MenuItem(
                        name='Pepperoni Pizza',
                        price=15.99,
                        description='Classic pepperoni with melted cheese',
                        image=
                        'https://images.unsplash.com/photo-1628840042765-356cda07504e?w=300&h=200&fit=crop',
                        vendor_id=vendor1.id),
                    MenuItem(
                        name='Caesar Salad',
                        price=8.99,
                        description=
                        'Crisp romaine lettuce with parmesan and croutons',
                        image=
                        'https://images.unsplash.com/photo-1546793665-c74683f339c1?w=300&h=200&fit=crop',
                        vendor_id=vendor1.id),

                    # Burger Palace items
                    MenuItem(
                        name='Classic Cheeseburger',
                        price=9.99,
                        description=
                        'Beef patty with cheese, lettuce, and tomato',
                        image=
                        'https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=300&h=200&fit=crop',
                        vendor_id=vendor2.id),
                    MenuItem(
                        name='Bacon Deluxe',
                        price=12.99,
                        description='Double beef patty with crispy bacon',
                        image=
                        'https://images.unsplash.com/photo-1572802419224-296b0aeee0d9?w=300&h=200&fit=crop',
                        vendor_id=vendor2.id),
                    MenuItem(
                        name='Sweet Potato Fries',
                        price=5.99,
                        description='Crispy sweet potato fries with aioli dip',
                        image=
                        'https://images.unsplash.com/photo-1573080496219-bb080dd4f877?w=300&h=200&fit=crop',
                        vendor_id=vendor2.id),

                    # Asian Delight items
                    MenuItem(
                        name='Chicken Teriyaki Bowl',
                        price=11.99,
                        description=
                        'Grilled chicken with teriyaki sauce over rice',
                        image=
                        'https://images.unsplash.com/photo-1546833999-b9f581a1996d?w=300&h=200&fit=crop',
                        vendor_id=vendor3.id),
                    MenuItem(
                        name='Vegetable Pad Thai',
                        price=10.99,
                        description='Stir-fried noodles with fresh vegetables',
                        image=
                        'https://images.unsplash.com/photo-1559314809-0f31657def5d?w=300&h=200&fit=crop',
                        vendor_id=vendor3.id),
                    MenuItem(
                        name='Miso Soup',
                        price=4.99,
                        description='Traditional Japanese soup with tofu',
                        image=
                        'https://images.unsplash.com/photo-1606491956689-2ea866880c84?w=300&h=200&fit=crop',
                        vendor_id=vendor3.id),
                ]

                for item in items:
                    db.session.add(item)

                db.session.commit()
                print("Database initialized with sample data!")
        except OperationalError as e:
            print(f"Database connection error during initialization: {e}")
        except Exception as e:
            db.session.rollback()
            print(f"Error initializing database: {e}")


@app.teardown_appcontext
def shutdown_session(exception=None):
    db.session.remove()


if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)
