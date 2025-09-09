import os
import re
import pytesseract
import logging
from PIL import Image
from datetime import datetime, timedelta
from dotenv import load_dotenv
from livekit import agents
from livekit.agents import AgentSession, Agent, RoomInputOptions, function_tool, RunContext
from livekit.plugins import deepgram, silero, groq
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

# ------------------ Logging Setup ------------------
logging.basicConfig(
    level=logging.DEBUG,  # set to INFO for less detail
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("billing_agent.log", mode="w", encoding="utf-8"),
        logging.StreamHandler()
    ]
)

# ------------------ Config ------------------
load_dotenv()
BILLS_PATH = r"C:\Users\adilk\Desktop\OCR\billing_agent"
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# ------------------ Utility: Clean Text for TTS ------------------
def clean_text_for_tts(text: str) -> str:
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)  # **bold**
    text = re.sub(r"\*(.*?)\*", r"\1", text)      # *italic*
    text = re.sub(r"_(.*?)_", r"\1", text)        # _italic_
    text = re.sub(r"#+ ", "", text)               # remove headers like #, ##
    text = re.sub(r"\[(.*?)\]\(.*?\)", r"\1", text)  # [link](url) → link
    return text.strip()

# ------------------ OCR Reader ------------------
def read_image_content(file_path: str) -> str:
    logging.debug(f"Reading image with OCR: {file_path}")
    try:
        img = Image.open(file_path)
        text = pytesseract.image_to_string(img)
        logging.debug(f"OCR result from {file_path}:\n{text[:300]}...")  # preview
        return text
    except Exception as e:
        logging.error(f"Error reading image {file_path}: {e}")
        return f"Error reading image: {e}"

# ------------------ Parser ------------------
def parse_bill(content: str, filename: str) -> dict:
    logging.debug(f"Parsing bill from {filename}")
    bill = {"filename": filename}
    for raw_line in content.splitlines():
        line = raw_line.strip()
        line_lower = line.lower()

        if "name" in line_lower:
            match = re.search(r"name[:\- ]*(.+)", line, re.IGNORECASE)
            if match:
                bill["name"] = match.group(1).strip()

        elif "description" in line_lower:
            match = re.search(r"description[:\- ]*(.+)", line, re.IGNORECASE)
            if match:
                bill["description"] = match.group(1).strip()

        elif "total" in line_lower or "amount" in line_lower:
            match = re.search(r"amount[:\- ]*\$?([\d,.]+)", line, re.IGNORECASE)
            if match:
                try:
                    bill["total_amount"] = float(match.group(1).replace(",", ""))
                except Exception:
                    bill["total_amount"] = 0.0

        elif "due" in line_lower:
            match = re.search(r"due[:\- ]*date[:\- ]*(.+)", line, re.IGNORECASE)
            if not match:
                match = re.search(r"(\d{4}-\d{2}-\d{2})", line)
            if match:
                bill["due_date"] = match.group(1).strip()

        elif "email" in line_lower:
            match = re.search(r"email[:\- ]*(.+)", line, re.IGNORECASE)
            if match:
                bill["email"] = match.group(1).strip()

        elif "phone" in line_lower:
            match = re.search(r"phone[:\- ]*(.+)", line, re.IGNORECASE)
            if match:
                bill["phone"] = match.group(1).strip()

    # status check
    if "due_date" in bill:
        try:
            dd = datetime.strptime(bill["due_date"], "%Y-%m-%d")
            bill["status"] = "overdue" if datetime.now() > dd else "pending"
        except Exception:
            bill["status"] = "pending"

    if "name" not in bill:
        logging.warning(f"Failed to parse bill from {filename}, missing name")
        return None

    logging.info(f"Parsed bill for {bill['name']}, due {bill.get('due_date','?')}, status {bill.get('status','?')}")
    return bill

# ------------------ Loader ------------------
def load_medical_bills() -> dict:
    logging.info("Loading medical bills...")
    bills = {}
    for fname in ["Alice_Johnson_Bill.png", "John_Doe_Bill.png", "Sarah_Smith_Bill.png"]:
        path = os.path.join(BILLS_PATH, fname)
        if os.path.exists(path):
            logging.debug(f"Found bill file: {fname}")
            content = read_image_content(path)
            bi = parse_bill(content, fname)
            if bi:
                bills[bi["name"].lower()] = bi
                logging.info(f"Loaded bill for {bi['name']}")
        else:
            logging.warning(f"Bill file not found: {fname}")
    logging.info(f"Total bills loaded: {len(bills)}")
    return bills

# ------------------ Logger for Updates ------------------
def log_bill_update(bill: dict, old_due: str):
    log_file = os.path.join(BILLS_PATH, "bill_updates_log.txt")
    entry = (
        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] "
        f"{bill['name']}: due {old_due} -> {bill['due_date']}\n"
    )
    try:
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(entry)
        logging.info(f"Updated due date for {bill['name']} from {old_due} to {bill['due_date']}")
    except Exception as e:
        logging.error(f"Error logging bill update: {e}")

