"""
This script analyzes all existing pending comments with AI.
Run: py analyze_existing.py
"""

import requests
import time

BASE = "http://localhost:9000"

print("=" * 50)
print("Fetching all pending comments...")
print("=" * 50)

# Get all comments
res = requests.get(f"{BASE}/comments/")
if res.status_code != 200:
    print("❌ Could not fetch comments. Is the server running?")
    exit()

comments = res.json()
pending = [c for c in comments if c["status"] == "Pending"]

print(f"Found {len(pending)} pending comments to analyze\n")

for c in pending:
    print(f"🤖 Analyzing comment {c['id']}: {c['author']} - {c['text'][:40]}...")
    
    res = requests.post(f"{BASE}/analyze/", json={
        "comment_id": c["id"],
        "text": c["text"]
    })

    if res.status_code == 200:
        r = res.json()
        print(f"   ✅ Type: {r['type']:8} | Priority: {r['priority']:6} | Sentiment: {r['sentiment']:8} | Confidence: {r['confidence']:.0%}")
    else:
        print(f"   ❌ Failed: {res.text[:80]}")

    time.sleep(1)

print("\n" + "=" * 50)
print("✅ Done! Refresh your dashboard to see the sentiment chart.")
print("=" * 50)
