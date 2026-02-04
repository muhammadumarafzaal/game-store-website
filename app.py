from flask import Flask, render_template, request, redirect, url_for, session, flash
from db_config import get_connection
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import pyodbc  # Ensure pyodbc is imported if not already
app = Flask(__name__)
app.secret_key = 'your-secret-key-here'  # Replace with a secure key in production

# ---------- Utility Function ----------
def get_game_by_id(game_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM Games WHERE GameID = ?", (game_id,))
    game = cursor.fetchone()
    conn.close()
    return game

# ---------- Register Route ----------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        print(username)
        email = request.form['email']
        password = request.form['password']
        role = request.form.get('role', 'Customer')  # Default to 'Customer'

        # Validate role
        if role not in ['Customer', 'Admin']:
            flash('Invalid role selected.', 'danger')
            return redirect(url_for('register'))

        # Hash the password
        password_hash = generate_password_hash(password)
        print("hashing ", username)
        # Connect to the database
        conn = get_connection()
        cursor = conn.cursor()

        try:
            # Check if the email already exists
            cursor.execute("SELECT * FROM Users WHERE Email = ?", (email,))
            existing_user = cursor.fetchone()
            if existing_user:
                flash('Email already registered. Please use a different email.', 'danger')
                return redirect(url_for('register'))

            # Insert the new user
            cursor.execute(
                "INSERT INTO Users (Username, Email, PasswordHash, Role) VALUES (?, ?, ?, ?)",
                (username, email, password_hash, role)
                
            )
            print("Inserted ", username)
            conn.commit()  # Commit the transaction
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))
        except pyodbc.Error as e:
            conn.rollback()  # Roll back the transaction on error
            flash(f'Registration failed: {str(e)}', 'danger')
            print(f"Database error: {str(e)}")  # Log the error for debugging
            return redirect(url_for('register'))
        except Exception as e:
            conn.rollback()  # Roll back the transaction on other errors
            flash(f'Registration failed: {str(e)}', 'danger')
            print(f"Unexpected error: {str(e)}")  # Log the error for debugging
            return redirect(url_for('register'))
        finally:
            conn.close()

    return render_template('register.html')

# ---------- Login Route ----------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Users WHERE Email = ?", (email,))
        user = cursor.fetchone()
        conn.close()

        if user and check_password_hash(user.PasswordHash, password):
            session['user_id'] = user.UserID
            session['role'] = user.Role
            flash('Login successful!', 'success')
            if user.Role == 'Admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('home'))
        else:
            flash('Invalid email or password', 'danger')
    return render_template('login.html')

# ---------- Logout Route ----------
@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('role', None)
    flash('Logged out successfully', 'success')
    return redirect(url_for('login'))

# ---------- Home Page ----------
@app.route('/')
def home():
    category = request.args.get('category')
    conn = get_connection()
    cursor = conn.cursor()

    if category and category.strip() != "":
        cursor.execute("SELECT * FROM Games WHERE Genre = ?", (category,))
    else:
        cursor.execute("SELECT * FROM Games")

    games = cursor.fetchall()
    conn.close()

    return render_template('index.html', games=games, selected_category=category)

# ---------- Product Details Page ----------
@app.route('/product/<int:game_id>')
def product_details(game_id):
    game = get_game_by_id(game_id)
    if not game:
        return "Game not found", 404
    return render_template('product.html', game=game)

# ---------- Add to Cart ----------
# @app.route('/add_to_cart/<int:game_id>', methods=['POST'])
# def add_to_cart(game_id):
#     game = get_game_by_id(game_id)
#     if not game:
#         flash('Game not found', 'danger')
#         return redirect(url_for('home'))

#     cart = session.get('cart', [])
#     # Check if the game is already in the cart
#     for item in cart:
#         if item['id'] == game_id:
#             item['quantity'] += 1
#             session['cart'] = cart
#             flash('Game quantity updated in cart', 'success')
#             return redirect(url_for('cart'))

