from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash
from datetime import datetime, timedelta
import sqlite3
import random
import numpy as np
from collections import defaultdict
import os

app = Flask(__name__)
app.secret_key = "inventory_ai_secret_key_2024"

# Database configuration
DB_PATH = os.path.join(os.path.dirname(__file__), 'instance', 'inventory.db')

def get_db():
    """Get database connection"""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database with tables"""
    conn = get_db()
    cur = conn.cursor()
    
    # Products table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sku TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        description TEXT,
        category TEXT NOT NULL,
        unit_price REAL NOT NULL,
        quantity INTEGER NOT NULL DEFAULT 0,
        reorder_point INTEGER NOT NULL DEFAULT 10,
        supplier TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # Stock movements table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS stock_movements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL,
        quantity_change INTEGER NOT NULL,
        movement_type TEXT NOT NULL,
        notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (product_id) REFERENCES products (id)
    )
    """)
    
    # AI insights table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS ai_insights (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER,
        insight_type TEXT NOT NULL,
        content TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (product_id) REFERENCES products (id)
    )
    """)
    
    # Settings table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        key TEXT UNIQUE NOT NULL,
        value TEXT NOT NULL
    )
    """)
    
    # Chat history table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS chat_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_message TEXT NOT NULL,
        ai_response TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # Insert default settings
    cur.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('company_name', 'InventoryAI Corp')")
    cur.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('currency', 'USD')")
    cur.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('low_stock_threshold', '20')")
    cur.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('forecast_horizon', '30')")
    cur.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('confidence_level', '0.95')")
    cur.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('auto_reorder', 'false')")
    
    conn.commit()
    conn.close()

