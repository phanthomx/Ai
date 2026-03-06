from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Float
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
import requests

from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity, get_jwt
app = Flask(__name__)
app.config['JWT_SECRET_KEY'] = 'ivf-secret-key-change-in-production-2026'
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=2)

# 🔒 SECURE CORS
CORS(app, resources={r"/api/*": {"origins": "http://localhost:5173"}})

# Initialize JWT
jwt = JWTManager(app)

# --- Database Setup ---
Base = declarative_base()
engine = create_engine('sqlite:///prescriptions.db', echo=False)
Session = sessionmaker(bind=engine)

# --- Models ---
class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True)
    username = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, default='doctor')  # 'doctor' or 'receptionist'

class Prescription(Base):
    __tablename__ = 'prescriptions'
    id = Column(Integer, primary_key=True)
    patient_name = Column(String) 
    doctor_username = Column(String)
    raw_text = Column(Text)
    final_text = Column(Text)
    status = Column(String, default='approved')
    created_at = Column(DateTime, default=datetime.utcnow)

class Invoice(Base):
    __tablename__ = 'invoices'
    id = Column(Integer, primary_key=True)
    invoice_number = Column(String, unique=True, nullable=False)
    patient_name = Column(String, nullable=False)
    patient_id = Column(String)
    patient_age = Column(String)
    patient_gender = Column(String)
    doctor_name = Column(String)
    treatment_cycle = Column(String)
    items = Column(Text)
    subtotal = Column(Float)
    gst = Column(Float)
    total = Column(Float)
    amount_paid = Column(Float)
    balance = Column(Float)
    payment_mode = Column(String)
    notes = Column(Text)
    created_by = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # ✅ ADD THIS LINE:
    status = Column(String, default='active')  # 'active' or 'deleted'

Base.metadata.create_all(engine)

# --- AI Configuration ---
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "llama3.2"

def get_ai_suggestion(raw_text):
    system_prompt = f"""
    You are a medical scribe for an IVF clinic.
    TASK: Format and correct grammar of the prescription draft below.
    
    CRITICAL RULES:
    1. DO NOT change drug names, dosages, or frequencies unless clearly misspelled.
    2. If a dosage looks unsafe, add [VERIFY] next to it.
    3. Output ONLY the corrected text. No introductions.
    4. Maintain professional medical formatting.

    DRAFT:
    {raw_text}
    """

    payload = {
        "model": MODEL_NAME,
        "prompt": system_prompt,
        "stream": False,
        "options": {"temperature": 0.1, "num_predict": 600}
    }

    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=60)
        response.raise_for_status()
        return response.json().get('response', '')
    except Exception as e:
        return f"Error connecting to AI: {str(e)}"

# --- Helper Functions ---
def generate_invoice_number():
    """Generate unique invoice number like IVF-2026-001"""
    session = Session()
    last_invoice = session.query(Invoice).order_by(Invoice.id.desc()).first()
    session.close()
    
    year = datetime.now().year
    if last_invoice:
        next_num = int(last_invoice.invoice_number.split('-')[-1]) + 1
    else:
        next_num = 1
    
    return f"IVF-{year}-{next_num:03d}"

# --- Routes ---

@app.route('/api/login', methods=['POST'])
def login():
    session = Session()
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    user = session.query(User).filter_by(username=username).first()
    session.close()
    
    if user and check_password_hash(user.password_hash, password):
        access_token = create_access_token(identity=username, additional_claims={'role': user.role})
        return jsonify({
            "access_token": access_token, 
            "username": username,
            "role": user.role
        }), 200
    
    return jsonify({"error": "Invalid username or password"}), 401

@app.route('/api/process', methods=['POST'])
@jwt_required()
def process_prescription():
    current_user = get_jwt_identity()
    data = request.json
    raw_text = data.get('text')
    
    if not raw_text:
        return jsonify({"error": "No text provided"}), 400
        
    ai_suggestion = get_ai_suggestion(raw_text)
    
    return jsonify({
        "original": raw_text,
        "suggested": ai_suggestion
    })

@app.route('/api/save', methods=['POST'])
@jwt_required()
def save_prescription():
    current_user = get_jwt_identity()
    session = Session()
    data = request.json
    
    new_rx = Prescription(
        patient_name=data.get('patient_name', 'Unknown'),
        doctor_username=current_user,
        raw_text=data.get('original'),
        final_text=data.get('final'),
        status='approved'
    )
    
    session.add(new_rx)
    session.commit()
    session.close()
    
    return jsonify({"message": "Prescription saved successfully", "id": new_rx.id}), 201

