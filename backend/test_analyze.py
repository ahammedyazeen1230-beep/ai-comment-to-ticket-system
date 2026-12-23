import os, json
from dotenv import load_dotenv
load_dotenv()
from database import SessionLocal
from models import Comment, AILog, Settings
from groq import Groq

db = SessionLocal()
comment = db.query(Comment).filter(Comment.id == 1).first()
print("Comment found:", comment)
settings = db.query(Settings).first()
print("Model:", settings.ai_model if settings else "NO SETTINGS")
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
prompt = 'Return this exact JSON: {"type":"Bug","priority":"High","sentiment":"Negative","confidence":0.95,"tags":["login","crash"],"suggested_title":"Login page crash","suggested_reply":"We are looking into this."}'
r = client.chat.completions.create(model=settings.ai_model, messages=[{"role":"user","content":prompt}], temperature=0.2)
raw = r.choices[0].message.content.strip()
print("Raw:", raw)
result = json.loads(raw)
print("Parsed OK:", result.get("type"))
ai_log = AILog(
    comment_id=1,
    type=result["type"],
    priority=result["priority"],
    sentiment=result["sentiment"],
    confidence=result["confidence"],
    suggested_title=result.get("suggested_title", ""),
    suggested_reply=result.get("suggested_reply", ""),
)
db.add(ai_log)
db.commit()
print("AILog saved OK")
db.close()