def seed_data():
    """Seed initial data"""
    conn = get_db()
    cur = conn.cursor()
    
    # Check if data already exists
    cur.execute("SELECT COUNT(*) FROM products")
    if cur.fetchone()[0] > 0:
        conn.close()
        return
    
    # Sample products
    products = [
        ("SKU001", "Wireless Mouse", "Ergonomic wireless mouse with USB receiver", "Electronics", 29.99, 150, 20, "TechSupply Co"),
        ("SKU002", "Mechanical Keyboard", "RGB mechanical gaming keyboard", "Electronics", 89.99, 75, 15, "TechSupply Co"),
        ("SKU003", "USB-C Hub", "7-in-1 USB-C hub with HDMI", "Electronics", 49.99, 120, 25, "TechSupply Co"),
        ("SKU004", "Office Chair", "Ergonomic office chair with lumbar support", "Furniture", 299.99, 30, 10, "FurniturePlus"),
        ("SKU005", "Standing Desk", "Electric height adjustable desk", "Furniture", 599.99, 15, 5, "FurniturePlus"),
        ("SKU006", "Monitor Stand", "Adjustable monitor arm mount", "Furniture", 79.99, 45, 15, "FurniturePlus"),
        ("SKU007", "Notebook A4", "Premium A4 ruled notebook", "Stationery", 4.99, 500, 100, "OfficeDepot"),
        ("SKU008", "Pen Set", "Set of 12 ballpoint pens", "Stationery", 8.99, 300, 50, "OfficeDepot"),
        ("SKU009", "Sticky Notes", "Pack of 6 sticky note pads", "Stationery", 3.99, 400, 80, "OfficeDepot"),
        ("SKU010", "Desk Lamp", "LED desk lamp with dimmer", "Electronics", 45.99, 60, 20, "TechSupply Co"),
        ("SKU011", "Webcam HD", "1080p HD webcam with mic", "Electronics", 69.99, 90, 30, "TechSupply Co"),
        ("SKU012", "Headphones", "Wireless noise-canceling headphones", "Electronics", 149.99, 55, 20, "TechSupply Co"),
        ("SKU013", "Filing Cabinet", "3-drawer filing cabinet", "Furniture", 189.99, 25, 8, "FurniturePlus"),
        ("SKU014", "Whiteboard", "Magnetic whiteboard 4x3 ft", "Furniture", 89.99, 35, 10, "FurniturePlus"),
        ("SKU015", "Calculator", "Scientific calculator", "Electronics", 24.99, 80, 25, "TechSupply Co"),
        ("SKU016", "Stapler", "Heavy duty stapler", "Stationery", 12.99, 150, 40, "OfficeDepot"),
        ("SKU017", "Paper Clips", "Box of 500 paper clips", "Stationery", 2.99, 600, 150, "OfficeDepot"),
        ("SKU018", "Printer Paper", "Ream of 500 sheets A4", "Stationery", 6.99, 250, 75, "OfficeDepot"),
        ("SKU019", "USB Drive 32GB", "32GB USB flash drive", "Electronics", 12.99, 180, 40, "TechSupply Co"),
        ("SKU020", "HDMI Cable", "6ft HDMI cable", "Electronics", 9.99, 220, 50, "TechSupply Co"),
    ]
    
    cur.executemany("""
    INSERT INTO products (sku, name, description, category, unit_price, quantity, reorder_point, supplier)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, products)
    
    # Generate stock movements for the past 30 days
    categories = ["Electronics", "Furniture", "Stationery"]
    for product_id in range(1, 21):
        for days_ago in range(30, 0, -1):
            date = datetime.now() - timedelta(days=days_ago)
            # Random sales (negative) and restocks (positive)
            quantity_change = random.choice([-5, -3, -2, -1, 0, 2, 5, 10, 15])
            movement_type = "sale" if quantity_change < 0 else "restock"
            cur.execute("""
            INSERT INTO stock_movements (product_id, quantity_change, movement_type, notes, created_at)
            VALUES (?, ?, ?, ?, ?)
            """, (product_id, quantity_change, movement_type, f"Daily {movement_type}", date))
    
    # Generate some AI insights
    insight_templates = [
        ("demand_forecast", "Demand expected to increase by 15% in next 30 days"),
        ("slow_moving", "Sales velocity has decreased 20% from last month"),
        ("reorder_alert", "Recommend reordering soon to avoid stockout"),
        ("price_optimization", "Consider promotional pricing to increase turnover"),
        ("seasonal", "Historical data suggests increased demand in coming weeks"),
    ]
    
    for product_id in range(1, 21):
        insight_type, content = random.choice(insight_templates)
        cur.execute("""
        INSERT INTO ai_insights (product_id, insight_type, content, created_at)
        VALUES (?, ?, ?, ?)
        """, (product_id, insight_type, content, datetime.now() - timedelta(days=random.randint(1, 7))))
    
    conn.commit()
    conn.close()

# Initialize database on startup
init_db()
seed_data()

# ==================== ROUTES ====================

@app.route('/')
def index():
    return redirect(url_for('dashboard'))

@app.route('/dashboard')
def dashboard():
    conn = get_db()
    cur = conn.cursor()
    
    # KPI metrics
    cur.execute("SELECT COUNT(*) FROM products")
    total_products = cur.fetchone()[0]
    
    cur.execute("SELECT SUM(quantity * unit_price) FROM products")
    total_value = cur.fetchone()[0] or 0
    
    cur.execute("SELECT COUNT(*) FROM products WHERE quantity <= reorder_point")
    low_stock = cur.fetchone()[0]
    
    cur.execute("SELECT COUNT(*) FROM products WHERE quantity = 0")
    out_of_stock = cur.fetchone()[0]
    
    # Category distribution
    cur.execute("""
    SELECT category, SUM(quantity * unit_price) as value, SUM(quantity) as qty
    FROM products GROUP BY category
    """)
    category_data = [tuple(row) for row in cur.fetchall()]
    
    # Recent stock movements
    cur.execute("""
    SELECT sm.*, p.name, p.sku
    FROM stock_movements sm
    JOIN products p ON sm.product_id = p.id
    ORDER BY sm.created_at DESC LIMIT 10
    """)
    recent_movements = [dict(row) for row in cur.fetchall()]
    
    # Top products by value
    cur.execute("""
    SELECT name, category, quantity * unit_price as value
    FROM products ORDER BY value DESC LIMIT 5
    """)
    top_products = [tuple(row) for row in cur.fetchall()]
    
    # Stock status distribution
    cur.execute("""
    SELECT 
        CASE 
            WHEN quantity = 0 THEN 'Out of Stock'
            WHEN quantity <= reorder_point THEN 'Low Stock'
            ELSE 'In Stock'
        END as status,
        COUNT(*) as count
    FROM products GROUP BY status
    """)
    stock_status = [tuple(row) for row in cur.fetchall()]
    
    conn.close()
    
    return render_template('dashboard.html',
                         total_products=total_products,
                         total_value=total_value,
                         low_stock=low_stock,
                         out_of_stock=out_of_stock,
                         category_data=category_data,
                         recent_movements=recent_movements,
                         top_products=top_products,
                         stock_status=stock_status)

@app.route('/inventory')
def inventory():
    conn = get_db()
    cur = conn.cursor()
    
    # Get all products with search/filter
    search = request.args.get('search', '')
    category_filter = request.args.get('category', '')
    
    query = "SELECT * FROM products WHERE 1=1"
    params = []
    
    if search:
        query += " AND (name LIKE ? OR sku LIKE ? OR description LIKE ?)"
        params.extend([f'%{search}%', f'%{search}%', f'%{search}%'])
    
    if category_filter:
        query += " AND category = ?"
        params.append(category_filter)
    
    query += " ORDER BY created_at DESC"
    
    cur.execute(query, params)
    products = cur.fetchall()
    
    # Get categories for filter
    cur.execute("SELECT DISTINCT category FROM products ORDER BY category")
    categories = [row[0] for row in cur.fetchall()]
    
    conn.close()
    
    return render_template('inventory.html', products=products, categories=categories, search=search, category_filter=category_filter)

@app.route('/product/<int:product_id>')
def product_detail(product_id):
    conn = get_db()
    cur = conn.cursor()
    
    cur.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    product = cur.fetchone()
    
    if not product:
        flash('Product not found', 'error')
        return redirect(url_for('inventory'))
    
    # Stock history
    cur.execute("""
    SELECT DATE(created_at) as date, SUM(quantity_change) as net_change
    FROM stock_movements
    WHERE product_id = ?
    GROUP BY DATE(created_at)
    ORDER BY date DESC LIMIT 30
    """, (product_id,))
    stock_history = cur.fetchall()
    
    # AI insights for this product
    cur.execute("""
    SELECT * FROM ai_insights
    WHERE product_id = ?
    ORDER BY created_at DESC LIMIT 5
    """, (product_id,))
    insights = cur.fetchall()
    
    conn.close()
    
    return render_template('product_detail.html', product=product, stock_history=stock_history, insights=insights)

@app.route('/product/add', methods=['GET', 'POST'])
def add_product():
    if request.method == 'POST':
        conn = get_db()
        cur = conn.cursor()
        
        try:
            cur.execute("""
            INSERT INTO products (sku, name, description, category, unit_price, quantity, reorder_point, supplier)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                request.form['sku'],
                request.form['name'],
                request.form.get('description', ''),
                request.form['category'],
                float(request.form['unit_price']),
                int(request.form['quantity']),
                int(request.form.get('reorder_point', 10)),
                request.form.get('supplier', '')
            ))
            
            # Add initial stock movement
            product_id = cur.lastrowid
            cur.execute("""
            INSERT INTO stock_movements (product_id, quantity_change, movement_type, notes)
            VALUES (?, ?, 'initial', 'Initial stock')
            """, (product_id, int(request.form['quantity'])))
            
            conn.commit()
            flash('Product added successfully', 'success')
        except sqlite3.IntegrityError:
            flash('SKU already exists', 'error')
        finally:
            conn.close()
        
        return redirect(url_for('inventory'))
    
    return render_template('product_form.html', product=None, action='Add')

