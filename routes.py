import os
from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request, session, send_from_directory, current_app, make_response
from flask_login import login_user, logout_user, current_user, login_required
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from io import BytesIO

from models import db, User, Category, Product, Cart, CartItem, Order, OrderItem, Wishlist
from forms import RegistrationForm, LoginForm, CheckoutForm, ProductForm

# ReportLab imports for PDF generation
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

main_bp = Blueprint('main', __name__)

# File Upload Helper
def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']

# Custom context processor to inject categories, cart item count, and wishlist count globally
@main_bp.app_context_processor
def inject_global_data():
    categories = Category.query.all()
    cart_count = 0
    wishlist_count = 0
    
    if current_user.is_authenticated:
        # DB Cart count
        cart = Cart.query.filter_by(user_id=current_user.id).first()
        if cart:
            cart_count = sum(item.quantity for item in cart.items)
        # Wishlist count
        wishlist_count = Wishlist.query.filter_by(user_id=current_user.id).count()
    else:
        # Session Cart count
        session_cart = session.get('cart', {})
        cart_count = sum(qty for qty in session_cart.values())
        
    return dict(categories=categories, cart_count=cart_count, wishlist_count=wishlist_count)

# Serve uploaded images
@main_bp.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(current_app.config['UPLOAD_FOLDER'], filename)

# Home page / Product Catalog
@main_bp.route('/')
@main_bp.route('/index')
def index():
    # Filters & Query Parameters
    search_query = request.args.get('search', '')
    category_id = request.args.get('category_id', type=int)
    min_price = request.args.get('min_price', type=float)
    max_price = request.args.get('max_price', type=float)
    sort_by = request.args.get('sort_by', 'default')
    page = request.args.get('page', 1, type=int)
    per_page = 6
    
    # Query building
    query = Product.query
    
    if search_query:
        query = query.filter(Product.name.like(f"%{search_query}%") | Product.description.like(f"%{search_query}%"))
        
    if category_id:
        query = query.filter(Product.category_id == category_id)
        
    if min_price is not None:
        query = query.filter(Product.price >= min_price)
        
    if max_price is not None:
        query = query.filter(Product.price <= max_price)
        
    # Sorting
    if sort_by == 'price_asc':
        query = query.order_by(Product.price.asc())
    elif sort_by == 'price_desc':
        query = query.order_by(Product.price.desc())
    elif sort_by == 'rating':
        query = query.order_by(Product.rating.desc())
    else:
        query = query.order_by(Product.id.desc())
        
    # Pagination
    pagination = query.paginate(page=page, per_page=per_page)
    products = pagination.items
    
    # Current wishlist items for highlighting in UI
    user_wishlist = []
    if current_user.is_authenticated:
        user_wishlist = [w.product_id for w in Wishlist.query.filter_by(user_id=current_user.id).all()]
        
    return render_template('index.html', 
                           products=products, 
                           pagination=pagination,
                           search_query=search_query,
                           category_id=category_id,
                           min_price=min_price,
                           max_price=max_price,
                           sort_by=sort_by,
                           user_wishlist=user_wishlist)

# Product details page
@main_bp.route('/product/<int:product_id>')
def product_details(product_id):
    product = Product.query.get_or_404(product_id)
    is_in_wishlist = False
    if current_user.is_authenticated:
        is_in_wishlist = Wishlist.query.filter_by(user_id=current_user.id, product_id=product_id).first() is not None
    return render_template('product.html', product=product, is_in_wishlist=is_in_wishlist)

# Authentication: Register
@main_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    form = RegistrationForm()
    if form.validate_on_submit():
        hashed_password = generate_password_hash(form.password.data)
        user = User(
            username=form.username.data,
            email=form.email.data,
            password_hash=hashed_password,
            phone=form.phone.data,
            address=form.address.data
        )
        db.session.add(user)
        db.session.commit()
        
        flash('Account created successfully! You can now log in.', 'success')
        return redirect(url_for('main.login'))
    return render_template('register.html', form=form)

