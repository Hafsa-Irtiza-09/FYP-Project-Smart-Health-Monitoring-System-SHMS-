from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import os
from datetime import datetime
import pandas as pd
from database import delete_all_health_record, init_db, add_health_record, get_all_records, get_records_for_charts, delete_health_record

app = Flask(__name__)
app.secret_key = '123456'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

init_db()

def validate_health_data(weight, bp_systolic, bp_diastolic, blood_sugar, date_str):
    """Validate health data inputs"""
    errors = []
    
    # Validate weight (20-300 kg)
    try:
        weight = float(weight)
        if weight < 20 or weight > 300:
            errors.append("Weight must be between 20 and 300 kg")
    except ValueError:
        errors.append("Invalid weight value")
    
    # Validate blood pressure systolic (70-200 mmHg)
    try:
        bp_systolic = int(bp_systolic)
        if bp_systolic < 70 or bp_systolic > 200:
            errors.append("Systolic blood pressure must be between 70 and 200 mmHg")
    except ValueError:
        errors.append("Invalid systolic blood pressure value")
    
    # Validate blood pressure diastolic (40-130 mmHg)
    try:
        bp_diastolic = int(bp_diastolic)
        if bp_diastolic < 40 or bp_diastolic > 130:
            errors.append("Diastolic blood pressure must be between 40 and 130 mmHg")
    except ValueError:
        errors.append("Invalid diastolic blood pressure value")
    
    # Validate blood sugar (50-400 mg/dL)
    try:
        blood_sugar = float(blood_sugar)
        if blood_sugar < 50 or blood_sugar > 400:
            errors.append("Blood sugar must be between 50 and 400 mg/dL")
    except ValueError:
        errors.append("Invalid blood sugar value")
    
    # Validate date (not in future)
    try:
        date_obj = datetime.strptime(date_str, '%Y-%m-%d')
        if date_obj > datetime.now():
            errors.append("Date cannot be in the future")
    except ValueError:
        errors.append("Invalid date format")
    
    return errors

@app.route('/')
def index():
    """Home page with data entry choices"""
    return render_template('index.html')

@app.route('/manual-entry', methods=['GET', 'POST'])
def manual_entry():
    """Manual data entry form"""
    if request.method == 'POST':
        # Get form data
        date = request.form.get('date')
        weight = request.form.get('weight')
        bp_systolic = request.form.get('bp_systolic')
        bp_diastolic = request.form.get('bp_diastolic')
        blood_sugar = request.form.get('blood_sugar')
        
        # Validate data
        errors = validate_health_data(weight, bp_systolic, bp_diastolic, blood_sugar, date)
        
        if errors:
            for error in errors:
                flash(error, 'danger')
            return render_template('manual_entry.html')
        
        # Save to database
        try:
            add_health_record(date, float(weight), int(bp_systolic), 
                            int(bp_diastolic), float(blood_sugar))
            flash('Health record added successfully!', 'success')
            return redirect(url_for('dashboard'))
        except Exception as e:
            flash(f'Error saving record: {str(e)}', 'danger')
            return render_template('manual_entry.html')
    
    return render_template('manual_entry.html')

@app.route('/file-upload', methods=['GET', 'POST'])
def file_upload():
    """File upload interface for CSV/Excel"""
    if request.method == 'POST':
        # Check if file was uploaded
        if 'file' not in request.files:
            flash('No file selected', 'danger')
            return redirect(request.url)
        
        file = request.files['file']
        
        if file.filename == '':
            flash('No file selected', 'danger')
            return redirect(request.url)
        
        # Check file extension
        allowed_extensions = {'.csv', '.xlsx', '.xls'}
        file_ext = os.path.splitext(file.filename)[1].lower()
        
        if file_ext not in allowed_extensions:
            flash('Invalid file type. Please upload CSV or Excel file', 'danger')
            return redirect(request.url)
        
        try:
            # Read file based on extension
            if file_ext == '.csv':
                df = pd.read_csv(file)
            else:
                df = pd.read_excel(file)
            
            # Validate required columns
            required_columns = ['Date', 'Weight', 'Blood_Pressure', 'Blood_Sugar']
            if not all(col in df.columns for col in required_columns):
                flash(f'File must contain columns: {", ".join(required_columns)}', 'danger')
                return redirect(request.url)
            
            # Process each row
            records_added = 0
            errors = []
            
            for index, row in df.iterrows():
                try:
                    # Parse blood pressure (format: "120/80")
                    bp_parts = str(row['Blood_Pressure']).split('/')
                    if len(bp_parts) != 2:
                        errors.append(f"Row {index + 1}: Invalid blood pressure format")
                        continue
                    
                    bp_systolic = int(bp_parts[0].strip())
                    bp_diastolic = int(bp_parts[1].strip())
                    
                    # Convert date to string format
                    date_str = pd.to_datetime(row['Date']).strftime('%Y-%m-%d')
                    
                    # Validate data
                    validation_errors = validate_health_data(
                        row['Weight'], bp_systolic, bp_diastolic, 
                        row['Blood_Sugar'], date_str
                    )
                    
                    if validation_errors:
                        errors.append(f"Row {index + 1}: {', '.join(validation_errors)}")
                        continue
                    
                    # Add to database
                    add_health_record(date_str, float(row['Weight']), 
                                    bp_systolic, bp_diastolic, 
                                    float(row['Blood_Sugar']))
                    records_added += 1
                    
                except Exception as e:
                    errors.append(f"Row {index + 1}: {str(e)}")
            
            # Show results
            if records_added > 0:
                flash(f'Successfully imported {records_added} records!', 'success')
            
            if errors:
                flash(f'Errors encountered: {len(errors)} rows skipped', 'warning')
                for error in errors[:5]:  # Show first 5 errors
                    flash(error, 'warning')
            
            return redirect(url_for('dashboard'))
            
        except Exception as e:
            flash(f'Error processing file: {str(e)}', 'danger')
            return redirect(request.url)
    
    return render_template('file_upload.html')

@app.route('/dashboard')
def dashboard():
    """Display health records and charts"""
    records = get_all_records()
    return render_template('dashboard.html', records=records)

@app.route('/api/health-data')
def api_health_data():
    """API endpoint to get health data for charts"""
    records = get_records_for_charts()
    
    data = {
        'dates': [],
        'weights': [],
        'bp_systolic': [],
        'bp_diastolic': [],
        'blood_sugar': []
    }
    
    for record in records:
        data['dates'].append(record['date'])
        data['weights'].append(record['weight'])
        data['bp_systolic'].append(record['blood_pressure_systolic'])
        data['bp_diastolic'].append(record['blood_pressure_diastolic'])
        data['blood_sugar'].append(record['blood_sugar'])
    
    return jsonify(data)

@app.route('/delete/<int:record_id>', methods=['POST'])
def delete_record(record_id):
    """Delete a health record"""
    try:
        delete_health_record(record_id)
        flash('Health record deleted successfully!', 'success')
    except Exception as e:
        flash(f'Error deleting record: {str(e)}', 'danger')
    
    return redirect(url_for('dashboard'))

@app.route('/deleteAll')
def delete_all_record():
    """Delete a health record"""
    try:
        delete_all_health_record()
        flash('Health records deleted successfully!', 'success')
    except Exception as e:
        flash(f'Error deleting record: {str(e)}', 'danger')
    
    return redirect(url_for('dashboard'))



if __name__ == '__main__':
    app.run(debug=True, port=5000)