@app.route('/product/edit/<int:product_id>', methods=['GET', 'POST'])
def edit_product(product_id):
    conn = get_db()
    cur = conn.cursor()
    
    if request.method == 'POST':
        try:
            old_quantity = int(request.form.get('old_quantity', 0))
            new_quantity = int(request.form['quantity'])
            quantity_diff = new_quantity - old_quantity
            
            cur.execute("""
            UPDATE products SET
                name = ?, description = ?, category = ?, unit_price = ?,
                quantity = ?, reorder_point = ?, supplier = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """, (
                request.form['name'],
                request.form.get('description', ''),
                request.form['category'],
                float(request.form['unit_price']),
                new_quantity,
                int(request.form.get('reorder_point', 10)),
                request.form.get('supplier', ''),
                product_id
            ))
            
            # Record stock movement if quantity changed
            if quantity_diff != 0:
                movement_type = "restock" if quantity_diff > 0 else "adjustment"
                cur.execute("""
                INSERT INTO stock_movements (product_id, quantity_change, movement_type, notes)
                VALUES (?, ?, ?, ?)
                """, (product_id, quantity_diff, movement_type, 'Manual adjustment'))
            
            conn.commit()
            flash('Product updated successfully', 'success')
        except Exception as e:
            flash(f'Error updating product: {str(e)}', 'error')
        finally:
            conn.close()
        
        return redirect(url_for('product_detail', product_id=product_id))
    
    cur.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    product = cur.fetchone()
    conn.close()
    
    if not product:
        flash('Product not found', 'error')
        return redirect(url_for('inventory'))
    
    return render_template('product_form.html', product=product, action='Edit')