# Authentication: Login
@main_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and check_password_hash(user.password_hash, form.password.data):
            login_user(user)
            
            # Sync session-based cart with DB cart
            session_cart = session.get('cart', {})
            if session_cart:
                cart = Cart.query.filter_by(user_id=user.id).first()
                if not cart:
                    cart = Cart(user_id=user.id)
                    db.session.add(cart)
                    db.session.commit()
                
                for p_id, qty in session_cart.items():
                    item = CartItem.query.filter_by(cart_id=cart.id, product_id=p_id).first()
                    if item:
                        item.quantity += qty
                    else:
                        new_item = CartItem(cart_id=cart.id, product_id=p_id, quantity=qty)
                        db.session.add(new_item)
                db.session.commit()
                # Clear session cart after sync
                session.pop('cart', None)
                
            flash(f'Welcome back, {user.username}!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('main.index'))
        else:
            flash('Login unsuccessful. Please check email and password.', 'danger')
    return render_template('login.html', form=form)

# Authentication: Logout
@main_bp.route('/logout')
def logout():
    logout_user()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('main.index'))

# Helper function to compute Cart Totals
def get_cart_data():
    cart_items_data = []
    subtotal = 0.0
    
    if current_user.is_authenticated:
        cart = Cart.query.filter_by(user_id=current_user.id).first()
        if cart:
            for item in cart.items:
                p = item.product
                total_p = p.price * item.quantity
                subtotal += total_p
                cart_items_data.append({
                    'product_id': p.id,
                    'name': p.name,
                    'price': p.price,
                    'image_filename': p.image_filename,
                    'quantity': item.quantity,
                    'total_price': total_p,
                    'stock': p.stock
                })
    else:
        session_cart = session.get('cart', {})
        for p_id, qty in session_cart.items():
            p = Product.query.get(p_id)
            if p:
                total_p = p.price * qty
                subtotal += total_p
                cart_items_data.append({
                    'product_id': p.id,
                    'name': p.name,
                    'price': p.price,
                    'image_filename': p.image_filename,
                    'quantity': qty,
                    'total_price': total_p,
                    'stock': p.stock
                })
                
    # Coupon and Extra Calculations
    coupon = session.get('coupon_code')
    discount = 0.0
    if coupon == 'SAVE10':
        discount = subtotal * 0.10
    elif coupon == 'WELCOME5':
        discount = 5.0 if subtotal >= 20.0 else 0.0
        
    tax = (subtotal - discount) * 0.08 # 8% Tax
    
    # Shipping charges calculation
    shipping = 15.0 if (subtotal - discount) < 100.0 else 0.0
    if subtotal == 0:
        shipping = 0.0
        tax = 0.0
        
    grand_total = subtotal - discount + tax + shipping
    
    return {
        'cart_items': cart_items_data,
        'subtotal': round(subtotal, 2),
        'discount': round(discount, 2),
        'tax': round(tax, 2),
        'shipping': round(shipping, 2),
        'grand_total': round(grand_total, 2),
        'coupon': coupon
    }

# Cart display page
@main_bp.route('/cart')
@login_required
def cart():
    cart_data = get_cart_data()
    return render_template('cart.html', cart_data=cart_data)

# Add to Cart action
@main_bp.route('/cart/add/<int:product_id>')
@login_required
def add_to_cart(product_id):
    product = Product.query.get_or_404(product_id)
    qty = request.args.get('qty', 1, type=int)
    
    # Stock Validation
    if product.stock <= 0:
        flash('Sorry, this product is out of stock!', 'warning')
        return redirect(request.referrer or url_for('main.index'))
    if qty > product.stock:
        qty = product.stock
        flash(f'Quantity adjusted to maximum available stock ({product.stock}).', 'info')
        
    if current_user.is_authenticated:
        cart = Cart.query.filter_by(user_id=current_user.id).first()
        if not cart:
            cart = Cart(user_id=current_user.id)
            db.session.add(cart)
            db.session.commit()
            
        item = CartItem.query.filter_by(cart_id=cart.id, product_id=product_id).first()
        if item:
            if item.quantity + qty > product.stock:
                item.quantity = product.stock
                flash(f'Quantity adjusted to maximum available stock ({product.stock}).', 'info')
            else:
                item.quantity += qty
        else:
            new_item = CartItem(cart_id=cart.id, product_id=product_id, quantity=qty)
            db.session.add(new_item)
        db.session.commit()
    else:
        session_cart = session.get('cart', {})
        current_qty = session_cart.get(str(product_id), 0)
        if current_qty + qty > product.stock:
            session_cart[str(product_id)] = product.stock
            flash(f'Quantity adjusted to maximum available stock ({product.stock}).', 'info')
        else:
            session_cart[str(product_id)] = current_qty + qty
        session['cart'] = session_cart
        session.modified = True
        
    flash(f'Added {product.name} to your cart.', 'success')
    return redirect(request.referrer or url_for('main.cart'))

