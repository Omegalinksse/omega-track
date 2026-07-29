from functools import wraps
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_mail import Mail, Message
from models import db, User, Product, Transaction, AuditLog

app = Flask(__name__)
app.config['SECRET_KEY'] = 'omegatrack_award_winning_key_2026'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///omega_track.db'

# Flask-Mail SMTP Configuration for Gmail Password Reset
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'your_business_gmail@gmail.com' # Replace with actual email if configured
app.config['MAIL_PASSWORD'] = 'your_gmail_app_password'     # Replace with actual app password

db.init_app(app)
mail = Mail(app)

login_manager = LoginManager(app)
login_manager.login_view = 'landing'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- ROLE-BASED ACCESS CONTROL (RBAC) ---
def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated or current_user.role not in roles:
                flash("Access Denied: Insufficient Role Privileges.", "danger")
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# --- INITIALIZE CLEAN DATABASE (NO FORCED SEEDS) ---
with app.app_context():
    db.create_all()

# --- PUBLIC & AUTHENTICATION ROUTES ---
@app.route('/')
def landing():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/login', methods=['POST'])
def login():
    identity = request.form.get('identity')  # Accepts username or email
    password = request.form.get('password')
    
    user = User.query.filter((User.email == identity) | (User.username == identity)).first()
    
    if user and user.check_password(password):
        login_user(user)
        return redirect(url_for('dashboard'))
    
    flash('Invalid username/email or password. Access Denied.', 'danger')
    return redirect(url_for('landing'))

@app.route('/register-owner', methods=['POST'])
def register_owner():
    business_name = request.form.get('business_name')
    business_category = request.form.get('business_category')
    email = request.form.get('email')
    password = request.form.get('password')
    confirm_password = request.form.get('confirm_password')

    if password != confirm_password:
        flash('Passwords do not match. Please try again.', 'danger')
        return redirect(url_for('landing'))

    if User.query.filter_by(email=email).first():
        flash('An account with this email address already exists.', 'danger')
        return redirect(url_for('landing'))

    # Create primary business owner
    new_owner = User(
        username=email,
        email=email,
        role='Owner',
        branch='Headquarters (Main)',
        business_name=business_name,
        business_category=business_category
    )
    new_owner.set_password(password)
    db.session.add(new_owner)
    db.session.commit()

    login_user(new_owner)
    flash(f'Business "{business_name}" registered successfully! Welcome to your Owner Portal.', 'success')
    return redirect(url_for('dashboard'))

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('landing'))

# --- FORGOT & RESET PASSWORD LOGIC ---
@app.route('/forgot-password', methods=['POST'])
def forgot_password():
    email = request.form.get('email')
    user = User.query.filter_by(email=email).first()

    if user:
        token = user.generate_reset_token()
        db.session.commit()

        reset_url = url_for('reset_password', token=token, _external=True)
        try:
            msg = Message(
                "OmegaTrack Password Reset",
                sender=app.config.get('MAIL_USERNAME', 'no-reply@omegatrack.com'),
                recipients=[user.email]
            )
            msg.body = f"Hello,\n\nPlease click the link below to reset your password:\n{reset_url}\n\nLink expires in 1 hour."
            mail.send(msg)
            flash('Password reset instructions sent to your email.', 'info')
        except Exception:
            flash(f'Reset link generated: {reset_url}', 'warning')
    else:
        flash('If that email exists, password reset instructions have been dispatched.', 'info')

    return redirect(url_for('landing'))

@app.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    user = User.query.filter_by(reset_token=token).first()

    if not user or user.reset_token_expiration < datetime.utcnow():
        flash('Invalid or expired password reset link.', 'danger')
        return redirect(url_for('landing'))

    if request.method == 'POST':
        new_password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        if new_password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('reset_password.html', token=token)

        user.set_password(new_password)
        user.reset_token = None
        user.reset_token_expiration = None
        db.session.commit()

        flash('Your password has been updated! You can now log in.', 'success')
        return redirect(url_for('landing'))

    return render_template('reset_password.html', token=token)