@app.route('/product/delete/<int:product_id>', methods=['POST'])
def delete_product(product_id):
    conn = get_db()
    cur = conn.cursor()
    
    try:
        cur.execute("DELETE FROM stock_movements WHERE product_id = ?", (product_id,))
        cur.execute("DELETE FROM ai_insights WHERE product_id = ?", (product_id,))
        cur.execute("DELETE FROM products WHERE id = ?", (product_id,))
        conn.commit()
        flash('Product deleted successfully', 'success')
    except Exception as e:
        flash(f'Error deleting product: {str(e)}', 'error')
    finally:
        conn.close()
    
    return redirect(url_for('inventory'))

@app.route('/analytics')
def analytics():
    conn = get_db()
    cur = conn.cursor()
    
    # Demand forecasting data
    cur.execute("""
    SELECT DATE(created_at) as date, SUM(ABS(quantity_change)) as total_sales
    FROM stock_movements
    WHERE movement_type = 'sale'
    GROUP BY DATE(created_at)
    ORDER BY date DESC LIMIT 30
    """)
    sales_data = [tuple(row) for row in cur.fetchall()]
    
    # Category turnover
    cur.execute("""
    SELECT category, 
           SUM(quantity * unit_price) as total_value,
           AVG(quantity) as avg_quantity
    FROM products GROUP BY category
    """)
    category_turnover = [tuple(row) for row in cur.fetchall()]
    
    # Inventory value by category
    cur.execute("""
    SELECT category, SUM(quantity * unit_price) as value
    FROM products GROUP BY category
    """)
    inventory_value = [tuple(row) for row in cur.fetchall()]
    
    # Days of inventory remaining (simplified)
    cur.execute("""
    SELECT p.name, p.quantity, 
           COALESCE(AVG(ABS(sm.quantity_change)), 0) as avg_daily_sales
    FROM products p
    LEFT JOIN stock_movements sm ON p.id = sm.product_id AND sm.movement_type = 'sale'
    GROUP BY p.id
    ORDER BY avg_daily_sales DESC LIMIT 10
    """)
    days_inventory = [tuple(row) for row in cur.fetchall()]
    
    conn.close()
    
    return render_template('analytics.html',
                         sales_data=sales_data,
                         category_turnover=category_turnover,
                         inventory_value=inventory_value,
                         days_inventory=days_inventory)

@app.route('/ai-agent')
def ai_agent():
    conn = get_db()
    cur = conn.cursor()
    
    # Get recent chat history
    cur.execute("SELECT * FROM chat_history ORDER BY created_at DESC LIMIT 20")
    chat_history = cur.fetchall()
    
    # Get low stock products for quick reference
    cur.execute("""
    SELECT name, sku, quantity, reorder_point
    FROM products
    WHERE quantity <= reorder_point
    ORDER BY quantity ASC LIMIT 5
    """)
    low_stock_products = cur.fetchall()
    
    conn.close()
    
    return render_template('ai_agent.html', chat_history=chat_history, low_stock_products=low_stock_products)