#     # Add new game to cart
#     cart.append({
#         'id': game.GameID,
#         'title': game.Title,
#         'price': float(game.price),  # Ensure price is lowercase (from previous fix)
#         'quantity': 1
#     })
#     session['cart'] = cart
#     flash('Game added to cart', 'success')
#     return redirect(url_for('cart'))
@app.route('/add_to_cart/<int:game_id>', methods=['POST'])
def add_to_cart(game_id):
    if 'cart' not in session:
        session['cart'] = []
    
    game = get_game_by_id(game_id)
    if not game:
        flash('Game not found', 'danger')
        return redirect(url_for('home'))

    for item in session['cart']:
        if item['id'] == game_id:
            item['quantity'] += 1
            session.modified = True
            flash('Game quantity updated in cart', 'success')
            return redirect(url_for('cart'))

    session['cart'].append({
        'id': game_id,
        'title': game.Title,
        'price': float(game.Price),
        'quantity': 1
    })
    session.modified = True
    flash('Game added to cart', 'success')
    return redirect(url_for('cart'))

# ---------- Cart Page ----------
@app.route('/cart')
def cart():
    cart_items = session.get('cart', [])
    total_price = sum(item['price'] * item['quantity'] for item in cart_items)
    return render_template('cart.html', cart_items=cart_items, total_price=total_price)

# ---------- Update Cart (Increase/Decrease/Remove) ----------
@app.route('/update_cart/<int:game_id>', methods=['POST'])
def update_cart(game_id):
    action = request.form['action']
    cart_items = session.get('cart', [])

    for item in cart_items:
        if item['id'] == game_id:
            if action == 'increase':
                item['quantity'] += 1
            elif action == 'decrease':
                item['quantity'] -= 1
                if item['quantity'] <= 0:
                    cart_items.remove(item)
            elif action == 'remove':
                cart_items.remove(item)
            break

    session['cart'] = cart_items
    session.modified = True
    flash('Cart updated', 'success')
    return redirect(url_for('cart'))

# ---------- Order Summary ----------
@app.route('/order_summary')
def order_summary():
    if 'user_id' not in session:
        flash('Please log in to proceed', 'danger')
        return redirect(url_for('login'))

    cart_items = session.get('cart', [])
    if not cart_items:
        flash('Your cart is empty', 'danger')
        return redirect(url_for('home'))

    total_price = sum(item['price'] * item['quantity'] for item in cart_items)
    return render_template('order_summary.html', cart_items=cart_items, total_price=total_price)

# ---------- Place Order ----------
@app.route('/place_order', methods=['POST'])
def place_order():
    if 'user_id' not in session:
        flash('Please log in to proceed', 'danger')
        return redirect(url_for('login'))

    cart_items = session.get('cart', [])
    if not cart_items:
        flash('Your cart is empty', 'danger')
        return redirect(url_for('cart'))

    # Calculate total price
    total_price = sum(item['price'] * item['quantity'] for item in cart_items)

    conn = get_connection()
    cursor = conn.cursor()

    try:
        # Check stock availability for each item
        for item in cart_items:
            cursor.execute("SELECT StockQuantity FROM Inventory WHERE GameID = ?", (item['id'],))
            stock = cursor.fetchone()
            if not stock or stock.StockQuantity < item['quantity']:
                flash(f"Insufficient stock for {item['title']}. Only {stock.StockQuantity if stock else 0} units available.", 'danger')
                return redirect(url_for('cart'))

        # Insert the order
        cursor.execute(
            "INSERT INTO Orders (UserID, OrderDate, TotalAmount, Status) VALUES (?, ?, ?, ?)",
            (session['user_id'], datetime.now(), total_price, 'Processing')
        )
        cursor.execute("SELECT @@IDENTITY AS OrderID")
        order_id = cursor.fetchone().OrderID  # Use OrderID as the alias

        # Insert order details
        for item in cart_items:
            cursor.execute(
                "INSERT INTO OrderDetails (OrderID, GameID, Quantity) VALUES (?, ?, ?)",
                (order_id, item['id'], item['quantity'])
            )

        # Commit the transaction
        conn.commit()

        # Clear the cart
        session['cart'] = []
        flash('Order placed successfully! Proceed to payment.', 'success')
        return redirect(url_for('payment', order_id=order_id))

    except pyodbc.Error as e:
        conn.rollback()
        flash(f'Order placement failed: {str(e)}', 'danger')
        print(f"Database error: {str(e)}")  # Log the error for debugging
        return redirect(url_for('cart'))
    except Exception as e:
        conn.rollback()
        flash(f'Order placement failed: {str(e)}', 'danger')
        print(f"Unexpected error: {str(e)}")  # Log the error for debugging
        return redirect(url_for('cart'))
    finally:
        conn.close()

