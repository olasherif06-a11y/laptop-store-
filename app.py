import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for
from werkzeug.utils import secure_filename

app = Flask(__name__)

UPLOAD_FOLDER = 'static/uploads/'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}

# إنشاء قاعدة البيانات والجداول
def init_db():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    # جدول المنتجات
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            specs TEXT NOT NULL,
            gift TEXT,
            category TEXT NOT NULL,
            images TEXT NOT NULL
        )
    ''')
    # جدول الإعدادات
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            whatsapp TEXT,
            vodafone_cash TEXT,
            instapay_id TEXT
        )
    ''')
    # وضع بيانات افتراضية لو الجدول فاضي
    cursor.execute('SELECT COUNT(*) FROM settings')
    if cursor.fetchone()[0] == 0:
        cursor.execute('''
            INSERT INTO settings (whatsapp, vodafone_cash, instapay_id)
            VALUES ('201012345678', '01012345678', 'name@instapay')
        ''')
    conn.commit()
    conn.close()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# دالة مساعدة للحصول على الإعدادات الحالية
def get_settings():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM settings WHERE id = 1')
    settings = cursor.fetchone()
    conn.close()
    return settings

# واجهة الزبون (الصفحة الرئيسية)
@app.route('/')
def index():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM products')
    products_raw = cursor.fetchall()
    conn.close()
    
    products = []
    for row in products_raw:
        product = dict(row)
        product['images_list'] = row['images'].split(',') if row['images'] else []
        products.append(product)
        
    site_settings = get_settings()
    return render_template('index.html', products=products, settings=site_settings)

# لوحة التحكم (إضافة منتج وتعديل الإعدادات)
@app.route('/admin', methods=['GET', 'POST'])
def admin_panel():
    if request.method == 'POST':
        # لو الفورم المبعوتة هي فورم تحديث الإعدادات
        if 'update_settings' in request.form:
            whatsapp = request.form.get('whatsapp')
            vodafone_cash = request.form.get('vodafone_cash')
            instapay_id = request.form.get('instapay_id')
            
            conn = sqlite3.connect('database.db')
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE settings 
                SET whatsapp = ?, vodafone_cash = ?, instapay_id = ?
                WHERE id = 1
            ''', (whatsapp, vodafone_cash, instapay_id))
            conn.commit()
            conn.close()
            return "<h3>تم تحديث بيانات التواصل والدفع بنجاح!</h3><a href='/admin'>العودة للوحة التحكم</a>"
            
        # لو الفورم هي فورم إضافة منتج جديد
        else:
            product_name = request.form.get('product_name')
            price = request.form.get('price')
            specs = request.form.get('specs')
            gift = request.form.get('gift')
            category = request.form.get('category')
            
            files = request.files.getlist('images')
            saved_images = []
            for file in files:
                if file and allowed_file(file.filename):
                    filename = secure_filename(file.filename)
                    file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                    saved_images.append(filename)
            
            images_str = ",".join(saved_images)
            
            conn = sqlite3.connect('database.db')
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO products (name, price, specs, gift, category, images)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (product_name, float(price), specs, gift, category, images_str))
            conn.commit()
            conn.close()
            return "<h3>تم حفظ المنتج بنجاح!</h3><a href='/admin'>إضافة منتج آخر</a> أو <a href='/'>اذهب للمتجر</a>"

    site_settings = get_settings()
    return render_template('admin.html', settings=site_settings)

if __name__ == '__main__':
    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER)
    init_db()
    app.run(debug=True, port=8080)