@app.route('/ai-chat', methods=['POST'])
def ai_chat():
    user_message = request.json.get('message', '').strip()
    
    if not user_message:
        return jsonify({'error': 'Please enter a message'}), 400
    
    # Generate AI response based on user query
    response = generate_ai_response(user_message)
    
    # Save to chat history
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
    INSERT INTO chat_history (user_message, ai_response)
    VALUES (?, ?)
    """, (user_message, response))
    conn.commit()
    conn.close()
    
    return jsonify({'response': response, 'message': user_message})

def generate_ai_response(message):
    """Generate AI response based on user query"""
    message_lower = message.lower()
    conn = get_db()
    cur = conn.cursor()
    
    # Get current inventory stats
    cur.execute("SELECT COUNT(*) FROM products")
    total_products = cur.fetchone()[0]
    
    cur.execute("SELECT SUM(quantity * unit_price) FROM products")
    total_value = cur.fetchone()[0] or 0
    
    cur.execute("SELECT COUNT(*) FROM products WHERE quantity <= reorder_point")
    low_stock_count = cur.fetchone()[0]
    
    cur.execute("SELECT COUNT(*) FROM products WHERE quantity = 0")
    out_of_stock_count = cur.fetchone()[0]
    
    # Analyze query type and generate appropriate response
    if any(word in message_lower for word in ['low', 'running out', 'stock']):
        cur.execute("""
        SELECT name, sku, quantity, reorder_point
        FROM products
        WHERE quantity <= reorder_point
        ORDER BY quantity ASC LIMIT 10
        """)
        low_products = cur.fetchall()
        
        if low_products:
            response = f"📦 **Low Stock Alert**: I found {low_stock_count} products with low stock:\n\n"
            for p in low_products:
                response += f"• **{p[0]}** (SKU: {p[1]}) - Current: {p[2]}, Reorder at: {p[3]}\n"
            response += "\n💡 **Recommendation**: Consider reordering these items soon to avoid stockouts."
        else:
            response = "✅ Good news! All products are currently above their reorder points."
    
    elif any(word in message_lower for word in ['total', 'value', 'worth']):
        response = f"💰 **Inventory Value Summary**:\n\n"
        response += f"• Total Products: {total_products}\n"
        response += f"• Total Inventory Value: ${total_value:,.2f}\n"
        response += f"• Low Stock Items: {low_stock_count}\n"
        response += f"• Out of Stock: {out_of_stock_count}\n"
        
        cur.execute("""
        SELECT category, SUM(quantity * unit_price) as value
        FROM products GROUP BY category ORDER BY value DESC
        """)
        categories = cur.fetchall()
        response += "\n**Value by Category:**\n"
        for cat in categories:
            response += f"• {cat[0]}: ${cat[1]:,.2f}\n"
    
    elif any(word in message_lower for word in ['reorder', 'order', 'buy']):
        cur.execute("""
        SELECT name, sku, quantity, reorder_point, supplier
        FROM products
        WHERE quantity <= reorder_point
        ORDER BY (reorder_point - quantity) DESC LIMIT 10
        """)
        reorder_items = cur.fetchall()
        
        if reorder_items:
            response = f"🔄 **Reorder Suggestions** ({len(reorder_items)} items):\n\n"
            for p in reorder_items:
                qty_needed = p[3] - p[2] + 10  # Order to 10 above reorder point
                response += f"• **{p[0]}** (SKU: {p[1]})\n"
                response += f"  Current: {p[2]} | Reorder Point: {p[3]} | Suggested: {qty_needed}\n"
                response += f"  Supplier: {p[4] or 'Not specified'}\n\n"
        else:
            response = "✅ No items currently need reordering."
    
    elif any(word in message_lower for word in ['category', 'categories', 'type']):
        cur.execute("""
        SELECT category, COUNT(*) as count, SUM(quantity) as total_qty, SUM(quantity * unit_price) as value
        FROM products GROUP BY category ORDER BY value DESC
        """)
        categories = cur.fetchall()
        
        response = "📊 **Inventory by Category**:\n\n"
        for cat in categories:
            response += f"**{cat[0]}**\n"
            response += f"  • Products: {cat[1]}\n"
            response += f"  • Total Quantity: {cat[2]}\n"
            response += f"  • Total Value: ${cat[3]:,.2f}\n\n"
    
    elif any(word in message_lower for word in ['trend', 'history', 'past', 'month']):
        cur.execute("""
        SELECT DATE(created_at) as date, 
               SUM(CASE WHEN movement_type = 'sale' THEN ABS(quantity_change) ELSE 0 END) as sales,
               SUM(CASE WHEN movement_type = 'restock' THEN quantity_change ELSE 0 END) as restocks
        FROM stock_movements
        WHERE created_at >= DATE('now', '-30 days')
        GROUP BY DATE(created_at)
        ORDER BY date
        """)
        trends = cur.fetchall()
        
        if trends:
            total_sales = sum(t[1] for t in trends)
            total_restocks = sum(t[2] for t in trends)
            response = f"📈 **30-Day Trends**:\n\n"
            response += f"• Total Sales: {total_sales} units\n"
            response += f"• Total Restocks: {total_restocks} units\n"
            response += f"• Net Change: {total_restocks - total_sales} units\n"
            response += f"\n📅 **Recent Activity** (Last 7 days):\n"
            for t in trends[-7:]:
                response += f"  {t[0]}: Sales {t[1]}, Restocks {t[2]}\n"
        else:
            response = "📈 No trend data available for the past 30 days."
    
    elif any(word in message_lower for word in ['top', 'best', 'selling']):
        cur.execute("""
        SELECT p.name, p.category, SUM(ABS(sm.quantity_change)) as total_sales
        FROM products p
        JOIN stock_movements sm ON p.id = sm.product_id AND sm.movement_type = 'sale'
        GROUP BY p.id
        ORDER BY total_sales DESC LIMIT 10
        """)
        top_products = cur.fetchall()
        
        response = "🏆 **Top Selling Products**:\n\n"
        for i, p in enumerate(top_products, 1):
            response += f"{i}. **{p[0]}** ({p[1]}) - {p[2]} units sold\n"
    
    elif any(word in message_lower for word in ['forecast', 'predict', 'future', 'demand']):
        cur.execute("""
        SELECT category, 
               AVG(ABS(quantity_change)) as avg_daily_sales
        FROM stock_movements sm
        JOIN products p ON sm.product_id = p.id
        WHERE sm.movement_type = 'sale'
        GROUP BY category
        """)
        forecasts = cur.fetchall()
        
        response = "🔮 **Demand Forecast (Next 30 Days)**:\n\n"
        for cat in forecasts:
            predicted = int(cat[1] * 30)
            response += f"**{cat[0]}**: ~{predicted} units expected\n"
        response += "\n⚠️ Note: This is a simple projection based on historical averages. For more accurate forecasts, consider using machine learning models."
    
    elif any(word in message_lower for word in ['help', 'what can you do']):
        response = """🤖 **AI Inventory Agent - How I Can Help**:\n\n