# ---------- Payment Page ----------
@app.route('/payment/<int:order_id>')
def payment(order_id):
    if 'user_id' not in session:
        flash('Please log in to proceed', 'danger')
        return redirect(url_for('login'))
    return render_template('payment.html', order_id=order_id)

# ---------- Confirm Payment ----------
@app.route('/confirm_payment/<int:order_id>', methods=['POST'])
def confirm_payment(order_id):
    if 'user_id' not in session:
        flash('Please log in to proceed', 'danger')
        return redirect(url_for('login.html'))

    payment_method = request.form['payment_method']
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "INSERT INTO Payments (OrderID, PaymentDate, PaymentStatus, PaymentMethod) VALUES (?, ?, ?, ?)",
            (order_id, datetime.now(), 'Completed', payment_method)
        )
        cursor.execute("UPDATE Orders SET Status = 'Completed' WHERE OrderID = ?", (order_id,))
        conn.commit()
        flash('Payment successful! Your order is being processed.', 'success')
        return redirect(url_for('track_orders'))
    except Exception as e:
        conn.rollback()
        flash(f'Payment failed: {str(e)}', 'danger')
        return redirect(url_for('payment', order_id=order_id))
    finally:
        conn.close()

# ---------- Order Tracking ----------
# @app.route('/track_orders')
# def track_orders():
#     if 'user_id' not in session:
#         flash('Please log in to view your orders', 'danger')
#         return redirect(url_for('login'))

