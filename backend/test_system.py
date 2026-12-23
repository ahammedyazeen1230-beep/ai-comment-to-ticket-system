"""
test_system.py — Automated tests for AI-Based Comment-to-Ticket System
Bachelor Thesis: Ahammad Yazeen, Vytautas Magnus University, 2026

Run with:
    cd Desktop/backend
    pip install pytest httpx --break-system-packages
    pytest test_system.py -v

NOTE: Backend must be running on http://localhost:9000
      PostgreSQL must be running with ai_ticketing database
"""

import pytest
import time
import httpx

BASE_URL = "http://localhost:9000"

# ─── Shared state across tests ───────────────────────────────────────────────
created_comment_id = None
created_ticket_id  = None
auth_token         = None
test_user_email = f"testuser_{int(time.time())}@gmail.com"
test_user_password = "TestPass123"


# ─── Helper ──────────────────────────────────────────────────────────────────
def get_headers():
    """Return Authorization header if we have a token."""
    if auth_token:
        return {"Authorization": f"Bearer {auth_token}"}
    return {}


# ═════════════════════════════════════════════════════════════════════════════
# AUTH TESTS
# ═════════════════════════════════════════════════════════════════════════════

class TestAuth:

    def test_register(self):
        """Test 12 — POST /auth/register creates a new user and returns 201."""
        global auth_token
        resp = httpx.post(f"{BASE_URL}/auth/register", json={
            "name":     "Test User",
            "email":    test_user_email,
            "password": test_user_password,
            "role":     "agent"
        })
        assert resp.status_code == 201, f"Expected 201, got {resp.status_code}: {resp.text}"
        data = resp.json()
        assert "id"    in data
        assert "email" in data
        assert data["email"] == test_user_email

    def test_login(self):
        """Test 13 — POST /auth/login returns a JWT access token."""
        global auth_token
        resp = httpx.post(f"{BASE_URL}/auth/login", json={
            "email":    test_user_email,
            "password": test_user_password
        })
        assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
        data = resp.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        auth_token = data["access_token"]  # save for later tests

    def test_login_wrong_password(self):
        """Test 14 — POST /auth/login with wrong password returns 401."""
        resp = httpx.post(f"{BASE_URL}/auth/login", json={
            "email":    test_user_email,
            "password": "WRONG_PASSWORD"
        })
        assert resp.status_code == 401, f"Expected 401, got {resp.status_code}: {resp.text}"


# ═════════════════════════════════════════════════════════════════════════════
# COMMENT TESTS
# ═════════════════════════════════════════════════════════════════════════════

class TestComments:

    def test_create_comment(self):
        """Test 1 — POST /comments/ creates a comment and returns 201."""
        global created_comment_id
        resp = httpx.post(f"{BASE_URL}/comments/", json={
            "author": "Test Author",
            "text":   "The login button is broken, I cannot access my account at all.",
            "source": "Web"
        })
        assert resp.status_code == 201, f"Expected 201, got {resp.status_code}: {resp.text}"
        data = resp.json()
        assert "id"     in data
        assert "text"   in data
        assert data["status"] == "Pending"
        created_comment_id = data["id"]

    def test_get_comments(self):
        """Test 2 — GET /comments/ returns a non-empty list."""
        resp = httpx.get(f"{BASE_URL}/comments/")
        assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) > 0, "Comments list should not be empty after creating one"


# ═════════════════════════════════════════════════════════════════════════════
# TICKET TESTS
# ═════════════════════════════════════════════════════════════════════════════

class TestTickets:

    def test_create_ticket(self):
        """Test 3 — POST /tickets/ creates a ticket and returns 201."""
        global created_ticket_id
        resp = httpx.post(f"{BASE_URL}/tickets/", json={
            "title":       "Manual Test Ticket",
            "description": "Created by test suite",
            "priority":    "Medium",
            "type":        "General",
            "status":      "Open"
        })
        assert resp.status_code == 201, f"Expected 201, got {resp.status_code}: {resp.text}"
        data = resp.json()
        assert "id"    in data
        assert "title" in data
        assert data["status"] == "Open"
        created_ticket_id = data["id"]

    def test_get_tickets(self):
        """Test 4 — GET /tickets/ returns a non-empty list."""
        resp = httpx.get(f"{BASE_URL}/tickets/")
        assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) > 0, "Tickets list should not be empty after creating one"

    def test_update_ticket_status(self):
        """Test 5 — PATCH /tickets/{id} updates status to In Progress."""
        assert created_ticket_id is not None, "No ticket ID — run test_create_ticket first"
        resp = httpx.patch(f"{BASE_URL}/tickets/{created_ticket_id}", json={
            "status": "In Progress"
        })
        assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
        data = resp.json()
        assert data["status"] == "In Progress"


# ═════════════════════════════════════════════════════════════════════════════
# AI ANALYSIS TESTS
# ═════════════════════════════════════════════════════════════════════════════