You can ask me about:\n
• **Stock Levels**: "What products are running low?"
• **Inventory Value**: "What's the total inventory value?"
• **Reordering**: "Suggest reordering for electronics"
• **Trends**: "Show me inventory trends for last month"
• **Categories**: "Show inventory by category"
• **Top Products**: "What are the top selling products?"
• **Forecasting**: "Predict demand for next month"
• **General Stats**: "Give me an inventory summary"

Try asking any of these questions!"""
    
    else:
        # Default response with inventory summary
        response = f"""📋 **Inventory Summary**:\n\n
• Total Products: {total_products}
• Total Value: ${total_value:,.2f}
• Low Stock: {low_stock_count} items
• Out of Stock: {out_of_stock_count} items

💡 Try asking me about:
- "What products are running low?"
- "Show me inventory trends"
- "Suggest reordering"
- "What's the total inventory value?"

Or type "help" to see all available commands."""
    
    conn.close()
    return response

@app.route('/settings', methods=['GET', 'POST'])
def settings():
    conn = get_db()
    cur = conn.cursor()
    
    if request.method == 'POST':
        for key in ['company_name', 'currency', 'low_stock_threshold', 'forecast_horizon', 'confidence_level']:
            if key in request.form:
                cur.execute("UPDATE settings SET value = ? WHERE key = ?", 
                          (request.form[key], key))
        
        # Handle auto_reorder checkbox
        auto_reorder = 'true' if 'auto_reorder' in request.form else 'false'
        cur.execute("UPDATE settings SET value = ? WHERE key = ?", (auto_reorder, 'auto_reorder'))
        
        conn.commit()
        flash('Settings updated successfully', 'success')
        return redirect(url_for('settings'))
    
    # Get current settings
    cur.execute("SELECT key, value FROM settings")
    settings_dict = {row[0]: row[1] for row in cur.fetchall()}
    
    conn.close()
    
    return render_template('settings.html', settings=settings_dict)

# Error handlers
@app.errorhandler(404)
def not_found(e):
    return render_template('error.html', error='Page not found'), 404

@app.errorhandler(500)
def server_error(e):
    return render_template('error.html', error='Server error'), 500

if __name__ == '__main__':
    # Run on all network interfaces (0.0.0.0) to allow access from other devices
    app.run(debug=True, host='0.0.0.0', port=5000)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS products (
        product_id INT PRIMARY KEY,
        name VARCHAR(100),
        stock INT,
        reorder_level INT,
        max_capacity INT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS sales (
        sale_id INT AUTO_INCREMENT PRIMARY KEY,
        product_id INT,
        demand INT,
        date DATETIME
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        order_id INT AUTO_INCREMENT PRIMARY KEY,
        product_id INT,
        quantity INT,
        date DATETIME
    )
    """)

    cur.execute("SELECT * FROM users WHERE username=%s", ("admin",))
    if not cur.fetchone():
        hashed = bcrypt.hashpw("admin".encode(), bcrypt.gensalt())
        cur.execute("INSERT INTO users (username, password) VALUES (%s, %s)", ("admin", hashed))

    cur.execute("SELECT * FROM products WHERE product_id=1")
    if not cur.fetchone():
        cur.execute("INSERT INTO products VALUES (1, 'Laptop', 100, 30, 150)")

    conn.commit()
    conn.close()

