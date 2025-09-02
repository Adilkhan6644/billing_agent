from agent import Assistant
import os
from datetime import datetime

def demonstrate_automatic_bill_creation():
    print("🔄 DEMONSTRATING AUTOMATIC BILL CREATION")
    print("=" * 50)
    
    # Clean up any existing updated files to show fresh creation
    bills_path = r"C:\Users\adilk\Desktop\Dental agent"
    for filename in os.listdir(bills_path):
        if "updated_bill" in filename:
            file_path = os.path.join(bills_path, filename)
            try:
                os.remove(file_path)
                print(f"🗑️ Removed old file: {filename}")
            except:
                pass
    
    print("\n📋 Creating Assistant...")
    assistant = Assistant()
    
    print("\n🔍 Checking Carol Lee's bill (she has an overdue bill)...")
    print("This should automatically:")
    print("  1. Detect her bill is overdue")
    print("  2. Extend the due date by 30 days")
    print("  3. Create new updated bill files (PDF + TXT)")
    print("  4. Log the update")
    
    print("\n" + "-" * 30)
    result = assistant.check_user_bill("Carol Lee")
    print(f"Agent Response: {result}")
    print("-" * 30)
    
    print("\n📁 CHECKING AUTOMATICALLY CREATED FILES:")
    print("=" * 50)
    
    created_files = []
    for filename in os.listdir(bills_path):
        if any(pattern in filename for pattern in ["updated_bill", "bill_updates_log"]):
            file_path = os.path.join(bills_path, filename)
            file_size = os.path.getsize(file_path)
            file_time = datetime.fromtimestamp(os.path.getmtime(file_path))
            
            print(f"\n✅ CREATED: {filename}")
            print(f"   📏 Size: {file_size} bytes")
            print(f"   🕒 Created: {file_time.strftime('%Y-%m-%d %H:%M:%S')}")
            
            # Show file type
            if filename.endswith('.pdf'):
                print(f"   📄 Type: PDF Bill Document")
            elif filename.endswith('.txt') and 'updated_bill' in filename:
                print(f"   📝 Type: Text Bill Document")
            elif filename.endswith('.txt') and 'log' in filename:
                print(f"   📊 Type: Update Log")
            
            created_files.append(filename)
    
    print(f"\n🎉 SUMMARY: Created {len(created_files)} files automatically!")
    
    # Test with non-overdue patient to show it doesn't create unnecessary files
    print(f"\n🔍 Testing with Alice Johnson (not overdue)...")
    alice_result = assistant.check_user_bill("Alice Johnson")
    print(f"Agent Response: {alice_result}")
    
    # Check if any new files were created for Alice
    new_files = []
    for filename in os.listdir(bills_path):
        if "alice" in filename.lower() and "updated_bill" in filename:
            new_files.append(filename)
    
    if new_files:
        print(f"⚠️ Unexpected: Created {len(new_files)} files for Alice")
    else:
        print(f"✅ Correct: No new files created for Alice (her bill is not overdue)")

if __name__ == "__main__":
    demonstrate_automatic_bill_creation()