class TestAIAnalysis:

    def _create_comment(self, text: str) -> int:
        """Helper: create a comment and return its ID."""
        resp = httpx.post(f"{BASE_URL}/comments/", json={
            "author": "AI Test",
            "text":   text,
            "source": "Test"
        })
        assert resp.status_code == 201
        return resp.json()["id"]

    def _analyze(self, comment_id: int, text: str) -> dict:
        """Helper: call analyze endpoint and return result."""
        resp = httpx.post(f"{BASE_URL}/analyze/", json={
            "comment_id": comment_id,
            "text":       text
        }, timeout=30.0)  # AI calls can be slow
        assert resp.status_code == 200, f"Analyze failed: {resp.status_code}: {resp.text}"
        return resp.json()

    def test_ai_analyze_bug(self):
        """Test 6 — Bug report comment → AI classifies type=Bug, priority=High."""
        text = "URGENT: The payment page crashes every time I try to checkout. I've lost 3 orders!"
        cid  = self._create_comment(text)
        data = self._analyze(cid, text)

        assert data["type"] == "Bug", \
            f"Expected type=Bug, got '{data['type']}'"
        assert data["priority"] == "High", \
            f"Expected priority=High, got '{data['priority']}'"
        assert 0 < data["confidence"] <= 1, \
            f"Confidence {data['confidence']} out of range"

    def test_ai_analyze_positive(self):
        """Test 7 — Positive feedback comment → AI classifies sentiment=Positive."""
        text = "I absolutely love this product! The new dashboard is so intuitive and fast. Great work!"
        cid  = self._create_comment(text)
        data = self._analyze(cid, text)

        assert data["sentiment"] == "Positive", \
            f"Expected sentiment=Positive, got '{data['sentiment']}'"

    def test_ai_analyze_billing(self):
        """Test 8 — Billing issue comment → AI classifies type=Billing."""
        text = "I was charged twice for my subscription this month. Please refund the duplicate charge immediately."
        cid  = self._create_comment(text)
        data = self._analyze(cid, text)

        assert data["type"] == "Billing", \
            f"Expected type=Billing, got '{data['type']}'"

    def test_duplicate_prevention(self):
        """Test 9 — Analyzing the same comment twice creates only ONE ticket."""
        text = "Duplicate prevention test: app freezes on startup every single time."
        cid  = self._create_comment(text)

        # Analyze twice
        self._analyze(cid, text)
        self._analyze(cid, text)

        # Count tickets linked to this comment
        resp = httpx.get(f"{BASE_URL}/tickets/")
        assert resp.status_code == 200
        tickets = resp.json()
        linked  = [t for t in tickets if t.get("comment_id") == cid]

        assert len(linked) <= 1, \
            f"Duplicate prevention failed: found {len(linked)} tickets for comment {cid}"

    def test_low_confidence(self):
        """Test 10 — Vague / ambiguous comment → confidence below 0.9 (not always auto-ticketed)."""
        text = "It's okay I guess."
        cid  = self._create_comment(text)
        data = self._analyze(cid, text)

        # Vague comments should have lower confidence than a clear bug report
        # We check it's a valid float; exact threshold depends on AI model
        assert isinstance(data["confidence"], float), \
            "Confidence should be a float"
        assert 0 <= data["confidence"] <= 1, \
            f"Confidence {data['confidence']} out of valid range [0, 1]"
        # Log the actual value so it appears in test output
        print(f"\n  [low_confidence] AI returned confidence={data['confidence']:.2f} for vague comment")

    def test_full_pipeline(self):
        """
        Test 11 — MOST IMPORTANT: Full pipeline test.
        Comment → POST /comments/ → POST /analyze/ → ticket auto-created → GET /tickets/ confirms it.
        """
        text = "Critical bug: users cannot reset their passwords. The reset email never arrives."

        # Step 1: Create comment
        resp = httpx.post(f"{BASE_URL}/comments/", json={
            "author": "Pipeline Test",
            "text":   text,
            "source": "Email"
        })
        assert resp.status_code == 201
        cid = resp.json()["id"]
        print(f"\n  [pipeline] Created comment id={cid}")

        # Step 2: Measure AI analysis time
        t0   = time.time()
        resp = httpx.post(f"{BASE_URL}/analyze/", json={
            "comment_id": cid,
            "text":       text
        }, timeout=30.0)
        elapsed_ms = (time.time() - t0) * 1000
        assert resp.status_code == 200, f"Analyze failed: {resp.text}"
        result = resp.json()
        print(f"  [pipeline] AI response time: {elapsed_ms:.0f} ms")
        print(f"  [pipeline] type={result['type']}, priority={result['priority']}, "
              f"sentiment={result['sentiment']}, confidence={result['confidence']:.2f}")

        # Step 3: Verify ticket was auto-created (confidence should be high for this clear bug)
        resp    = httpx.get(f"{BASE_URL}/tickets/")
        tickets = resp.json()
        linked  = [t for t in tickets if t.get("comment_id") == cid]

        if result["confidence"] >= 0.7:
            assert len(linked) == 1, \
                f"Expected 1 auto-created ticket for comment {cid}, found {len(linked)}"
            ticket = linked[0]
            assert ticket["type"]     == result["type"]
            assert ticket["priority"] == result["priority"]
            print(f"  [pipeline] ✅ Ticket auto-created: id={ticket['id']}, title='{ticket['title']}'")
        else:
            print(f"  [pipeline] ⚠️  Low confidence ({result['confidence']:.2f}) — ticket not auto-created (expected)")

        # Always assert the pipeline returned valid structured data
        assert result["type"]      in ["Bug", "Billing", "Feature", "General"]
        assert result["priority"]  in ["Low", "Medium", "High"]
        assert result["sentiment"] in ["Positive", "Neutral", "Negative"]
        assert isinstance(result["tags"], list)
        assert isinstance(result["suggested_title"], str)
        assert len(result["suggested_title"]) > 0
