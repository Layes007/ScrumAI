from flask import Flask, jsonify, render_template, request, redirect, url_for, session
import mysql.connector
from Model import explain_prediction, predict, get_model_evaluation
from Compare import compare_neighborhoods
from Visualization import generate_real_estate_dashboard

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

@app.route('/', methods=['GET', 'POST'])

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
                return redirect(url_for('admin_dashboard'))  # Redirect to admin dashboard if role is admin
            else:
                return redirect(url_for('home'))
                
        error = "Invalid email or password. Please try again."
            
    return render_template('login.html', error=error)



@app.route('/admin-dashboard')
def admin_dashboard():
    return render_template('AdminDashboard.html')




@app.route('/manage-request',methods=['GET', 'POST'])
@app.route('/manage-request')
def manage_requests():
    db = get_db()
    cursor = db.cursor(dictionary=True)
    
    query = """
        SELECT 
            r.ID AS request_id, 
            u.ID AS user_id, 
            p.ID AS property_id, 
            u.name AS user_name, 
            u.mail AS user_email, 
            u.number AS user_phone, 
            p.Name AS property_name, 
            p.City AS property_city, 
            p.Neighbourhood AS property_neighbourhood, 
            p.Price AS property_price, 
            r.rent_start, 
            r.rent_end 
        FROM request r 
        JOIN users u ON r.ID_User = u.ID 
        JOIN properties p ON r.ID_Property = p.ID;
    """
    
    cursor.execute(query)
    requests_list = cursor.fetchall()  # Store rows in a variable
    cursor.close()  # Always close cursor after fetching
    
    return render_template('ManageRequests.html', requests=requests_list)




