from app import create_app
from models import db, User, Category, Product
from werkzeug.security import generate_password_hash

def init_database():
    app = create_app()
    with app.app_context():
        # Recreate database
        db.drop_all()
        db.create_all()
        
        # Create admin user
        admin_user = User(
            username='admin',
            email='admin@ecommerce.com',
            password_hash=generate_password_hash('admin123'),
            role='admin',
            phone='1234567890',
            address='Admin Office, Main Building'
        )
        
        # Create default customer user
        customer_user = User(
            username='john_doe',
            email='john@example.com',
            password_hash=generate_password_hash('password123'),
            role='customer',
            phone='9876543210',
            address='123 Main St, New York, NY 10001'
        )
        
        db.session.add(admin_user)
        db.session.add(customer_user)
        
        # Create categories
        electronics = Category(name='Electronics', description='Gadgets, phones, laptops, and more')
        fashion = Category(name='Fashion', description='Clothing, footwear, and accessories')
        home = Category(name='Home & Living', description='Furniture, kitchenware, and decor')
        books = Category(name='Books & Media', description='Novels, textbooks, and audiobooks')
        
        db.session.add_all([electronics, fashion, home, books])
        db.session.commit()
        
        # Create sample products
        products = [
            Product(
                name='Wireless Noise-Cancelling Headphones',
                description='High-fidelity wireless headphones with active noise cancelling, 30-hour battery life, and comfortable over-ear design.',
                price=199.99,
                stock=25,
                rating=4.7,
                image_filename='headphones.jpg',
                category_id=electronics.id
            ),
            Product(
                name='Smart Fitness Watch',
                description='Track your workouts, heart rate, sleep cycles, and stay connected with notifications. Water-resistant up to 50m.',
                price=129.99,
                stock=40,
                rating=4.5,
                image_filename='smartwatch.jpg',
                category_id=electronics.id
            ),
            Product(
                name='Classic Leather Jacket',
                description='Timeless design crafted from premium genuine leather. Features multiple utility pockets and comfortable inner lining.',
                price=89.99,
                stock=15,
                rating=4.3,
                image_filename='jacket.jpg',
                category_id=fashion.id
            ),
            Product(
                name='Casual Canvas Sneakers',
                description='Lightweight, breathable canvas sneakers perfect for everyday wear. Features non-slip rubber soles.',
                price=45.50,
                stock=50,
                rating=4.2,
                image_filename='sneakers.jpg',
                category_id=fashion.id
            ),
            Product(
                name='Ergonomic Office Chair',
                description='Adjustable armrests, lumbar support, and breathable mesh back. Designed to keep you comfortable during long working hours.',
                price=149.99,
                stock=10,
                rating=4.6,
                image_filename='chair.jpg',
                category_id=home.id
            ),
            Product(
                name='Stainless Steel Water Bottle',
                description='Double-walled vacuum insulated water bottle. Keeps drinks cold for 24 hours or hot for 12 hours.',
                price=24.95,
                stock=80,
                rating=4.8,
                image_filename='bottle.jpg',
                category_id=home.id
            ),
            Product(
                name='The Great Gatsby',
                description='F. Scott Fitzgerald\'s landmark novel, exploring themes of wealth, love, and class in the roaring twenties.',
                price=9.99,
                stock=100,
                rating=4.9,
                image_filename='gatsby.jpg',
                category_id=books.id
            ),
            Product(
                name='Python Programming Mastery',
                description='A comprehensive guide to learning Python. From basic syntax to advanced algorithms, data science, and web development.',
                price=34.99,
                stock=60,
                rating=4.8,
                image_filename='python_book.jpg',
                category_id=books.id
            ),
            Product(
                name='4K Action Camera',
                description='Waterproof action camera with 4K video recording, built-in Wi-Fi, and 170-degree wide-angle lens. Perfect for outdoor adventures.',
                price=89.50,
                stock=30,
                rating=4.4,
                image_filename=None,
                category_id=electronics.id
            ),
            Product(
                name='Portable Bluetooth Speaker',
                description='Compact waterproof speaker with 360-degree sound, deep bass, and 12-hour playtime. Built-in mic for hands-free calls.',
                price=59.99,
                stock=45,
                rating=4.6,
                image_filename=None,
                category_id=electronics.id
            ),
            Product(
                name='Vintage Denim Jacket',
                description='Classic blue denim jacket with a relaxed fit, distressed details, and button-front closure. A timeless wardrobe staple.',
                price=65.00,
                stock=20,
                rating=4.5,
                image_filename=None,
                category_id=fashion.id
            ),
            Product(
                name='Polarized Sunglasses',
                description='Stylish aviator sunglasses with UV400 protection and polarized lenses to reduce glare and protect your eyes.',
                price=29.99,
                stock=75,
                rating=4.7,
                image_filename=None,
                category_id=fashion.id
            ),
            Product(
                name='Ceramic Coffee Mug Set',
                description='Set of 4 artisan-crafted ceramic mugs. Microwave and dishwasher safe. Perfect for your morning coffee or tea.',
                price=34.50,
                stock=25,
                rating=4.8,
                image_filename=None,
                category_id=home.id
            ),
            Product(
                name='Ultrasonic Aroma Diffuser',
                description='Essential oil diffuser with 7 color LED lights, timer settings, and auto-shutoff function. Humidifies and purifies the air.',
                price=42.99,
                stock=35,
                rating=4.5,
                image_filename=None,
                category_id=home.id
            ),
            Product(
                name='1984 by George Orwell',
                description='A chilling dystopian novel exploring totalitarianism, mass surveillance, and repressive regimentation of persons and behaviours within society.',
                price=14.95,
                stock=50,
                rating=4.9,
                image_filename=None,
                category_id=books.id
            ),
            Product(
                name='Clean Code',
                description='A Handbook of Agile Software Craftsmanship by Robert C. Martin. Essential reading for any software developer.',
                price=45.00,
                stock=15,
                rating=4.8,
                image_filename=None,
                category_id=books.id
            )
        ]
        
        db.session.add_all(products)
        db.session.commit()
        print("Database initialized successfully with sample data!")

if __name__ == '__main__':
    init_database()
