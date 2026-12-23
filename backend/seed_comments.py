"""
Run this script to add test comments and analyze them with AI.
Make sure the backend is running first: py -m uvicorn main:app --reload

Usage: py seed_comments.py
"""

import requests
import time

BASE = "http://localhost:8000"

test_comments = [
    # Negative - Bugs
    {"author": "Sarah M.",   "text": "The checkout process keeps failing at the payment step. I tried 3 times and it never goes through."},
    {"author": "James R.",   "text": "The mobile app crashes every time I try to open the reports section on iOS 17."},
    {"author": "Tom K.",     "text": "I cannot login to my account. It says incorrect password but I just reset it 5 minutes ago."},
    {"author": "Lisa P.",    "text": "My account was charged twice for the same order #8821. Please refund the duplicate charge immediately."},
    # Negative - Complaints
    {"author": "Mike D.",    "text": "The customer support is terrible. I have been waiting 5 days for a response to my ticket."},
    # Neutral
    {"author": "Anna W.",    "text": "How do I export my data to CSV? I cannot find the option in the settings menu."},
    {"author": "Chris B.",   "text": "When will the next update be released? I heard there are new features coming."},
    # Positive
    {"author": "Emma L.",    "text": "Love the new dashboard design! It is much easier to navigate and find what I need."},
    {"author": "David S.",   "text": "The AI ticket system is amazing. It saves our team so much time every day. Great work!"},
    {"author": "Sophie T.",  "text": "Just wanted to say the new feature for bulk ticket assignment is exactly what we needed. Thank you!"},
]

print("=" * 50)
print("Adding test comments and analyzing with AI...")
print("=" * 50)

created_ids = []

for i, c in enumerate(test_comments):
    # Create comment
    res = requests.post(f"{BASE}/comments/", json=c)
    if res.status_code == 201:
        comment = res.json()
        created_ids.append(comment["id"])
        print(f"✅ Created comment {comment['id']}: {c['author']} - {c['text'][:40]}...")
    else:
        print(f"❌ Failed to create comment: {res.text}")
        continue

    # Small delay to avoid rate limiting
    time.sleep(0.5)

print("\n" + "=" * 50)
print("Now analyzing all comments with AI...")
print("=" * 50)

for comment_id in created_ids:
    # Get comment text
    res = requests.get(f"{BASE}/comments/{comment_id}")
    if res.status_code != 200:
        continue
    comment = res.json()

    # Analyze with AI
    res = requests.post(f"{BASE}/analyze/", json={
        "comment_id": comment_id,
        "text": comment["text"]
    })

    if res.status_code == 200:
        result = res.json()
        print(f"🤖 Comment {comment_id} → Type: {result['type']:8} | Priority: {result['priority']:6} | Sentiment: {result['sentiment']:8} | Confidence: {result['confidence']:.0%}")
    else:
        print(f"❌ Failed to analyze comment {comment_id}: {res.text[:100]}")

    # Delay between AI calls to avoid rate limiting
    time.sleep(2)

print("\n" + "=" * 50)
print("✅ Done! Refresh your dashboard to see the sentiment chart.")
print("=" * 50)
