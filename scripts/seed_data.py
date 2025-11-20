import asyncio
import sys
sys.path.append('/app/backend')

from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv
from pathlib import Path
from passlib.context import CryptContext
import uuid
from datetime import datetime, timezone

ROOT_DIR = Path('/app/backend')
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

async def seed_data():
    print("Seeding database...")
    
    # Clear existing data
    await db.users.delete_many({})
    await db.products.delete_many({})
    print("Cleared existing data")
    
    # Create admin user
    admin_user = {
        "id": str(uuid.uuid4()),
        "email": "admin@tomorrow.com",
        "name": "Admin",
        "password_hash": pwd_context.hash("admin123"),
        "phone": "+91 9876543210",
        "addresses": [],
        "is_admin": True,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.users.insert_one(admin_user)
    print(f"Created admin user: {admin_user['email']} / admin123")
    
    # Create sample user
    sample_user = {
        "id": str(uuid.uuid4()),
        "email": "user@example.com",
        "name": "John Doe",
        "password_hash": pwd_context.hash("password123"),
        "phone": "+91 9876543211",
        "addresses": [],
        "is_admin": False,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.users.insert_one(sample_user)
    print(f"Created sample user: {sample_user['email']} / password123")
    
    # Sample products
    products = [
        {
            "id": str(uuid.uuid4()),
            "name": "Classic White Oxford Shirt",
            "description": "Timeless elegance meets contemporary comfort. Crafted from premium cotton, this Oxford shirt features a regular fit, button-down collar, and subtle texture. Perfect for both formal and casual occasions.",
            "price": 2499.00,
            "images": [
                "https://images.unsplash.com/photo-1596755094514-f87e34085b2c?w=800&h=1000&fit=crop",
                "https://images.unsplash.com/photo-1602810318383-e386cc2a3ccf?w=800&h=1000&fit=crop"
            ],
            "category": "shirts",
            "sizes": ["S", "M", "L", "XL", "XXL"],
            "colors": ["White", "Blue", "Pink"],
            "stock": {"M-White": 50, "L-White": 45, "M-Blue": 30, "L-Blue": 25},
            "featured": True,
            "tags": ["premium", "formal", "bestseller"],
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Premium Cotton T-Shirt",
            "description": "Experience unparalleled comfort with our signature cotton t-shirt. Made from 100% combed cotton with a relaxed fit, this essential piece combines style with everyday wearability.",
            "price": 1299.00,
            "images": [
                "https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?w=800&h=1000&fit=crop",
                "https://images.unsplash.com/photo-1583743814966-8936f5b7be1a?w=800&h=1000&fit=crop"
            ],
            "category": "tshirts",
            "sizes": ["S", "M", "L", "XL"],
            "colors": ["Black", "White", "Navy", "Grey"],
            "stock": {"M-Black": 100, "L-Black": 80, "M-White": 90},
            "featured": True,
            "tags": ["casual", "essential", "bestseller"],
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Slim Fit Dark Denim Jeans",
            "description": "Versatile dark wash jeans with a modern slim fit. Crafted from premium stretch denim for comfort and movement. Features classic five-pocket styling and subtle distressing.",
            "price": 3499.00,
            "images": [
                "https://images.unsplash.com/photo-1542272604-787c3835535d?w=800&h=1000&fit=crop",
                "https://images.unsplash.com/photo-1565084888279-aca607ecce0c?w=800&h=1000&fit=crop"
            ],
            "category": "jeans",
            "sizes": ["30", "32", "34", "36", "38"],
            "colors": ["Dark Blue", "Black"],
            "stock": {"32-Dark Blue": 40, "34-Dark Blue": 35, "32-Black": 30},
            "featured": True,
            "tags": ["premium", "denim", "bestseller"],
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Minimalist Black Hoodie",
            "description": "Contemporary streetwear meets premium quality. This heavyweight hoodie features a relaxed fit, adjustable hood, and kangaroo pocket. Perfect for layering.",
            "price": 2999.00,
            "images": [
                "https://images.unsplash.com/photo-1556821840-3a63f95609a7?w=800&h=1000&fit=crop",
                "https://images.unsplash.com/photo-1620799140408-edc6dcb6d633?w=800&h=1000&fit=crop"
            ],
            "category": "hoodies",
            "sizes": ["S", "M", "L", "XL"],
            "colors": ["Black", "Grey", "Navy"],
            "stock": {"M-Black": 60, "L-Black": 55, "M-Grey": 40},
            "featured": True,
            "tags": ["streetwear", "casual", "trending"],
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Classic Leather Belt",
            "description": "Genuine leather belt with brushed metal buckle. Versatile accessory that complements both casual and formal attire.",
            "price": 1499.00,
            "images": [
                "https://images.unsplash.com/photo-1624222247344-a8d0d1e143c1?w=800&h=1000&fit=crop"
            ],
            "category": "accessories",
            "sizes": ["32", "34", "36", "38"],
            "colors": ["Black", "Brown"],
            "stock": {"34-Black": 50, "36-Black": 45, "34-Brown": 40},
            "featured": False,
            "tags": ["accessories", "leather", "essential"],
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Lightweight Bomber Jacket",
            "description": "Modern bomber jacket with clean lines and premium finish. Water-resistant fabric with ribbed cuffs and hem. Perfect for transitional weather.",
            "price": 4999.00,
            "images": [
                "https://images.unsplash.com/photo-1551028719-00167b16eac5?w=800&h=1000&fit=crop"
            ],
            "category": "jackets",
            "sizes": ["S", "M", "L", "XL"],
            "colors": ["Black", "Olive", "Navy"],
            "stock": {"M-Black": 30, "L-Black": 25, "M-Olive": 20},
            "featured": False,
            "tags": ["outerwear", "premium", "trending"],
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Graphic Print T-Shirt",
            "description": "Express your style with our artistic graphic tees. Made from soft cotton with vibrant, fade-resistant prints.",
            "price": 1499.00,
            "images": [
                "https://images.unsplash.com/photo-1503342217505-b0a15ec3261c?w=800&h=1000&fit=crop"
            ],
            "category": "tshirts",
            "sizes": ["S", "M", "L", "XL"],
            "colors": ["White", "Black"],
            "stock": {"M-White": 70, "L-White": 60, "M-Black": 50},
            "featured": False,
            "tags": ["casual", "graphic", "trendy"],
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Formal Trousers",
            "description": "Tailored formal trousers with a modern fit. Premium fabric with stretch for comfort. Perfect for office and formal occasions.",
            "price": 2799.00,
            "images": [
                "https://images.unsplash.com/photo-1594938298603-c8148c4dae35?w=800&h=1000&fit=crop"
            ],
            "category": "jeans",
            "sizes": ["30", "32", "34", "36"],
            "colors": ["Black", "Navy", "Grey"],
            "stock": {"32-Black": 40, "34-Black": 35, "32-Navy": 30},
            "featured": False,
            "tags": ["formal", "office", "premium"],
            "created_at": datetime.now(timezone.utc).isoformat()
        }
    ]
    
    await db.products.insert_many(products)
    print(f"Created {len(products)} sample products")
    
    print("\n=== Seed Data Complete ===")
    print("Admin Login: admin@tomorrow.com / admin123")
    print("User Login: user@example.com / password123")
    print(f"Products created: {len(products)}")

if __name__ == "__main__":
    asyncio.run(seed_data())
    client.close()