# Update Cart quantity
@main_bp.route('/cart/update/<int:product_id>', methods=['POST'])
@login_required
def update_cart(product_id):
    product = Product.query.get_or_404(product_id)
    qty = request.form.get('quantity', 1, type=int)
    
    if qty <= 0:
        return redirect(url_for('main.remove_from_cart', product_id=product_id))
        
    if qty > product.stock:
        qty = product.stock
        flash(f'Only {product.stock} items in stock. Quantity limited.', 'warning')
        
    if current_user.is_authenticated:
        cart = Cart.query.filter_by(user_id=current_user.id).first()
        if cart:
            item = CartItem.query.filter_by(cart_id=cart.id, product_id=product_id).first()
            if item:
                item.quantity = qty
                db.session.commit()
    else:
        session_cart = session.get('cart', {})
        if str(product_id) in session_cart:
            session_cart[str(product_id)] = qty
            session['cart'] = session_cart
            session.modified = True
            
    flash('Cart updated successfully.', 'success')
    return redirect(url_for('main.cart'))

# Remove item from Cart
@main_bp.route('/cart/remove/<int:product_id>')
@login_required
def remove_from_cart(product_id):
    if current_user.is_authenticated:
        cart = Cart.query.filter_by(user_id=current_user.id).first()
        if cart:
            item = CartItem.query.filter_by(cart_id=cart.id, product_id=product_id).first()
            if item:
                db.session.delete(item)
                db.session.commit()
    else:
        session_cart = session.get('cart', {})
        if str(product_id) in session_cart:
            session_cart.pop(str(product_id))
            session['cart'] = session_cart
            session.modified = True
            
    flash('Item removed from cart.', 'info')
    return redirect(url_for('main.cart'))

# Apply Discount Coupon
@main_bp.route('/cart/coupon', methods=['POST'])
@login_required
def apply_coupon():
    coupon = request.form.get('coupon_code', '').strip().upper()
    if coupon in ['SAVE10', 'WELCOME5']:
        session['coupon_code'] = coupon
        flash(f'Coupon "{coupon}" applied successfully!', 'success')
    else:
        session.pop('coupon_code', None)
        flash('Invalid coupon code.', 'danger')
    return redirect(url_for('main.cart'))

# Clear Cart
@main_bp.route('/cart/clear')
@login_required
def clear_cart():
    if current_user.is_authenticated:
        cart = Cart.query.filter_by(user_id=current_user.id).first()
        if cart:
            CartItem.query.filter_by(cart_id=cart.id).delete()
            db.session.commit()
    else:
        session.pop('cart', None)
    session.pop('coupon_code', None)
    flash('Cart cleared.', 'info')
    return redirect(url_for('main.cart'))

# Wishlist view page
@main_bp.route('/wishlist')
@login_required
def wishlist():
    wish_items = Wishlist.query.filter_by(user_id=current_user.id).all()
    return render_template('wishlist.html', wish_items=wish_items)

# Toggle product in Wishlist
@main_bp.route('/wishlist/toggle/<int:product_id>')
@login_required
def toggle_wishlist(product_id):
    product = Product.query.get_or_404(product_id)
    wish = Wishlist.query.filter_by(user_id=current_user.id, product_id=product_id).first()
    if wish:
        db.session.delete(wish)
        db.session.commit()
        flash(f'Removed {product.name} from wishlist.', 'info')
    else:
        new_wish = Wishlist(user_id=current_user.id, product_id=product_id)
        db.session.add(new_wish)
        db.session.commit()
        flash(f'Added {product.name} to wishlist.', 'success')
    return redirect(request.referrer or url_for('main.index'))