init_db()

def forecast():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT demand FROM sales")
    data = [x[0] for x in cur.fetchall()]
    conn.close()

    if len(data) < 5:
        return 10

    X = np.array(range(len(data))).reshape(-1,1)
    y = np.array(data)

    model = LinearRegression()
    model.fit(X,y)

    return int(model.predict([[len(data)]])[0])

def run_agent():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT stock, reorder_level, max_capacity FROM products WHERE product_id=%s", (1,))
    stock, reorder, max_cap = cur.fetchone()

    demand = random.randint(5,20)
    stock -= demand

    cur.execute("INSERT INTO sales (product_id, demand, date) VALUES (%s, %s, %s)",
                (1, demand, datetime.now()))

    msg = f"Demand: {demand}, Stock: {stock}"

    if stock <= reorder:
        pred = forecast()
        qty = max_cap - stock + pred
        stock += qty

        cur.execute("INSERT INTO orders (product_id, quantity, date) VALUES (%s, %s, %s)",
                    (1, qty, datetime.now()))

        msg += f" | Reordered {qty}"

    cur.execute("UPDATE products SET stock=%s WHERE product_id=%s", (stock,1))

    conn.commit()
    conn.close()

    return msg

@app.route("/", methods=["GET","POST"])
def login():
    if request.method == "POST":
        user = request.form["username"]
        pwd = request.form["password"]

        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT password FROM users WHERE username=%s", (user,))
        result = cur.fetchone()
        conn.close()

        if result and bcrypt.checkpw(pwd.encode(), result[0]):
            session["user"] = user
            return redirect("/dashboard")

    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/")

    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT * FROM products")
    products = cur.fetchall()

    cur.execute("SELECT * FROM sales")
    sales = cur.fetchall()

    cur.execute("SELECT * FROM orders")
    orders = cur.fetchall()

    conn.close()

    return render_template("dashboard.html", products=products, sales=sales, orders=orders)

@app.route("/run")
def run():
    if "user" not in session:
        return redirect("/")
    run_agent()
    return redirect("/dashboard")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)