@app.route('/delete-request', methods=['POST'])
def delete_request():
    req_id = request.form.get('request_id')
    prop_id = request.form.get('property_id')
    
    if not req_id or not prop_id:
        # Optional: handle missing IDs
        return redirect(url_for('manage_requests'))

    db = get_db()
    cursor = db.cursor()
    
    try:
        # 1. Delete the request from the requests table
        cursor.execute("DELETE FROM request WHERE ID = %s", (req_id,))
        
        # 2. Update the property status back to "Available" (matching your property table schema default/values)
        cursor.execute("UPDATE properties SET Status = 'Available' WHERE ID = %s", (prop_id,))
        
        # Commit the transaction to save changes
        db.commit()
    except Exception as e:
        db.rollback()  # Rollback if anything goes wrong
        print(f"Error handling request closure: {e}")
    finally:
        cursor.close()
        
    return redirect(url_for('manage_requests'))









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
    
    # 1. Fetch user information
    cursor.execute("SELECT ID, name, mail, number, password FROM users WHERE ID = %s", (session['user_id'],))
    user_info = cursor.fetchone()

    if not user_info:
        cursor.close()
        db.close()
        session.clear()
        return redirect(url_for('login'))
        
    # 2. Fetch user's favourite properties using ID_Provider for the join
    cursor.execute("""
        SELECT p.*, u.name as provider_name 
        FROM favourites f
        JOIN properties p ON f.id_property = p.ID
        LEFT JOIN users u ON p.ID_Provider = u.ID
        WHERE f.id_user = %s
    """, (session['user_id'],))
    favourites = cursor.fetchall()

    cursor.close()
    db.close()

    # Pass both user info and favourites to the template
    return render_template('dashboard.html', user=user_info, favourites=favourites)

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
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    if request.method == 'POST':
        id_provider = session['user_id']
        name = request.form['name']
        city = request.form['city']
        neighbourhood = request.form['neighbourhood']
        size = float(request.form['size'])
        pieces = int(request.form['pieces'])
        bedroom_count = int(request.form['bedroom_count'])
        bathroom_count = int(request.form['bathroom_count'])
        
        action = request.form.get('action')
        
        # Run your machine learning model prediction function
        predicted_price = predict(
            size=size,
            pieces=pieces,
            bedrooms=bedroom_count,
            bathrooms=bathroom_count,
            neighborhood=neighbourhood,
            city=city
        )
        
        # Calculate range (-350 and +350)
        min_price = max(0, round(predicted_price - 350, 2))
        max_price = round(predicted_price + 350, 2)
        
        if action == 'publish':
            # Retrieve the specific price chosen by the user within the range
            final_price = float(request.form['price'])
            
            db = get_db()
            cursor = db.cursor()
            cursor.execute("""
                INSERT INTO properties 
                (ID_Provider, Name, City, Neighbourhood, Size, Pieces, BathroomCount, BedroomCount, Price) 
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (id_provider, name, city, neighbourhood, size, pieces, bathroom_count, bedroom_count, final_price))
            
            db.commit()
            cursor.close()
            db.close()
            return redirect(url_for('browse_houses'))
            
        # Preview step: Pass min_price and max_price to template
        return render_template('AddProperty.html', 
                               name=name, city=city, neighbourhood=neighbourhood,
                               size=size, pieces=pieces, bedroom_count=bedroom_count, 
                               bathroom_count=bathroom_count,
                               predicted_price=predicted_price,
                               min_price=min_price, max_price=max_price, 
                               show_preview=True)
                               
    return render_template('AddProperty.html', show_preview=False)








#========================== MACHINE LEARNING ROUTES ==============================================#
@app.route("/Predict", methods=["GET", "POST"])
def prediction_home():
  # Protect this route so only logged-in users can access it
  if "mail" not in session:
    return redirect(url_for("login"))

  if request.method == "POST":
    neighborhood = request.form["neighborhood"]
    city = request.form["city"]
    base_size = float(request.form["size"])
    pieces = int(request.form["pieces"])
    bedrooms = int(request.form["bedrooms"])
    bathrooms = int(request.form["bathrooms"])

    size_variations = [
        base_size - 10,
        base_size - 5,
        base_size,
        base_size + 5,
        base_size + 10,
    ]
    results = []

    for sz in size_variations:
      if sz <= 0:
        continue

      pred_price = predict(sz, pieces, bedrooms, bathrooms, neighborhood, city)
      price_per_m2 = round(pred_price / sz, 3)

      results.append({
          "size": sz,
          "is_base": (sz == base_size),
          "predicted_price": pred_price,
          "price_per_m2": price_per_m2,
      })

    best_deal_size = min(results, key=lambda item: item["price_per_m2"])["size"]
    base_prediction = next(item for item in results if item["is_base"])

    # --- GET EXPLANATION FOR THE BASE SIZE ---
    explanation = explain_prediction(
        base_size, pieces, bedrooms, bathrooms, neighborhood, city
    )

    return render_template(
        "Home.html",
        x=base_prediction["predicted_price"],
        p=base_prediction["price_per_m2"],
        variations=results,
        best_deal_size=best_deal_size,
        neighborhood=neighborhood,
        city=city,
        size=base_size,
        pieces=pieces,
        bedrooms=bedrooms,
        bathrooms=bathrooms,
        # Pass explanation details to your HTML template
        explanation=explanation["breakdown"],
        base_price=explanation["base_price"],
    )
  else:
    return render_template("Home.html")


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






from flask import session, redirect, url_for, request, flash

@app.route('/add_favorite', methods=['POST'])
def add_favorite():
    # Make sure the user is logged in
    if 'user_id' not in session:
        flash('Please log in to save favourites.', 'warning')
        return redirect(url_for('login'))
        
    user_id = session['user_id']
    property_id = request.form.get('property_id')
    
    if not property_id:
        flash('Invalid property selection.', 'danger')
        return redirect(url_for('browse_houses')) # Replace with your actual property listing route
    
    db = get_db()
    cursor = db.cursor()
    

        # Using INSERT IGNORE (or INSERT ... ON DUPLICATE KEY UPDATE) 
        # to prevent errors if the user clicks favorite multiple times on the same property
    cursor.execute(
            "INSERT IGNORE INTO favourites (id_user, id_property) VALUES (%s, %s)",
            (user_id, property_id)
        )
    db.commit()
    flash('Property added to your favourites!', 'success')

    flash('Could not add to favourites. Please try again.', 'danger')
  
    cursor.close()
        
    return redirect(request.referrer or url_for('browse_houses'))





@app.route("/dataset_visualizations", methods=["GET"])
def dataset_visualizations():
    # Call the function to generate the Base64 image string on-demand
    chart_data = generate_real_estate_dashboard()

    # Pass it to your HTML template
    return render_template("visualizations.html", chart_data=chart_data)











if __name__ == '__main__':
    app.run(debug=True)