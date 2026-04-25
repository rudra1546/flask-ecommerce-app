"""
Flask E-Commerce App
A simple product listing, cart, and checkout app using SQLite.
"""

from flask import Flask, render_template, redirect, url_for, session, flash, request
from flask_sqlalchemy import SQLAlchemy
import os

app = Flask(__name__)
app.secret_key = "shopkey_change_in_production"

# SQLite database config
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///shop.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# ─────────────────────────────────────────────
# DATABASE MODELS
# ─────────────────────────────────────────────

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300))
    price = db.Column(db.Float, nullable=False)
    image_url = db.Column(db.String(300))
    category = db.Column(db.String(50))


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100))
    address = db.Column(db.String(300))
    total = db.Column(db.Float)
    items = db.Column(db.Text)  # Stored as comma-separated product IDs


# ─────────────────────────────────────────────
# SEED DATABASE WITH SAMPLE PRODUCTS
# ─────────────────────────────────────────────

def seed_products():
    if Product.query.count() == 0:
        products = [
            Product(name="Wireless Headphones", description="Crystal-clear audio with 30hr battery life.", price=2499,
                    image_url="https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=400&q=80", category="Electronics"),
            Product(name="Running Shoes", description="Lightweight shoes built for speed and comfort.", price=3299,
                    image_url="https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=400&q=80", category="Footwear"),
            Product(name="Leather Wallet", description="Slim, genuine leather bifold wallet.", price=899,
                    image_url="https://images.unsplash.com/photo-1627123424574-724758594e93?w=400&q=80", category="Accessories"),
            Product(name="Mechanical Keyboard", description="Tactile RGB mechanical keyboard for pros.", price=4599,
                    image_url="https://images.unsplash.com/photo-1511467687858-23d96c32e4ae?w=400&q=80", category="Electronics"),
            Product(name="Sunglasses", description="UV400 polarized lenses with titanium frame.", price=1799,
                    image_url="https://images.unsplash.com/photo-1572635196237-14b3f281503f?w=400&q=80", category="Accessories"),
            Product(name="Backpack", description="Water-resistant 30L backpack with laptop sleeve.", price=2199,
                    image_url="https://images.unsplash.com/photo-1553062407-98eeb64c6a62?w=400&q=80", category="Bags"),
        ]
        db.session.add_all(products)
        db.session.commit()


# ─────────────────────────────────────────────
# ROUTES
# ─────────────────────────────────────────────

@app.route("/")
def index():
    """Product listing page with optional category filter."""
    category = request.args.get("category")
    if category:
        products = Product.query.filter_by(category=category).all()
    else:
        products = Product.query.all()

    categories = db.session.query(Product.category).distinct().all()
    categories = [c[0] for c in categories]
    cart_count = sum(session.get("cart", {}).values())
    return render_template("index.html", products=products, categories=categories,
                           selected=category, cart_count=cart_count)


@app.route("/product/<int:product_id>")
def product_detail(product_id):
    """Single product detail page."""
    product = Product.query.get_or_404(product_id)
    cart_count = sum(session.get("cart", {}).values())
    return render_template("product.html", product=product, cart_count=cart_count)


@app.route("/add_to_cart/<int:product_id>")
def add_to_cart(product_id):
    """Add a product to the session cart."""
    cart = session.get("cart", {})
    key = str(product_id)
    cart[key] = cart.get(key, 0) + 1
    session["cart"] = cart
    flash("Item added to cart!", "success")
    return redirect(request.referrer or url_for("index"))


@app.route("/remove_from_cart/<int:product_id>")
def remove_from_cart(product_id):
    """Remove a product from the session cart."""
    cart = session.get("cart", {})
    key = str(product_id)
    if key in cart:
        del cart[key]
        session["cart"] = cart
    flash("Item removed.", "info")
    return redirect(url_for("cart"))


@app.route("/cart")
def cart():
    """Display cart contents."""
    cart = session.get("cart", {})
    items = []
    total = 0
    for pid, qty in cart.items():
        product = Product.query.get(int(pid))
        if product:
            subtotal = product.price * qty
            total += subtotal
            items.append({"product": product, "qty": qty, "subtotal": subtotal})
    cart_count = sum(cart.values())
    return render_template("cart.html", items=items, total=total, cart_count=cart_count)


@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    """Checkout form and order submission."""
    cart = session.get("cart", {})
    if not cart:
        flash("Your cart is empty.", "warning")
        return redirect(url_for("index"))

    # Calculate total
    total = 0
    for pid, qty in cart.items():
        product = Product.query.get(int(pid))
        if product:
            total += product.price * qty

    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        address = request.form.get("address")

        if not (name and email and address):
            flash("Please fill in all fields.", "danger")
            return redirect(url_for("checkout"))

        # Save order to database
        items_str = ",".join([f"{pid}x{qty}" for pid, qty in cart.items()])
        order = Order(name=name, email=email, address=address, total=total, items=items_str)
        db.session.add(order)
        db.session.commit()

        session.pop("cart", None)  # Clear cart after order
        flash(f"Order #{order.id} placed successfully! Thank you, {name}.", "success")
        return redirect(url_for("order_success", order_id=order.id))

    cart_count = sum(cart.values())
    return render_template("checkout.html", total=total, cart_count=cart_count)


@app.route("/order_success/<int:order_id>")
def order_success(order_id):
    """Order confirmation page."""
    order = Order.query.get_or_404(order_id)
    return render_template("order_success.html", order=order, cart_count=0)


# ─────────────────────────────────────────────
# RUN APP
# ─────────────────────────────────────────────

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        seed_products()
    app.run(debug=True)