# ------------------ PDF Saver ------------------
def save_bill_pdf(bill: dict):
    filename = f"{bill['name'].replace(' ', '_')}_UpdatedBill.pdf"
    path = os.path.join(BILLS_PATH, filename)

    try:
        c = canvas.Canvas(path, pagesize=letter)
        width, height = letter
        c.setFont("Helvetica-Bold", 16)
        c.drawString(100, height - 100, f"Billing Statement for {bill['name']}")
        c.setFont("Helvetica", 12)
        c.drawString(100, height - 140, f"Name: {bill['name']}")
        c.drawString(100, height - 160, f"Description: {bill.get('description','N/A')}")
        c.drawString(100, height - 180, f"Total Amount: ${bill.get('total_amount', 0.0):.2f}")
        c.drawString(100, height - 200, f"Due Date: {bill['due_date']}")
        c.drawString(100, height - 220, f"Email: {bill.get('email','N/A')}")
        c.drawString(100, height - 240, f"Phone: {bill.get('phone','N/A')}")
        c.drawString(100, height - 280, "Thank you for your payment.")
        c.showPage()
        c.save()
        logging.info(f"Generated new PDF for {bill['name']} at {path}")
    except Exception as e:
        logging.error(f"Error generating PDF for {bill['name']}: {e}")

    return path

# ------------------ Preload Bills ------------------
MEDICAL_BILLS = load_medical_bills()
for b in MEDICAL_BILLS.values():
    logging.debug(f"Bill loaded: {b['name']} due {b['due_date']} ({b['status']})")

# ------------------ Agent ------------------
class BillingAgent(Agent):
    def __init__(self):
        super().__init__(instructions="You're a billing assistant. Ask for the name, then use tools to check/extend bills. Do not repeat ** when reading the bills.")
    
    @function_tool()
    async def check_user_bill(self, context: RunContext, user_name: str) -> str:
        key = user_name.lower().strip()
        bill = next((b for k, b in MEDICAL_BILLS.items() if key in k or k in key), None)
        if not bill:
            logging.warning(f"No bill found for '{user_name}'")
            names = ", ".join(b["name"] for b in MEDICAL_BILLS.values())
            return clean_text_for_tts(f"No bill found for '{user_name}'. You can check: {names}.")

        # ✅ Clean the due_date (remove commas/extra spaces)
        due_date_raw = bill["due_date"].strip().replace(",", "")
        try:
            due_dt = datetime.strptime(due_date_raw, "%Y-%m-%d")
        except ValueError as e:
            logging.error(f"Invalid due date format for {bill['name']}: {due_date_raw} ({e})")
            return clean_text_for_tts(f"I found a bill for {bill['name']}, but the due date looks invalid: {due_date_raw}")

        now = datetime.now()
        if now > due_dt:
            old = bill["due_date"]
            new = (now + timedelta(days=30)).strftime("%Y-%m-%d")
            bill["due_date"] = new
            log_bill_update(bill, old)
            save_bill_pdf(bill)
            return clean_text_for_tts(f"{bill['name']}'s bill was overdue. Extended to {new}. A new PDF has been generated.")

        days_left = (due_dt - now).days
        logging.info(f"Bill checked for {bill['name']}, {days_left} days left")
        return clean_text_for_tts(f"{bill['name']} has {days_left} day(s) until due.")

    @function_tool()
    async def generate_bill_pdf(self, context: RunContext, user_name: str) -> str:
        key = user_name.lower().strip()
        bill = next((b for k, b in MEDICAL_BILLS.items() if key in k or k in key), None)
        if not bill:
            logging.warning(f"No bill found for '{user_name}' during PDF generation")
            return clean_text_for_tts(f"No bill found for '{user_name}'.")
        path = save_bill_pdf(bill)
        return clean_text_for_tts(f"New bill PDF generated at: {path}")
    
    @function_tool()
    async def get_user_bill_info(self, context: RunContext, user_name: str) -> str:
        key = user_name.lower().strip()
        bill = next((b for k, b in MEDICAL_BILLS.items() if key in k or k in key), None)
        if not bill:
            logging.warning(f"No bill info found for '{user_name}'")
            names = ", ".join(b["name"] for b in MEDICAL_BILLS.values())
            return clean_text_for_tts(f"No bill found for '{user_name}'. You can check: {names}.")
    
        info = (
            f"Bill Information for {bill['name']}:\n"
            f"- Email: {bill.get('email', 'N/A')}\n"
            f"- Phone: {bill.get('phone', 'N/A')}\n"
            f"- Description: {bill.get('description', 'N/A')}\n"
            f"- Total Amount: {bill.get('total_amount', 'N/A')}\n"
            f"- Due Date: {bill.get('due_date', 'N/A')}\n"
            f"- Status: {bill.get('status', 'N/A')}\n"
        )
    
        logging.info(f"Bill info retrieved for {bill['name']}")
        return clean_text_for_tts(info)

# ------------------ Entry Point ------------------
async def entrypoint(ctx: agents.JobContext):
    session = AgentSession(
        stt=deepgram.STT(model="nova-2", language="multi"),
        llm=groq.LLM(model="moonshotai/kimi-k2-instruct"),
        tts=deepgram.TTS(model="aura-asteria-en"),
        vad=silero.VAD.load(),
    )
    agent = BillingAgent()
    await session.start(room=ctx.room, agent=agent, room_input_options=RoomInputOptions())
    logging.info("Billing agent session started")
    await session.generate_reply(instructions=clean_text_for_tts("Hello! May I have your full name?"))

if __name__ == "__main__":
    logging.info("Starting Billing Agent Worker...")
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))
