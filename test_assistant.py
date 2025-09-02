from agent import Assistant, load_medical_bills
import os

# Test the bill loading and checking functionality
def test_assistant():
    print("Testing Assistant functionality...")
    
    # Test bill loading
    bills = load_medical_bills()
    print(f"Loaded {len(bills)} bills:")
    for name, bill in bills.items():
        print(f"  - {name}: {bill['name']} (Status: {bill['status']})")
    
    # Test assistant creation
    assistant = Assistant()
    print(f"\nAssistant created with {len(assistant.get_bills())} bills")
    
    # Test name checking
    test_names = ["Alice Johnson", "alice", "Bob Smith", "bob", "Carol Lee", "carol", "John Doe"]
    
    for name in test_names:
        print(f"\nTesting name: '{name}'")
        result = assistant.check_user_bill(name)
        print(f"Result: {result}")
    
    # Check for created files
    print("\n" + "="*50)
    print("CHECKING FOR CREATED FILES:")
    print("="*50)
    
    bills_path = r"C:\Users\adilk\Desktop\Dental agent"
    
    # Check for log file
    log_file = os.path.join(bills_path, "bill_updates_log.txt")
    if os.path.exists(log_file):
        print(f"✓ Update log file exists: {log_file}")
        print("Content:")
        with open(log_file, 'r', encoding='utf-8') as f:
            print(f.read())
    else:
        print("✗ No update log file found")
    
    # Check for updated bill files
    for filename in os.listdir(bills_path):
        if filename.endswith("_updated_bill.txt"):
            print(f"\n✓ Found updated bill file: {filename}")
            file_path = os.path.join(bills_path, filename)
            print("Content:")
            with open(file_path, 'r', encoding='utf-8') as f:
                print(f.read())

if __name__ == "__main__":
    test_assistant()