# Checkout Page
@main_bp.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    cart_data = get_cart_data()
    if not cart_data['cart_items']:
        flash('Your cart is empty. Add products to check out.', 'warning')
        return redirect(url_for('main.index'))
        
    form = CheckoutForm()
    
    # Pre-populate form with user details if available
    if request.method == 'GET':
        form.customer_name.data = current_user.username
        form.email.data = current_user.email
        form.phone.data = current_user.phone
        form.shipping_address.data = current_user.address
        
    if form.validate_on_submit():
        # Double check stock before finalizing order
        for item in cart_data['cart_items']:
            p = Product.query.get(item['product_id'])
            if p.stock < item['quantity']:
                flash(f'Out of stock: {p.name} only has {p.stock} units left.', 'danger')
                return redirect(url_for('main.cart'))
                
        # Create Order record
        order = Order(
            user_id=current_user.id,
            customer_name=form.customer_name.data,
            email=form.email.data,
            phone=form.phone.data,
            shipping_address=form.shipping_address.data,
            payment_method=form.payment_method.data,
            total_amount=cart_data['subtotal'],
            discount_amount=cart_data['discount'],
            tax_amount=cart_data['tax'],
            shipping_charges=cart_data['shipping'],
            grand_total=cart_data['grand_total'],
            status='Confirmed' if form.payment_method.data != 'Cash on Delivery' else 'Pending'
        )
        db.session.add(order)
        db.session.commit() # Generate Order ID
        
        # Create OrderItem records & deduct stock
        for item in cart_data['cart_items']:
            p = Product.query.get(item['product_id'])
            # Deduct stock
            p.stock -= item['quantity']
            
            order_item = OrderItem(
                order_id=order.id,
                product_id=p.id,
                quantity=item['quantity'],
                price=item['price']
            )
            db.session.add(order_item)
            
        db.session.commit()
        
        # Clear database cart
        cart = Cart.query.filter_by(user_id=current_user.id).first()
        if cart:
            CartItem.query.filter_by(cart_id=cart.id).delete()
            db.session.commit()
            
        # Clear applied coupon from session
        session.pop('coupon_code', None)
        
        flash('Thank you! Your order has been placed successfully.', 'success')
        return redirect(url_for('main.order_confirmation', order_id=order.id))
        
    return render_template('checkout.html', form=form, cart_data=cart_data)

# Order Confirmation
@main_bp.route('/order-confirmation/<int:order_id>')
@login_required
def order_confirmation(order_id):
    order = Order.query.get_or_404(order_id)
    # Security: users can only view their own orders unless they are admin
    if order.user_id != current_user.id and current_user.role != 'admin':
        flash('Unauthorized access to order invoice.', 'danger')
        return redirect(url_for('main.index'))
    return render_template('invoice.html', order=order)

# Order History for users
@main_bp.route('/orders')
@login_required
def orders_history():
    orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.date_time.desc()).all()
    return render_template('orders.html', orders=orders)

# User Profile Page
@main_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        phone = request.form.get('phone', '').strip()
        address = request.form.get('address', '').strip()
        current_user.phone = phone if phone else None
        current_user.address = address if address else None
        db.session.commit()
        flash('Profile updated successfully.', 'success')
        return redirect(url_for('main.profile'))
    
    order_count = Order.query.filter_by(user_id=current_user.id).count()
    return render_template('profile.html', order_count=order_count)

