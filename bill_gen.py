from fpdf import FPDF
from datetime import datetime, timedelta

# Sample patient data
patients = [
    {
        "name": "Alice Johnson",
        "email": "alice.johnson@example.com",
        "phone": "+1-555-1234",
        "total_amount": 1250.75,
        "description": "General check-up, blood test, X-ray",
        "due_date": datetime.now() + timedelta(days=10)
    },
    {
        "name": "Bob Smith",
        "email": "bob.smith@example.com",
        "phone": "+1-555-5678",
        "total_amount": 2300.00,
        "description": "Surgery, post-op care, medication",
        "due_date": datetime.now() + timedelta(days=5)
    },
    {
        "name": "Carol Lee",
        "email": "carol.lee@example.com",
        "phone": "+1-555-9012",
        "total_amount": 980.50,
        "description": "Emergency room visit, scans, treatment",
        "due_date": datetime.now() - timedelta(days=2)
    }
]

# Function to create a PDF for a patient
def create_medical_bill_pdf(patient, filename):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)

    pdf.cell(200, 10, txt="Medical Bill", ln=True, align="C")
    pdf.ln(10)

    pdf.cell(200, 10, txt=f"Name: {patient['name']}", ln=True)
    pdf.cell(200, 10, txt=f"Email: {patient['email']}", ln=True)
    pdf.cell(200, 10, txt=f"Phone: {patient['phone']}", ln=True)
    pdf.cell(200, 10, txt=f"Description: {patient['description']}", ln=True)
    pdf.cell(200, 10, txt=f"Total Amount: ${patient['total_amount']:.2f}", ln=True)
    pdf.cell(200, 10, txt=f"Due Date: {patient['due_date'].strftime('%Y-%m-%d')}", ln=True)

    pdf.output(filename)

# Create PDFs for each patient
for i, patient in enumerate(patients):
    create_medical_bill_pdf(patient, f"medical_bill_{i+1}.pdf")

# Create overview PDF
overview_pdf = FPDF()
overview_pdf.add_page()
overview_pdf.set_font("Arial", size=12)
overview_pdf.cell(200, 10, txt="Medical Bill Overview", ln=True, align="C")
overview_pdf.ln(10)

for patient in patients:
    overview_pdf.cell(200, 10, txt=f"{patient['name']} - Due Date: {patient['due_date'].strftime('%Y-%m-%d')}", ln=True)

overview_pdf.output("medical_bill_overview.pdf")