# --- Invoice Routes (Receptionist) ---

@app.route('/api/invoice/create', methods=['POST'])
@jwt_required()
def create_invoice():
    current_user = get_jwt_identity()
    session = Session()
    data = request.json
    
    invoice_number = generate_invoice_number()
    
    new_invoice = Invoice(
        invoice_number=invoice_number,
        patient_name=data.get('patient_name'),
        patient_id=data.get('patient_id'),
        patient_age=data.get('patient_age'),
        patient_gender=data.get('patient_gender'),
        doctor_name=data.get('doctor_name'),
        treatment_cycle=data.get('treatment_cycle'),
        items=data.get('items'),  # JSON string
        subtotal=data.get('subtotal'),
        gst=data.get('gst'),
        total=data.get('total'),
        amount_paid=data.get('amount_paid'),
        balance=data.get('balance'),
        payment_mode=data.get('payment_mode'),
        notes=data.get('notes'),
        created_by=current_user
    )
    
    # ✅ NEW CODE (fixed)
    session.add(new_invoice)
    session.commit()

    # 🔧 FIX: Get the ID BEFORE closing the session
    invoice_id = new_invoice.id
    session.close()

    return jsonify({
        "message": "Invoice created successfully",
        "invoice_number": invoice_number,
        "id": invoice_id  # ✅ Use the stored ID
    }), 201

@app.route('/api/invoice/list', methods=['GET'])
@jwt_required()
def list_invoices():
    session = Session()
    invoices = session.query(Invoice).order_by(Invoice.created_at.desc()).limit(50).all()
    session.close()
    
    return jsonify([{
        'id': inv.id,
        'invoice_number': inv.invoice_number,
        'patient_name': inv.patient_name,
        'total': inv.total,
        'balance': inv.balance,
        'created_at': inv.created_at.strftime('%Y-%m-%d %H:%M'),
        'created_by': inv.created_by
    } for inv in invoices]), 200

@app.route('/api/invoice/<int:invoice_id>', methods=['GET'])
@jwt_required()
def get_invoice(invoice_id):
    session = Session()
    invoice = session.query(Invoice).filter_by(id=invoice_id).first()
    session.close()
    
    if not invoice:
        return jsonify({"error": "Invoice not found"}), 404
    
    return jsonify({
        'invoice_number': invoice.invoice_number,
        'patient_name': invoice.patient_name,
        'patient_id': invoice.patient_id,
        'patient_age': invoice.patient_age,
        'patient_gender': invoice.patient_gender,
        'doctor_name': invoice.doctor_name,
        'treatment_cycle': invoice.treatment_cycle,
        'items': invoice.items,
        'subtotal': invoice.subtotal,
        'gst': invoice.gst,
        'total': invoice.total,
        'amount_paid': invoice.amount_paid,
        'balance': invoice.balance,
        'payment_mode': invoice.payment_mode,
        'notes': invoice.notes,
        'created_at': invoice.created_at.strftime('%Y-%m-%d %H:%M'),
        'created_by': invoice.created_by
    }), 200

# --- Clinic Info Endpoint ---
@app.route('/api/clinic-info', methods=['GET'])
def get_clinic_info():
    return jsonify({
        "clinic_name": "Sunrise IVF Centre",
        "address": "12, Medical Plaza, Mumbai – 400001",
        "phone": "+91-9876543210",
        "email": "info@sunriseivf.com",
        "gstin": "27ABCDE1234F1Z5"
    }), 200
# =============================
# ACCOUNTANT HUB ENDPOINTS
# =============================
# =============================
# ACCOUNTANT HUB ENDPOINTS
# =============================
# =============================
# ACCOUNTANT HUB ENDPOINTS
# =============================