# Download Invoice as PDF
@main_bp.route('/order-invoice-pdf/<int:order_id>')
@login_required
def order_invoice_pdf(order_id):
    order = Order.query.get_or_404(order_id)
    if order.user_id != current_user.id and current_user.role != 'admin':
        flash('Unauthorized access to invoice.', 'danger')
        return redirect(url_for('main.index'))
        
    # Generate PDF in memory using ReportLab
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
    
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'InvoiceTitle',
        parent=styles['Heading1'],
        fontSize=24,
        leading=28,
        textColor=colors.HexColor('#0d6efd'),
        spaceAfter=15
    )
    section_style = ParagraphStyle(
        'SectionHeader',
        parent=styles['Heading2'],
        fontSize=14,
        leading=18,
        textColor=colors.HexColor('#212529'),
        spaceAfter=10
    )
    body_style = ParagraphStyle(
        'InvoiceBody',
        parent=styles['Normal'],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#495057')
    )
    
    story = []
    
    # Document Header
    story.append(Paragraph("INVOICE / RECEIPT", title_style))
    story.append(Paragraph(f"<b>Order ID:</b> #{order.id}", body_style))
    story.append(Paragraph(f"<b>Date & Time:</b> {order.date_time.strftime('%Y-%m-%d %H:%M:%S')}", body_style))
    story.append(Paragraph(f"<b>Payment Method:</b> {order.payment_method}", body_style))
    story.append(Paragraph(f"<b>Order Status:</b> {order.status}", body_style))
    story.append(Spacer(1, 15))
    
    # Customer Details
    story.append(Paragraph("Shipping Details", section_style))
    story.append(Paragraph(f"<b>Name:</b> {order.customer_name}", body_style))
    story.append(Paragraph(f"<b>Email:</b> {order.email}", body_style))
    story.append(Paragraph(f"<b>Phone:</b> {order.phone}", body_style))
    story.append(Paragraph(f"<b>Address:</b> {order.shipping_address}", body_style))
    story.append(Spacer(1, 15))
    
    # Order Items Table
    story.append(Paragraph("Purchased Items", section_style))
    
    table_data = [['Product Name', 'Price', 'Quantity', 'Total']]
    for item in order.items:
        table_data.append([
            item.product.name,
            f"${item.price:.2f}",
            str(item.quantity),
            f"${(item.price * item.quantity):.2f}"
        ])
        
    table_data.append(['', '', 'Subtotal:', f"${order.total_amount:.2f}"])
    if order.discount_amount > 0:
        table_data.append(['', '', 'Discount:', f"-${order.discount_amount:.2f}"])
    table_data.append(['', '', 'Tax (8%):', f"${order.tax_amount:.2f}"])
    table_data.append(['', '', 'Shipping:', f"${order.shipping_charges:.2f}"])
    table_data.append(['', '', 'Grand Total:', f"${order.grand_total:.2f}"])
    
    t = Table(table_data, colWidths=[250, 80, 100, 100])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0d6efd')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('BOTTOMPADDING', (0,0), (-1,0), 8),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#dee2e6')),
        ('BACKGROUND', (2,-5), (-1,-1), colors.HexColor('#f8f9fa')),
        ('FONTNAME', (2,-1), (-1,-1), 'Helvetica-Bold'),
        ('LINEBELOW', (0,-1), (-1,-1), 1.5, colors.HexColor('#212529')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    
    story.append(t)
    
    # Build Document
    doc.build(story)
    
    pdf_out = buffer.getvalue()
    buffer.close()
    
    response = make_response(pdf_out)
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'attachment; filename=invoice_order_{order.id}.pdf'
    
    return response

# ADMIN PORTAL VIEWS

# Admin Dashboard
@main_bp.route('/admin')
@login_required
def admin_dashboard():
    if current_user.role != 'admin':
        flash('Access denied. Admin portal only.', 'danger')
        return redirect(url_for('main.index'))
        
    # Statistics
    total_products = Product.query.count()
    total_orders = Order.query.count()
    total_customers = User.query.filter_by(role='customer').count()
    
    # Revenue Calculation (sum of grand_total of all orders)
    orders = Order.query.all()
    total_revenue = sum(order.grand_total for order in orders)
    
    # Recent orders, products, and users
    recent_orders = Order.query.order_by(Order.date_time.desc()).limit(5).all()
    recent_products = Product.query.order_by(Product.id.desc()).limit(5).all()
    recent_users = User.query.filter_by(role='customer').order_by(User.id.desc()).limit(5).all()
    
    return render_template('admin.html',
                           total_products=total_products,
                           total_orders=total_orders,
                           total_customers=total_customers,
                           total_revenue=round(total_revenue, 2),
                           recent_orders=recent_orders,
                           recent_products=recent_products,
                           recent_users=recent_users)

# Admin view products
@main_bp.route('/admin/products')
@login_required
def admin_products():
    if current_user.role != 'admin':
        flash('Access denied. Admin portal only.', 'danger')
        return redirect(url_for('main.index'))
    products = Product.query.order_by(Product.id.desc()).all()
    return render_template('admin_products.html', products=products)

# Admin Add Product
@main_bp.route('/admin/product/add', methods=['GET', 'POST'])
@login_required
def admin_add_product():
    if current_user.role != 'admin':
        flash('Access denied. Admin portal only.', 'danger')
        return redirect(url_for('main.index'))
        
    form = ProductForm()
    # Dynamic category loading
    form.category_id.choices = [(c.id, c.name) for c in Category.query.all()]
    
    if form.validate_on_submit():
        filename = None
        if form.image.data:
            file = form.image.data
            if allowed_file(file.filename):
                filename = secure_filename(file.filename)
                # Ensure unique filename
                filename = f"prod_{datetime.now().strftime('%Y%m%d%H%M%S')}_{filename}"
                file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], filename))
                
        product = Product(
            name=form.name.data,
            description=form.description.data,
            price=float(form.price.data),
            stock=form.stock.data,
            category_id=form.category_id.data,
            image_filename=filename
        )
        db.session.add(product)
        db.session.commit()
        flash(f'Product "{product.name}" created successfully.', 'success')
        return redirect(url_for('main.admin_dashboard'))
        
    return render_template('admin_product_form.html', form=form, title="Add New Product")

