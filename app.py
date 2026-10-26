from flask import Flask, render_template, request, redirect, url_for, session
import mysql.connector
from Model import predict, get_model_evaluation
from Compare import compare_neighborhoods

app = Flask(__name__)
app.secret_key = 'your_secret_key'  # Needed for session tracking

# Database connection helper
def get_db():
    return mysql.connector.connect(
        host='localhost',
        user='root',
        password='',
        database='dariai'
    )

#========================== AUTHENTICATION ROUTES ==============================================#


@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        mail = request.form['mail']
        password = request.form['password']
        
        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE mail = %s AND password = %s", (mail, password))
        user = cursor.fetchone()
        cursor.close()
        db.close()
        
        if user:
            session['mail'] = user['mail']
            session['user_id'] = user['ID']
            # Safely handle role (default to 'user' if column is null or missing)
            user_role = user.get('role') or 'user'
            session['role'] = user_role 
            
            if user_role == "admin":
                return redirect(url_for('dashboard'))
            else:
                return redirect(url_for('home'))
                
        error = "Invalid email or password. Please try again."
            
    return render_template('login.html', error=error)


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form['name']
        number = request.form['number']
        mail = request.form['mail']
        password = request.form['password']
        
        db = get_db()
        cursor = db.cursor()
        # Optionally insert default role 'user' if your table requires it
        cursor.execute(
            "INSERT INTO users (name, number, mail, password, role) VALUES (%s, %s, %s, %s, 'user')", 
            (name, number, mail, password)
        )
        db.commit()
        cursor.close()
        db.close()
        
        return redirect(url_for('login'))
        
    return render_template('signup.html')


@app.route('/logout')
def logout():
    session.clear()  # Clear all session data securely
    return redirect(url_for('login'))


@app.route('/dashboard')
def dashboard():
    # Verify authentication
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT ID, name, mail, number, password FROM users WHERE ID = %s", (session['user_id'],))
    user_info = cursor.fetchone()
    cursor.close()
    db.close()

    if not user_info:
        session.clear()
        return redirect(url_for('login'))
        
    return render_template('dashboard.html', user=user_info)


@app.route('/browse')
def browse_houses():
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    cursor.execute("""
        SELECT users.name , properties.ID, properties.ID_Provider, properties.Name, properties.City, properties.Neighbourhood, properties.Size, properties.Pieces, properties.BathroomCount, properties.BedroomCount, properties.Price FROM properties , users where properties.ID_Provider=users.ID and properties.status='Available';
    """)
    properties = cursor.fetchall()
    
    cursor.close()
    db.close()
    
    return render_template('List.html', properties=properties)


#========================== HOME ROUTE ==============================================#

@app.route('/welcome', methods=['GET'])
def home():
    if 'mail' not in session:
        return redirect(url_for('login'))
    
    return render_template('Welcome.html') 


@app.route('/request-rent', methods=['GET', 'POST'])
def request_rent():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    if request.method == 'POST':
        # Grab values from the HTML form
        user_id = session['user_id']
        property_id = request.form['ID_Property']
        rent_start_date = request.form['rent_start']
        rent_end_date = request.form['rent_end']

        # Insert into the 'request' table matching your new columns
        cursor.execute("""
            INSERT INTO request (ID_User, ID_Property, rent_start, rent_end) 
            VALUES (%s, %s, %s, %s)
        """, (user_id, property_id, rent_start_date, rent_end_date))
        
        db.commit()

        cursor.execute("""
            UPDATE properties SET status='Rented' WHERE ID=%s
        """, (property_id,))
        db.commit()

        cursor.close()
        db.close()
        
        # Redirect after successful submission
        return redirect(url_for('dashboard'))
      
    # GET request: Fetch available properties for the dropdown
    cursor.execute("""
        SELECT * FROM properties WHERE status='Available'
    """)
    available_properties = cursor.fetchall()
    cursor.close()
    db.close()
    
    return render_template('RequestRent.html', properties=available_properties)



@app.route('/add-property', methods=['GET', 'POST'])
def add_property():
    # Ensure the user is logged in
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    if request.method == 'POST':
        # Retrieve form fields matching your database schema
        id_provider = session['user_id']
        name = request.form['name']
        city = request.form['city']
        neighbourhood = request.form['neighbourhood']
        size = request.form['size']
        pieces = request.form['pieces']
        bathroom_count = request.form['bathroom_count']
        bedroom_count = request.form['bedroom_count']
        price = request.form['price']
        
        db = get_db()
        cursor = db.cursor()
        
        # Insert query into properties table
        cursor.execute("""
            INSERT INTO properties 
            (ID_Provider, Name, City, Neighbourhood, Size, Pieces, BathroomCount, BedroomCount, Price) 
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (id_provider, name, city, neighbourhood, size, pieces, bathroom_count, bedroom_count, price))
        
        db.commit()
        cursor.close()
        db.close()
        
        # Redirect back to the listings page
        return redirect(url_for('browse_houses'))
        
    return render_template('AddProperty.html')








#========================== MACHINE LEARNING ROUTES ==============================================#

@app.route('/', methods=['GET', 'POST'])
@app.route('/Predict', methods=['GET', 'POST'])
def prediction_home():
    # Protect this route so only logged-in users can access it
    if 'mail' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        neighborhood = request.form['neighborhood']
        city = request.form['city'] 
        base_size = float(request.form['size'])
        pieces = int(request.form['pieces'])
        bedrooms = int(request.form['bedrooms'])
        bathrooms = int(request.form['bathrooms'])  

        size_variations = [base_size - 10, base_size - 5, base_size, base_size + 5, base_size + 10]
        results = []

        for sz in size_variations:
            if sz <= 0:
                continue
                
            pred_price = predict(sz, pieces, bedrooms, bathrooms, neighborhood, city)
            price_per_m2 = round(pred_price / sz, 3)
            
            results.append({
                'size': sz,
                'is_base': (sz == base_size),
                'predicted_price': pred_price,
                'price_per_m2': price_per_m2
            })

        best_deal_size = min(results, key=lambda item: item['price_per_m2'])['size']
        base_prediction = next(item for item in results if item['is_base'])

        return render_template(
            'Home.html',
            x=base_prediction['predicted_price'],
            p=base_prediction['price_per_m2'],
            variations=results,
            best_deal_size=best_deal_size,
            neighborhood=neighborhood,
            city=city,
            size=base_size,
            pieces=pieces,
            bedrooms=bedrooms,
            bathrooms=bathrooms
        )
    else:
        return render_template('Home.html')


@app.route('/Performance', methods=['GET', 'POST'])
def metrics_dashboard():
    eval_results = get_model_evaluation()
    return render_template('Performance.html', metrics=eval_results)


@app.route('/compare', methods=['GET', 'POST'])
def compare():
    results = None
    selected_n1 = None
    selected_n2 = None

    if request.method == 'POST':
        selected_n1 = request.form.get('neighborhood_a')
        selected_n2 = request.form.get('neighborhood_b')

        if selected_n1 and selected_n2:
            results = compare_neighborhoods(selected_n1, selected_n2)

    return render_template(
        'compare.html', 
        results=results, 
        selected_n1=selected_n1, 
        selected_n2=selected_n2
    )


if __name__ == '__main__':
    app.run(debug=True)