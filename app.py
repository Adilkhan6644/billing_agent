from dotenv import load_dotenv
from livekit import agents
from livekit.agents import AgentSession, Agent, RoomInputOptions, function_tool, RunContext
from livekit.plugins import deepgram, silero, groq
from datetime import datetime, timedelta
import PyPDF2
import os
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

load_dotenv()
BILLS_PATH = r"C:\Users\adilk\Desktop\Dental agent"

def read_pdf_content(file_path: str) -> str:
    try:
        reader = PyPDF2.PdfReader(file_path)
        return "".join(page.extract_text() or "" for page in reader.pages)
    except Exception as e:
        return f"Error reading PDF: {e}"

def parse_bill(content: str, filename: str) -> dict:
    bill = {"filename": filename}
    for line in content.splitlines():
        line = line.strip()
        if line.startswith("Name:"):
            bill["name"] = line.split(":",1)[1].strip()
        elif line.startswith("Description:"):
            bill["description"] = line.split(":",1)[1].strip()
        elif line.startswith("Total Amount:"):
            amt = line.split(":",1)[1].strip().replace("$", "").replace(",", "")
            bill["total_amount"] = float(amt) if amt else 0.0
        elif line.startswith("Due Date:"):
            bill["due_date"] = line.split(":",1)[1].strip()
        elif line.startswith("Email:"):
            bill["Email"] = line.split(":",1)[1].strip()
    if "due_date" in bill:
        try:
            dd = datetime.strptime(bill["due_date"], "%Y-%m-%d")
            bill["status"] = "overdue" if datetime.now() > dd else "pending"
        except:
            bill["status"] = "pending"
    return bill if "name" in bill else None

def load_medical_bills() -> dict:
    bills = {}
    for fname in ["Alice_Johnson_Bill.pdf", "John_Doe_Bill.pdf", "Sarah_Smith_Bill.pdf"]:
        path = os.path.join(BILLS_PATH, fname)
        if os.path.exists(path):
            content = read_pdf_content(path)
            bi = parse_bill(content, fname)
            if bi:
                bills[bi["name"].lower()] = bi
    return bills

def log_bill_update(bill: dict, old_due: str):
    log_file = os.path.join(BILLS_PATH, "bill_updates_log.txt")
    entry = (
        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] "
        f"{bill['name']}: due {old_due} -> {bill['due_date']}\n"
    )
    try:
        with open(log_file, "a") as f:
            f.write(entry)
    except Exception as e:
        print(f"Error logging: {e}")

def save_bill_pdf(bill: dict):
    """Helper: save bill details as a new PDF file with updated due date"""
    filename = f"{bill['name'].replace(' ', '_')}_UpdatedBill.pdf"
    path = os.path.join(BILLS_PATH, filename)

    c = canvas.Canvas(path, pagesize=letter)
    width, height = letter
    c.setFont("Helvetica-Bold", 16)
    c.drawString(100, height - 100, f"Billing Statement for {bill['name']}")
    c.setFont("Helvetica", 12)
    c.drawString(100, height - 140, f"Name: {bill['name']}")
    c.drawString(100, height - 160, f"Description: {bill.get('description','N/A')}")
    c.drawString(100, height - 180, f"Total Amount: ${bill.get('total_amount', 0.0):.2f}")
    c.drawString(100, height - 200, f"Due Date: {bill['due_date']}")
    c.drawString(100, height -240, f"email: {bill.get('Email','N/A')}")
    c.drawString(100, height - 260, "Thank you for your payment.")
    c.showPage()
    c.save()

    return path

MEDICAL_BILLS = load_medical_bills()
print("Loaded bills:")
for b in MEDICAL_BILLS.values():
    print(f"- {b['name']}: Due {b['due_date']}")

class BillingAgent(Agent):
    def __init__(self):
        super().__init__(instructions="You're a billing assistant. Ask for the name, then use tools to check/extend bills. Dont rupite ** or star star while reading the bills.")
    
    @function_tool()
    async def check_user_bill(self, context: RunContext, user_name: str) -> str:
        key = user_name.lower().strip()
        bill = next((b for k, b in MEDICAL_BILLS.items() if key in k or k in key), None)
        if not bill:
            names = ", ".join(b["name"] for b in MEDICAL_BILLS.values())
            return f"No bill found for '{user_name}'. You can check: {names}."
        due_dt = datetime.strptime(bill["due_date"], "%Y-%m-%d")
        now = datetime.now()
        if now > due_dt:
            old = bill["due_date"]
            new = (now + timedelta(days=30)).strftime("%Y-%m-%d")
            bill["due_date"] = new
            log_bill_update(bill, old)
            save_bill_pdf(bill)  # generate updated PDF right after extension
            return f"{bill['name']}'s bill was overdue. Extended to {new}. A new PDF has been generated."
        days_left = (due_dt - now).days
        return f"{bill['name']} has {days_left} day(s) until due."

    @function_tool()
    async def generate_bill_pdf(self, context: RunContext, user_name: str) -> str:
        """Generate a new PDF bill for the user with current data."""
        key = user_name.lower().strip()
        bill = next((b for k, b in MEDICAL_BILLS.items() if key in k or k in key), None)
        if not bill:
            return f"No bill found for '{user_name}'."
        path = save_bill_pdf(bill)
        return f"New bill PDF generated at: {path}"

async def entrypoint(ctx: agents.JobContext):\
    
    session = AgentSession(
        stt=deepgram.STT(model="nova-2", language="multi"),
        llm=groq.LLM(model="moonshotai/kimi-k2-instruct"),
        tts=deepgram.TTS(model="aura-asteria-en"),
        vad=silero.VAD.load(),
    )
    agent = BillingAgent()
    await session.start(room=ctx.room, agent=agent, room_input_options=RoomInputOptions())
    await session.generate_reply(instructions="Hello! May I have your full name?")

if __name__ == "__main__":
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))