@app.route('/api/accountant/billing-queue', methods=['GET'])
@jwt_required()
def get_billing_queue():
    """Return anonymized billing queue - NO PHI"""
    claims = get_jwt()
    
    # 🔒 Only accountants can access
    if claims.get('role') != 'accountant':
        return jsonify({"error": "Access denied"}), 403
    
    session = Session()
    
    # Get invoices - filter out deleted ones
    invoices = session.query(Invoice).filter(
        Invoice.status != 'deleted'
    ).order_by(Invoice.created_at.desc()).limit(100).all()
    
    queue = []
    for inv in invoices:
        # 🔒 Mask patient name - show only ID fragment
        masked_patient = f"PAT-***-{inv.patient_id[-4:] if inv.patient_id else 'XXXX'}"
        
        queue.append({
            'id': inv.id,
            'invoice_number': inv.invoice_number,
            'patient_ref': masked_patient,
            'service_code': inv.treatment_cycle or 'GEN-001',
            'total': inv.total,
            'amount_paid': inv.amount_paid,
            'balance': inv.balance,
            'payment_status': 'Paid' if inv.balance <= 0 else 'Pending',
            'created_at': inv.created_at.strftime('%Y-%m-%d %H:%M'),
            'created_by': inv.created_by
        })
    
    session.close()
    return jsonify(queue), 200


@app.route('/api/accountant/export/daily', methods=['GET'])
@jwt_required()
def export_daily_report():
    """Export financial report - NO PHI, CSV format"""
    claims = get_jwt()
    if claims.get('role') != 'accountant':
        return jsonify({"error": "Access denied"}), 403
    
    session = Session()
    
    # Get today's financial data ONLY
    today = datetime.now().date()
    invoices = session.query(Invoice).filter(
        Invoice.created_at >= datetime.combine(today, datetime.min.time())
    ).all()
    
    # 🔒 Aggregate financial data - no patient identifiers
    report = {
        'date': today.isoformat(),
        'total_invoices': len(invoices),
        'total_revenue': sum(inv.total for inv in invoices),
        'total_paid': sum(inv.amount_paid for inv in invoices),
        'total_pending': sum(inv.balance for inv in invoices if inv.balance > 0),
        'payment_methods': {},
        'transactions': [
            {
                'txn_id': f"TXN-{inv.id}",
                'invoice_ref': inv.invoice_number,
                'amount': inv.total,
                'paid': inv.amount_paid,
                'method': inv.payment_mode or 'Unspecified',
                'timestamp': inv.created_at.isoformat()
            }
            for inv in invoices
        ]
    }
    
    session.close()
    
    # Return as CSV
    from io import StringIO
    import csv
    
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(['Transaction ID', 'Invoice Ref', 'Amount (₹)', 'Paid (₹)', 'Method', 'Timestamp'])
    for txn in report['transactions']:
        writer.writerow([txn['txn_id'], txn['invoice_ref'], txn['amount'], txn['paid'], txn['method'], txn['timestamp']])
    
    return output.getvalue(), 200, {
        'Content-Type': 'text/csv',
        'Content-Disposition': f'attachment; filename=daily_report_{today}.csv'
    }


@app.route('/api/accountant/analytics/revenue', methods=['GET'])
@jwt_required()
def get_revenue_analytics():
    """Aggregated revenue analytics - NO patient linkage"""
    claims = get_jwt()
    if claims.get('role') != 'accountant':
        return jsonify({"error": "Access denied"}), 403
    
    session = Session()
    
    from sqlalchemy import func, extract
    
    # Daily revenue (last 30 days)
    daily_data = session.query(
        func.date(Invoice.created_at).label('date'),
        func.sum(Invoice.total).label('revenue')
    ).filter(
        Invoice.created_at >= datetime.now() - timedelta(days=30)
    ).group_by(func.date(Invoice.created_at)).all()
    
    # Weekly aggregation
    weekly_data = session.query(
        extract('year', Invoice.created_at).label('year'),
        extract('week', Invoice.created_at).label('week'),
        func.sum(Invoice.total).label('revenue')
    ).filter(
        Invoice.created_at >= datetime.now() - timedelta(weeks=12)
    ).group_by('year', 'week').all()
    
    session.close()
    
    return jsonify({
        'daily': [
            {'date': str(row.date), 'revenue': float(row.revenue)} 
            for row in daily_data
        ],
        'weekly': [
            {'week': f"{int(row.year)}-W{int(row.week)}", 'revenue': float(row.revenue)}
            for row in weekly_data
        ],
        'summary': {
            'last_30_days': sum(row.revenue for row in daily_data),
            'avg_daily': sum(row.revenue for row in daily_data) / max(len(daily_data), 1)
        }
    }), 200


if __name__ == '__main__':
    # Debug: Print all registered routes
    print("\n📋 Registered Routes:")
    for rule in app.url_map.iter_rules():
        if 'accountant' in rule.rule:
            print(f"  ✅ {rule.rule}")
    print()
    
    print("🚀 Secure Flask Server Starting on http://localhost:5000")
    app.run(debug=True, port=5000)