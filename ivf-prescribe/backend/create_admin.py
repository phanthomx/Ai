from app import app, User, Invoice, Base, engine, Session
from werkzeug.security import generate_password_hash
from datetime import datetime, timedelta
import json

def generate_sample_invoice_number(index):
    """Generate invoice numbers like IVF-2026-001, IVF-2026-002, etc."""
    year = datetime.now().year
    return f"IVF-{year}-{index:03d}"

def create_users_and_sample_data():
    with app.app_context():
        Base.metadata.create_all(engine)
        session = Session()
        
        # =============================
        # CREATE USERS
        # =============================
        users = [
            ('doctor', 'password123', 'doctor'),
            ('receptionist', 'password123', 'receptionist'),
            ('accountant', 'accountant', 'accountant')
        ]
        
        for username, password, role in users:
            if not session.query(User).filter_by(username=username).first():
                hashed_pw = generate_password_hash(password)
                new_user = User(username=username, password_hash=hashed_pw, role=role)
                session.add(new_user)
                print(f"✅ {role.capitalize()} user created! Username: {username} | Password: {password}")
            else:
                print(f"⚠️ {role.capitalize()} user already exists.")
        
        # =============================
        # ADD SAMPLE INVOICES (for testing Accountant Hub)
        # =============================
        sample_invoices = [
            {
                'patient_name': 'Mrs. Neha Sharma',
                'patient_id': 'IVF-P1023',
                'patient_age': '34',
                'patient_gender': 'Female',
                'doctor_name': 'Dr. Meera Patel',
                'treatment_cycle': 'IVF-M1',
                'items': json.dumps([
                    {'description': 'Initial Consultation', 'qty': 1, 'rate': 1500, 'amount': 1500},
                    {'description': 'Hormonal Blood Tests', 'qty': 1, 'rate': 4500, 'amount': 4500},
                    {'description': 'Ultrasound Monitoring', 'qty': 3, 'rate': 1200, 'amount': 3600},
                    {'description': 'Ovarian Stimulation Medicines', 'qty': 1, 'rate': 18000, 'amount': 18000}
                ]),
                'subtotal': 27600,
                'gst': 1380,
                'total': 28980,
                'amount_paid': 28980,
                'balance': 0,
                'payment_mode': 'UPI',
                'notes': 'Cycle 1 - Medication phase completed',
                'created_by': 'receptionist',
                'created_at': datetime.now() ,
                'status': 'active'
            },
            {
                'patient_name': 'Mrs. Priya Desai',
                'patient_id': 'IVF-P1045',
                'patient_age': '31',
                'patient_gender': 'Female',
                'doctor_name': 'Dr. Meera Patel',
                'treatment_cycle': 'IVF-M2',
                'items': json.dumps([
                    {'description': 'Egg Retrieval Procedure', 'qty': 1, 'rate': 35000, 'amount': 35000},
                    {'description': 'IVF Lab Fertilization', 'qty': 1, 'rate': 42000, 'amount': 42000},
                    {'description': 'Embryo Transfer', 'qty': 1, 'rate': 15000, 'amount': 15000},
                    {'description': 'Progesterone Support', 'qty': 1, 'rate': 3500, 'amount': 3500}
                ]),
                'subtotal': 95500,
                'gst': 4775,
                'total': 100275,
                'amount_paid': 50000,
                'balance': 50275,
                'payment_mode': 'Bank Transfer',
                'notes': 'Cycle 2 - Embryo transfer scheduled for next week',
                'created_by': 'receptionist',
                'created_at': datetime.now(),
                'status': 'active'
            },
            {
                'patient_name': 'Mrs. Anjali Reddy',
                'patient_id': 'IVF-P1067',
                'patient_age': '36',
                'patient_gender': 'Female',
                'doctor_name': 'Dr. Meera Patel',
                'treatment_cycle': 'IVF-M1',
                'items': json.dumps([
                    {'description': 'Initial Consultation', 'qty': 1, 'rate': 1500, 'amount': 1500},
                    {'description': 'AMH Test + Semen Analysis', 'qty': 1, 'rate': 6000, 'amount': 6000},
                    {'description': 'Cryopreservation (Annual)', 'qty': 1, 'rate': 8000, 'amount': 8000}
                ]),
                'subtotal': 15500,
                'gst': 775,
                'total': 16275,
                'amount_paid': 16275,
                'balance': 0,
                'payment_mode': 'Card',
                'notes': 'Pre-IVF workup completed',
                'created_by': 'receptionist',
                'created_at': datetime.now() ,
                'status': 'active'
            },
            {
                'patient_name': 'Mrs. Kavya Nair',
                'patient_id': 'IVF-P1089',
                'patient_age': '29',
                'patient_gender': 'Female',
                'doctor_name': 'Dr. Meera Patel',
                'treatment_cycle': 'FET-Cycle',
                'items': json.dumps([
                    {'description': 'Frozen Embryo Transfer', 'qty': 1, 'rate': 25000, 'amount': 25000},
                    {'description': 'Endometrial Prep Medicines', 'qty': 1, 'rate': 4500, 'amount': 4500},
                    {'description': 'Beta hCG Test', 'qty': 1, 'rate': 800, 'amount': 800}
                ]),
                'subtotal': 30300,
                'gst': 1515,
                'total': 31815,
                'amount_paid': 10000,
                'balance': 21815,
                'payment_mode': 'Cash',
                'notes': 'FET cycle - awaiting pregnancy test results',
                'created_by': 'receptionist',
                'created_at': datetime.now() ,
                'status': 'active'
            },
            {
                'patient_name': 'Mrs. Sneha Kapoor',
                'patient_id': 'IVF-P1102',
                'patient_age': '33',
                'patient_gender': 'Female',
                'doctor_name': 'Dr. Meera Patel',
                'treatment_cycle': 'IVF-M1',
                'items': json.dumps([
                    {'description': 'ICSI Procedure', 'qty': 1, 'rate': 55000, 'amount': 55000},
                    {'description': 'Embryo Glue Add-on', 'qty': 1, 'rate': 5000, 'amount': 5000},
                    {'description': 'Embryo Transfer', 'qty': 1, 'rate': 15000, 'amount': 15000}
                ]),
                'subtotal': 75000,
                'gst': 3750,
                'total': 78750,
                'amount_paid': 78750,
                'balance': 0,
                'payment_mode': 'Insurance',
                'notes': 'ICSI cycle - insurance claim processed',
                'created_by': 'receptionist',
                'created_at': datetime.now() ,
                'status': 'active'
            }
        ]
        
        # Add sample invoices with generated invoice numbers
        for idx, inv_data in enumerate(sample_invoices, start=1):
            # Check if invoice with same patient_id already exists
            existing = session.query(Invoice).filter_by(patient_id=inv_data['patient_id']).first()
            if not existing:
                # ✅ FIX: Generate invoice number
                inv_data['invoice_number'] = generate_sample_invoice_number(idx)
                
                new_inv = Invoice(**inv_data)
                session.add(new_inv)
                print(f"📄 Sample invoice created: {inv_data['invoice_number']} | {inv_data['patient_id']} - ₹{inv_data['total']:,}")
        
        session.commit()
        session.close()
        
        print("\n✅ Setup complete! Sample data ready for testing.")
        print("\n🔐 Login Credentials:")
        print("   Doctor:       doctor / password123")
        print("   Receptionist: receptionist / password123")
        print("   Accountant:   accountant / accountant")
        print("\n🧪 Test the Accountant Hub:")
        print("   1. Login as 'accountant'")
        print("   2. View Billing Queue (masked patient IDs)")
        print("   3. Click 'Download CSV' in Export Center")
        print("   4. Check Analytics tab for revenue charts")

if __name__ == '__main__':
    create_users_and_sample_data()