# --- DASHBOARD & CONTROL PANELS ---
@app.route('/dashboard')
@login_required
def dashboard():
    # Search and Filter Parameters
    category_filter = request.args.get('category', 'All')
    search_query = request.args.get('search', '').strip()

    # Base Product Query
    product_query = Product.query
    if category_filter != 'All':
        product_query = product_query.filter_by(category=category_filter)
    if search_query:
        product_query = product_query.filter(Product.name.ilike(f'%{search_query}%'))

    products = product_query.all()
    categories = [c[0] for c in db.session.query(Product.category).distinct().all()]

    low_stock = Product.query.filter(Product.quantity <= Product.low_stock_threshold).all()

    # Filter transactions based on Role (Owners view all; Members view branch transactions)
    if current_user.role == 'Owner':
        transactions = Transaction.query.order_by(Transaction.timestamp.desc()).all()
        users = User.query.all()
    else:
        transactions = Transaction.query.filter_by(branch=current_user.branch).order_by(Transaction.timestamp.desc()).all()
        users = User.query.filter_by(branch=current_user.branch).all()

    total_revenue = sum(t.total_amount for t in transactions)
    pos_revenue = sum(t.total_amount for t in transactions if t.payment_method == 'POS Transfer')
    cash_revenue = sum(t.total_amount for t in transactions if t.payment_method == 'Cash')
    credit_revenue = sum(t.total_amount for t in transactions if t.payment_method == 'Credit/Debt')

    return render_template(
        'dashboard.html',
        products=products,
        categories=categories,
        low_stock=low_stock,
        transactions=transactions,
        total_revenue=total_revenue,
        pos_revenue=pos_revenue,
        cash_revenue=cash_revenue,
        credit_revenue=credit_revenue,
        users=users,
        selected_category=category_filter,
        search_query=search_query
    )

@app.route('/product/add', methods=['POST'])
@login_required
@role_required('Owner', 'Branch Manager')
def add_product():
    name = request.form['name']
    category = request.form['category']
    quantity = int(request.form['quantity'])
    threshold = int(request.form.get('threshold', 5))
    price = float(request.form['price'])
    branch = request.form.get('branch', current_user.branch)

    new_p = Product(name=name, category=category, quantity=quantity, low_stock_threshold=threshold, price=price, branch=branch)
    db.session.add(new_p)
    db.session.commit()
    flash(f'Product "{name}" added to inventory.', 'success')
    return redirect(url_for('dashboard'))

@app.route('/product/sell/<int:product_id>', methods=['POST'])
@login_required
def sell_product(product_id):
    product = Product.query.get_or_404(product_id)
    sell_qty = int(request.form['quantity'])
    payment = request.form.get('payment_method', 'Cash')

    if sell_qty > product.quantity:
        flash(f'Insufficient stock! Only {product.quantity} items remaining.', 'danger')
        return redirect(url_for('dashboard'))

    product.quantity -= sell_qty
    total = sell_qty * product.price

    sale = Transaction(
        product_name=product.name,
        quantity=sell_qty,
        total_amount=total,
        payment_method=payment,
        cashier_name=current_user.username,
        branch=current_user.branch
    )
    db.session.add(sale)
    db.session.commit()
    flash(f'Sale recorded: ₦{total:,.2f} via {payment}', 'success')
    return redirect(url_for('dashboard'))

@app.route('/create-staff', methods=['POST'])
@login_required
@role_required('Owner', 'Branch Manager')
def create_staff():
    full_name = request.form.get('full_name')
    role = request.form.get('role')
    branch = request.form.get('branch')
    password = request.form.get('password')

    generated_username = full_name.lower().replace(' ', '.')
    generated_email = f"{generated_username}@omegatrack.internal"

    if User.query.filter_by(username=generated_username).first():
        generated_username += str(User.query.count() + 1)

    new_staff = User(
        username=generated_username,
        email=generated_email,
        role=role,
        branch=branch
    )
    new_staff.set_password(password)
    
    log = AuditLog(
        action=f'Registered staff account "{full_name}" as {role}',
        performed_by=current_user.username,
        branch=branch
    )
    
    db.session.add(new_staff)
    db.session.add(log)
    db.session.commit()

    flash(f'Staff created! Login Username: {generated_username}', 'success')
    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    app.run(debug=True)