# Admin Edit Product
@main_bp.route('/admin/product/edit/<int:product_id>', methods=['GET', 'POST'])
@login_required
def admin_edit_product(product_id):
    if current_user.role != 'admin':
        flash('Access denied. Admin portal only.', 'danger')
        return redirect(url_for('main.index'))
        
    product = Product.query.get_or_404(product_id)
    form = ProductForm(obj=product)
    form.category_id.choices = [(c.id, c.name) for c in Category.query.all()]
    
    if form.validate_on_submit():
        if form.image.data:
            file = form.image.data
            if allowed_file(file.filename):
                filename = secure_filename(file.filename)
                filename = f"prod_{datetime.now().strftime('%Y%m%d%H%M%S')}_{filename}"
                file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], filename))
                # Delete old file if exists
                if product.image_filename:
                    old_path = os.path.join(current_app.config['UPLOAD_FOLDER'], product.image_filename)
                    if os.path.exists(old_path):
                        try:
                            os.remove(old_path)
                        except Exception:
                            pass
                product.image_filename = filename
                
        product.name = form.name.data
        product.description = form.description.data
        product.price = float(form.price.data)
        product.stock = form.stock.data
        product.category_id = form.category_id.data
        
        db.session.commit()
        flash(f'Product "{product.name}" updated successfully.', 'success')
        return redirect(url_for('main.admin_products'))
        
    return render_template('admin_product_form.html', form=form, product=product, title="Edit Product")

# Admin Delete Product
@main_bp.route('/admin/product/delete/<int:product_id>', methods=['POST'])
@login_required
def admin_delete_product(product_id):
    if current_user.role != 'admin':
        flash('Access denied. Admin portal only.', 'danger')
        return redirect(url_for('main.index'))
        
    product = Product.query.get_or_404(product_id)
    
    # Delete associated image
    if product.image_filename:
        image_path = os.path.join(current_app.config['UPLOAD_FOLDER'], product.image_filename)
        if os.path.exists(image_path):
            try:
                os.remove(image_path)
            except Exception:
                pass
                
    db.session.delete(product)
    db.session.commit()
    flash(f'Product has been deleted.', 'success')
    return redirect(url_for('main.admin_products'))

# Admin Orders view
@main_bp.route('/admin/orders')
@login_required
def admin_orders():
    if current_user.role != 'admin':
        flash('Access denied. Admin portal only.', 'danger')
        return redirect(url_for('main.index'))
        
    orders = Order.query.order_by(Order.date_time.desc()).all()
    return render_template('admin_orders.html', orders=orders)

# Admin Order Status Update
@main_bp.route('/admin/order/status/<int:order_id>', methods=['POST'])
@login_required
def admin_update_order_status(order_id):
    if current_user.role != 'admin':
        flash('Access denied. Admin portal only.', 'danger')
        return redirect(url_for('main.index'))
        
    order = Order.query.get_or_404(order_id)
    new_status = request.form.get('status')
    if new_status in ['Pending', 'Confirmed', 'Shipped', 'Delivered', 'Cancelled']:
        order.status = new_status
        db.session.commit()
        flash(f'Order #{order.id} status updated to {new_status}.', 'success')
    return redirect(url_for('main.admin_orders'))
