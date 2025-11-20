from fastapi import FastAPI, APIRouter, HTTPException, Header, Request
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict
import uuid
from datetime import datetime, timezone
from passlib.context import CryptContext
import jwt
from emergentintegrations.payments.stripe.checkout import StripeCheckout, CheckoutSessionResponse, CheckoutStatusResponse, CheckoutSessionRequest

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Security
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
JWT_SECRET = os.environ.get('JWT_SECRET', 'your-secret-key-change-in-production')
JWT_ALGORITHM = "HS256"

# Stripe
STRIPE_API_KEY = os.environ.get('STRIPE_API_KEY', 'sk_test_emergent')

app = FastAPI()
api_router = APIRouter(prefix="/api")

# ===== MODELS =====

class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    name: str
    password_hash: str
    phone: Optional[str] = None
    addresses: List[Dict] = Field(default_factory=list)
    is_admin: bool = False
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class UserRegister(BaseModel):
    email: str
    password: str
    name: str
    phone: Optional[str] = None

class UserLogin(BaseModel):
    email: str
    password: str

class Product(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    description: str
    price: float
    images: List[str] = Field(default_factory=list)
    category: str
    sizes: List[str] = Field(default_factory=list)
    colors: List[str] = Field(default_factory=list)
    stock: Dict[str, int] = Field(default_factory=dict)  # {"M-Black": 10, "L-White": 5}
    featured: bool = False
    tags: List[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class ProductCreate(BaseModel):
    name: str
    description: str
    price: float
    images: List[str]
    category: str
    sizes: List[str]
    colors: List[str]
    stock: Dict[str, int]
    featured: bool = False
    tags: List[str] = []

class CartItem(BaseModel):
    product_id: str
    size: str
    color: str
    quantity: int

class Cart(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    items: List[CartItem] = Field(default_factory=list)
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class Order(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: Optional[str] = None
    guest_email: Optional[str] = None
    items: List[Dict]
    shipping_address: Dict
    total_amount: float
    payment_status: str = "pending"
    order_status: str = "processing"
    stripe_session_id: Optional[str] = None
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class CheckoutRequest(BaseModel):
    cart_items: List[CartItem]
    shipping_address: Dict
    guest_email: Optional[str] = None
    host_url: str

class PaymentTransaction(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    amount: float
    currency: str
    metadata: Dict
    payment_status: str
    order_id: Optional[str] = None
    user_id: Optional[str] = None
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

# ===== UTILITIES =====

def create_access_token(data: dict):
    return jwt.encode(data, JWT_SECRET, algorithm=JWT_ALGORITHM)

def verify_token(token: str):
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except:
        return None

async def get_current_user(authorization: Optional[str] = Header(None)):
    if not authorization:
        return None
    try:
        token = authorization.split(" ")[1]
        payload = verify_token(token)
        if payload:
            user = await db.users.find_one({"id": payload["user_id"]}, {"_id": 0})
            return user
    except:
        return None
    return None

# ===== AUTH ROUTES =====

@api_router.post("/auth/register")
async def register(user_data: UserRegister):
    existing = await db.users.find_one({"email": user_data.email}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user = User(
        email=user_data.email,
        name=user_data.name,
        phone=user_data.phone,
        password_hash=pwd_context.hash(user_data.password)
    )
    await db.users.insert_one(user.model_dump())
    
    token = create_access_token({"user_id": user.id, "email": user.email})
    return {"token": token, "user": {"id": user.id, "email": user.email, "name": user.name}}

@api_router.post("/auth/login")
async def login(credentials: UserLogin):
    user = await db.users.find_one({"email": credentials.email}, {"_id": 0})
    if not user or not pwd_context.verify(credentials.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = create_access_token({"user_id": user["id"], "email": user["email"]})
    return {"token": token, "user": {"id": user["id"], "email": user["email"], "name": user["name"], "is_admin": user.get("is_admin", False)}}

@api_router.get("/auth/me")
async def get_me(authorization: Optional[str] = Header(None)):
    user = await get_current_user(authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return {"id": user["id"], "email": user["email"], "name": user["name"], "is_admin": user.get("is_admin", False)}

# ===== PRODUCT ROUTES =====

@api_router.get("/products")
async def get_products(category: Optional[str] = None, featured: Optional[bool] = None, search: Optional[str] = None):
    query = {}
    if category:
        query["category"] = category
    if featured is not None:
        query["featured"] = featured
    if search:
        query["$or"] = [
            {"name": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}},
            {"tags": {"$regex": search, "$options": "i"}}
        ]
    
    products = await db.products.find(query, {"_id": 0}).to_list(1000)
    return products

@api_router.get("/products/{product_id}")
async def get_product(product_id: str):
    product = await db.products.find_one({"id": product_id}, {"_id": 0})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product

@api_router.post("/products")
async def create_product(product_data: ProductCreate, authorization: Optional[str] = Header(None)):
    user = await get_current_user(authorization)
    if not user or not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin access required")
    
    product = Product(**product_data.model_dump())
    await db.products.insert_one(product.model_dump())
    return product

@api_router.put("/products/{product_id}")
async def update_product(product_id: str, product_data: ProductCreate, authorization: Optional[str] = Header(None)):
    user = await get_current_user(authorization)
    if not user or not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin access required")
    
    await db.products.update_one({"id": product_id}, {"$set": product_data.model_dump()})
    return {"message": "Product updated"}

@api_router.delete("/products/{product_id}")
async def delete_product(product_id: str, authorization: Optional[str] = Header(None)):
    user = await get_current_user(authorization)
    if not user or not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin access required")
    
    await db.products.delete_one({"id": product_id})
    return {"message": "Product deleted"}

# ===== CART ROUTES =====

@api_router.get("/cart")
async def get_cart(authorization: Optional[str] = Header(None), session_id: Optional[str] = None):
    user = await get_current_user(authorization)
    
    query = {}
    if user:
        query["user_id"] = user["id"]
    elif session_id:
        query["session_id"] = session_id
    else:
        return {"items": []}
    
    cart = await db.carts.find_one(query, {"_id": 0})
    if not cart:
        return {"items": []}
    
    # Populate product details
    items_with_details = []
    for item in cart.get("items", []):
        product = await db.products.find_one({"id": item["product_id"]}, {"_id": 0})
        if product:
            items_with_details.append({
                **item,
                "product": product
            })
    
    return {"items": items_with_details}

@api_router.post("/cart")
async def add_to_cart(item: CartItem, authorization: Optional[str] = Header(None), session_id: Optional[str] = None):
    user = await get_current_user(authorization)
    
    query = {}
    update_data = {}
    
    if user:
        query["user_id"] = user["id"]
        update_data["user_id"] = user["id"]
    elif session_id:
        query["session_id"] = session_id
        update_data["session_id"] = session_id
    else:
        raise HTTPException(status_code=400, detail="Session ID required for guest users")
    
    cart = await db.carts.find_one(query, {"_id": 0})
    
    if cart:
        items = cart.get("items", [])
        found = False
        for i, cart_item in enumerate(items):
            if (cart_item["product_id"] == item.product_id and 
                cart_item["size"] == item.size and 
                cart_item["color"] == item.color):
                items[i]["quantity"] += item.quantity
                found = True
                break
        if not found:
            items.append(item.model_dump())
        
        await db.carts.update_one(query, {"$set": {"items": items, "updated_at": datetime.now(timezone.utc).isoformat()}})
    else:
        new_cart = Cart(**update_data, items=[item])
        await db.carts.insert_one(new_cart.model_dump())
    
    return {"message": "Item added to cart"}

@api_router.delete("/cart/{product_id}")
async def remove_from_cart(product_id: str, size: str, color: str, authorization: Optional[str] = Header(None), session_id: Optional[str] = None):
    user = await get_current_user(authorization)
    
    query = {}
    if user:
        query["user_id"] = user["id"]
    elif session_id:
        query["session_id"] = session_id
    else:
        raise HTTPException(status_code=400, detail="Session ID required")
    
    cart = await db.carts.find_one(query, {"_id": 0})
    if cart:
        items = [item for item in cart.get("items", []) 
                if not (item["product_id"] == product_id and item["size"] == size and item["color"] == color)]
        await db.carts.update_one(query, {"$set": {"items": items, "updated_at": datetime.now(timezone.utc).isoformat()}})
    
    return {"message": "Item removed from cart"}

# ===== WISHLIST ROUTES =====

@api_router.get("/wishlist")
async def get_wishlist(authorization: Optional[str] = Header(None)):
    user = await get_current_user(authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    wishlist = await db.wishlists.find_one({"user_id": user["id"]}, {"_id": 0})
    if not wishlist:
        return {"products": []}
    
    products = []
    for product_id in wishlist.get("product_ids", []):
        product = await db.products.find_one({"id": product_id}, {"_id": 0})
        if product:
            products.append(product)
    
    return {"products": products}

@api_router.post("/wishlist/{product_id}")
async def add_to_wishlist(product_id: str, authorization: Optional[str] = Header(None)):
    user = await get_current_user(authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    wishlist = await db.wishlists.find_one({"user_id": user["id"]}, {"_id": 0})
    if wishlist:
        product_ids = wishlist.get("product_ids", [])
        if product_id not in product_ids:
            product_ids.append(product_id)
        await db.wishlists.update_one({"user_id": user["id"]}, {"$set": {"product_ids": product_ids}})
    else:
        await db.wishlists.insert_one({"id": str(uuid.uuid4()), "user_id": user["id"], "product_ids": [product_id]})
    
    return {"message": "Added to wishlist"}

@api_router.delete("/wishlist/{product_id}")
async def remove_from_wishlist(product_id: str, authorization: Optional[str] = Header(None)):
    user = await get_current_user(authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    wishlist = await db.wishlists.find_one({"user_id": user["id"]}, {"_id": 0})
    if wishlist:
        product_ids = [pid for pid in wishlist.get("product_ids", []) if pid != product_id]
        await db.wishlists.update_one({"user_id": user["id"]}, {"$set": {"product_ids": product_ids}})
    
    return {"message": "Removed from wishlist"}

# ===== CHECKOUT & ORDERS =====

@api_router.post("/checkout")
async def create_checkout(checkout_data: CheckoutRequest, authorization: Optional[str] = Header(None)):
    user = await get_current_user(authorization)
    
    # Calculate total
    total = 0.0
    items_details = []
    for item in checkout_data.cart_items:
        product = await db.products.find_one({"id": item.product_id}, {"_id": 0})
        if not product:
            raise HTTPException(status_code=404, detail=f"Product {item.product_id} not found")
        total += product["price"] * item.quantity
        items_details.append({
            "product_id": item.product_id,
            "name": product["name"],
            "price": product["price"],
            "size": item.size,
            "color": item.color,
            "quantity": item.quantity
        })
    
    # Create order
    order = Order(
        user_id=user["id"] if user else None,
        guest_email=checkout_data.guest_email,
        items=items_details,
        shipping_address=checkout_data.shipping_address,
        total_amount=total,
        payment_status="pending",
        order_status="processing"
    )
    await db.orders.insert_one(order.model_dump())
    
    # Create Stripe checkout session
    webhook_url = f"{checkout_data.host_url}/api/webhook/stripe"
    stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
    
    success_url = f"{checkout_data.host_url}/order-success?session_id={{CHECKOUT_SESSION_ID}}"
    cancel_url = f"{checkout_data.host_url}/checkout"
    
    checkout_request = CheckoutSessionRequest(
        amount=total,
        currency="inr",
        success_url=success_url,
        cancel_url=cancel_url,
        metadata={
            "order_id": order.id,
            "user_id": user["id"] if user else "guest",
            "guest_email": checkout_data.guest_email or ""
        }
    )
    
    session: CheckoutSessionResponse = await stripe_checkout.create_checkout_session(checkout_request)
    
    # Save payment transaction
    transaction = PaymentTransaction(
        session_id=session.session_id,
        amount=total,
        currency="inr",
        metadata=checkout_request.metadata,
        payment_status="pending",
        order_id=order.id,
        user_id=user["id"] if user else None
    )
    await db.payment_transactions.insert_one(transaction.model_dump())
    
    # Update order with session ID
    await db.orders.update_one({"id": order.id}, {"$set": {"stripe_session_id": session.session_id}})
    
    return {"url": session.url, "session_id": session.session_id, "order_id": order.id}

@api_router.get("/checkout/status/{session_id}")
async def get_checkout_status(session_id: str):
    # Check if already processed
    transaction = await db.payment_transactions.find_one({"session_id": session_id}, {"_id": 0})
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    
    if transaction["payment_status"] == "paid":
        return transaction
    
    # Poll Stripe
    webhook_url = "https://example.com/webhook"
    stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
    
    status: CheckoutStatusResponse = await stripe_checkout.get_checkout_status(session_id)
    
    # Update transaction
    await db.payment_transactions.update_one(
        {"session_id": session_id},
        {"$set": {
            "payment_status": status.payment_status,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Update order
    if status.payment_status == "paid":
        await db.orders.update_one(
            {"id": transaction["order_id"]},
            {"$set": {"payment_status": "paid", "order_status": "confirmed"}}
        )
    
    return {
        "session_id": session_id,
        "payment_status": status.payment_status,
        "amount": status.amount_total / 100,
        "currency": status.currency
    }

@api_router.post("/webhook/stripe")
async def stripe_webhook(request: Request):
    body = await request.body()
    signature = request.headers.get("Stripe-Signature")
    
    webhook_url = str(request.base_url) + "api/webhook/stripe"
    stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
    
    try:
        event = await stripe_checkout.handle_webhook(body, signature)
        
        if event.payment_status == "paid":
            # Update transaction and order
            await db.payment_transactions.update_one(
                {"session_id": event.session_id},
                {"$set": {"payment_status": "paid", "updated_at": datetime.now(timezone.utc).isoformat()}}
            )
            
            transaction = await db.payment_transactions.find_one({"session_id": event.session_id}, {"_id": 0})
            if transaction:
                await db.orders.update_one(
                    {"id": transaction["order_id"]},
                    {"$set": {"payment_status": "paid", "order_status": "confirmed"}}
                )
        
        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@api_router.get("/orders")
async def get_orders(authorization: Optional[str] = Header(None)):
    user = await get_current_user(authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    orders = await db.orders.find({"user_id": user["id"]}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return orders

@api_router.get("/orders/{order_id}")
async def get_order(order_id: str, authorization: Optional[str] = Header(None)):
    user = await get_current_user(authorization)
    
    query = {"id": order_id}
    if user:
        if not user.get("is_admin"):
            query["user_id"] = user["id"]
    else:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    order = await db.orders.find_one(query, {"_id": 0})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order

# ===== ADMIN ROUTES =====

@api_router.get("/admin/orders")
async def get_all_orders(authorization: Optional[str] = Header(None)):
    user = await get_current_user(authorization)
    if not user or not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin access required")
    
    orders = await db.orders.find({}, {"_id": 0}).sort("created_at", -1).to_list(1000)
    return orders

@api_router.put("/admin/orders/{order_id}/status")
async def update_order_status(order_id: str, status: dict, authorization: Optional[str] = Header(None)):
    user = await get_current_user(authorization)
    if not user or not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin access required")
    
    await db.orders.update_one({"id": order_id}, {"$set": {"order_status": status["order_status"]}})
    return {"message": "Order status updated"}

@api_router.get("/categories")
async def get_categories():
    return [
        {"id": "tshirts", "name": "T-Shirts"},
        {"id": "shirts", "name": "Shirts"},
        {"id": "jeans", "name": "Jeans"},
        {"id": "jackets", "name": "Jackets"},
        {"id": "hoodies", "name": "Hoodies"},
        {"id": "accessories", "name": "Accessories"}
    ]

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()