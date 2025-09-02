import PyPDF2
import os
from datetime import datetime, timedelta

# Path to the medical bills directory
BILLS_PATH = r"C:\Users\adilk\Desktop\Dental agent"

def read_pdf_content(file_path: str) -> str:
    """Read content from a PDF file"""
    try:
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            content = ""
            for page in pdf_reader.pages:
                content += page.extract_text()
            return content
    except Exception as e:
        return f"Error reading PDF: {str(e)}"

def parse_bill_content(content: str, filename: str) -> dict:
    """Parse PDF content to extract bill information"""
    try:
        # Initialize bill info
        bill_info = {
            "filename": filename,
            "raw_content": content
        }
        
        lines = content.split('\n')
        
        for line in lines:
            line = line.strip()
            
            # Extract name
            if line.startswith("Name:"):
                bill_info["name"] = line.replace("Name:", "").strip()
            
            # Extract email
            elif line.startswith("Email:"):
                bill_info["email"] = line.replace("Email:", "").strip()
            
            # Extract phone
            elif line.startswith("Phone:"):
                bill_info["phone"] = line.replace("Phone:", "").strip()
            
            # Extract description
            elif line.startswith("Description:"):
                bill_info["description"] = line.replace("Description:", "").strip()
            
            # Extract total amount
            elif line.startswith("Total Amount:"):
                amount_str = line.replace("Total Amount:", "").strip().replace("$", "").replace(",", "")
                try:
                    bill_info["total_amount"] = float(amount_str)
                except:
                    bill_info["total_amount"] = 0.0
            
            # Extract due date
            elif line.startswith("Due Date:"):
                bill_info["due_date"] = line.replace("Due Date:", "").strip()
        
        # Set initial status
        if "due_date" in bill_info:
            try:
                due_date = datetime.strptime(bill_info["due_date"], "%Y-%m-%d")
                current_date = datetime.now()
                bill_info["status"] = "overdue" if current_date > due_date else "pending"
            except:
                bill_info["status"] = "pending"
        
        return bill_info if "name" in bill_info else None
        
    except Exception as e:
        print(f"Error parsing {filename}: {str(e)}")
        return None

def load_medical_bills() -> dict:
    """Load medical bills from PDF files in the directory"""
    bills = {}
    
    # List of PDF files to check
    pdf_files = ["medical_bill_1.pdf", "medical_bill_2.pdf", "medical_bill_3.pdf"]
    
    for pdf_file in pdf_files:
        file_path = os.path.join(BILLS_PATH, pdf_file)
        if os.path.exists(file_path):
            content = read_pdf_content(file_path)
            print(f"\n=== {pdf_file} ===")
            print(f"Raw content: {repr(content)}")
            
            # Parse the PDF content to extract bill information
            bill_info = parse_bill_content(content, pdf_file)
            print(f"Parsed info: {bill_info}")
            
            if bill_info:
                # Use name as key (lowercase for case-insensitive lookup)
                bills[bill_info["name"].lower()] = bill_info
    
    return bills

if __name__ == "__main__":
    print("Testing bill loading...")
    bills = load_medical_bills()
    print(f"\n=== FINAL BILLS DICT ===")
    for key, value in bills.items():
        print(f"Key: '{key}' -> {value}")