#     conn = get_connection()
#     cursor = conn.cursor()
#     cursor.execute(
#         """
#         SELECT o.OrderID, o.OrderDate, o.TotalAmount, o.Status, od.GameID, od.Quantity, g.Price, g.Title
#         FROM Orders o
#         JOIN OrderDetails od ON o.OrderID = od.OrderID
#         JOIN Games g ON od.GameID = g.GameID
#         WHERE o.UserID = ?
#         """,
#         (session['user_id'],)
#     )
#     orders = cursor.fetchall()
#     conn.close()
#     return render_template('track_orders.html', orders=orders)
@app.route('/track_orders')
def track_orders():
    if 'user_id' not in session:
        flash('Please log in to view your orders', 'danger')
        return redirect(url_for('login'))

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT os.OrderID, os.OrderDate, os.Title, os.Quantity, os.Price, os.Subtotal,
               o.TotalAmount, o.Status
        FROM vw_OrderSummary os
        JOIN Orders o ON os.OrderID = o.OrderID
        WHERE o.UserID = ?
        """,
        (session['user_id'],)
    )
    orders = cursor.fetchall()
    conn.close()
    return render_template('track_orders.html', orders=orders)

# ---------- Admin Dashboard ----------
# @app.route('/admin')
# def admin_dashboard():
#     if session.get('role') != 'Admin':
#         flash('Access denied: Admins only', 'danger')
#         return redirect(url_for('home'))

#     conn = get_connection()
#     cursor = conn.cursor()
#     cursor.execute("SELECT * FROM Games")
#     games = cursor.fetchall()
#     cursor.execute("SELECT * FROM Orders")
#     orders = cursor.fetchall()
#     conn.close()
#     return render_template('admin_dashboard.html', games=games, orders=orders)
@app.route('/admin')
def admin_dashboard():
    if session.get('role') != 'Admin':
        flash('Access denied: Admins only', 'danger')
        return redirect(url_for('home'))

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT g.*, i.StockQuantity FROM Games g LEFT JOIN Inventory i ON g.GameID = i.GameID")
    games = cursor.fetchall()
    print("Games columns:", [desc[0] for desc in cursor.description])  # Debug column names
    cursor.execute("SELECT * FROM Orders")
    orders = cursor.fetchall()
    print("Orders columns:", [desc[0] for desc in cursor.description])  # Debug column names
    conn.close()
    return render_template('admin_dashboard.html', games=games, orders=orders)
# ---------- Add Game ----------
@app.route('/admin/add_game', methods=['GET', 'POST'])
def add_game():
    if session.get('role') != 'Admin':
        flash('Access denied: Admins only', 'danger')
        return redirect(url_for('home'))

    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        price = float(request.form['price'])
        genre = request.form['genre']
        platform = request.form['platform']
        stock_quantity = int(request.form['stock_quantity'])

        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO Games (Title, Description, Price, Genre, Platform) VALUES (?, ?, ?, ?, ?)",
                (title, description, price, genre, platform)
            )
            game_id = cursor.execute("SELECT @@IDENTITY AS id").fetchone().id
            cursor.execute(
                "INSERT INTO Inventory (GameID, StockQuantity) VALUES (?, ?)",
                (game_id, stock_quantity)
            )
            conn.commit()
            flash('Game added successfully', 'success')
        except Exception as e:
            conn.rollback()
            flash(f'Failed to add game: {str(e)}', 'danger')
        finally:
            conn.close()
        return redirect(url_for('admin_dashboard'))
    return render_template('add_game.html')

# ---------- Edit Game ----------
@app.route('/admin/edit_game/<int:game_id>', methods=['GET', 'POST'])
def edit_game(game_id):
    if session.get('role') != 'Admin':
        flash('Access denied: Admins only', 'danger')
        return redirect(url_for('home'))

    conn = get_connection()
    cursor = conn.cursor()
    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        price = float(request.form['price'])
        genre = request.form['genre']
        platform = request.form['platform']
        stock_quantity = int(request.form['stock_quantity'])

        try:
            cursor.execute(
                "UPDATE Games SET Title = ?, Description = ?, Price = ?, Genre = ?, Platform = ? WHERE GameID = ?",
                (title, description, price, genre, platform, game_id)
            )
            cursor.execute(
                "UPDATE Inventory SET StockQuantity = ? WHERE GameID = ?",
                (stock_quantity, game_id)
            )
            conn.commit()
            flash('Game updated successfully', 'success')
        except Exception as e:
            conn.rollback()
            flash(f'Failed to update game: {str(e)}', 'danger')
        finally:
            conn.close()
        return redirect(url_for('admin_dashboard'))

    cursor.execute("SELECT * FROM Games WHERE GameID = ?", (game_id,))
    game = cursor.fetchone()
    cursor.execute("SELECT StockQuantity FROM Inventory WHERE GameID = ?", (game_id,))
    stock = cursor.fetchone().StockQuantity
    conn.close()
    return render_template('edit_game.html', game=game, stock=stock)

# ---------- Delete Game ----------
@app.route('/admin/delete_game/<int:game_id>', methods=['POST'])
def delete_game(game_id):
    if session.get('role') != 'Admin':
        flash('Access denied: Admins only', 'danger')
        return redirect(url_for('home'))

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM Inventory WHERE GameID = ?", (game_id,))
        cursor.execute("DELETE FROM Games WHERE GameID = ?", (game_id,))
        conn.commit()
        flash('Game deleted successfully', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Failed to delete game: {str(e)}', 'danger')
    finally:
        conn.close()
    return redirect(url_for('admin_dashboard'))

# ---------- Update Order Status ----------
@app.route('/admin/update_order_status/<int:order_id>', methods=['POST'])
def update_order_status(order_id):
    if session.get('role') != 'Admin':
        flash('Access denied: Admins only', 'danger')
        return redirect(url_for('home'))

    status = request.form['status']
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE Orders SET Status = ? WHERE OrderID = ?", (status, order_id))
        conn.commit()
        flash('Order status updated', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Failed to update status: {str(e)}', 'danger')
    finally:
        conn.close()
    return redirect(url_for('admin_dashboard'))

# ---------- Run Server ----------
if __name__ == '__main__':
    app.run(debug=True)