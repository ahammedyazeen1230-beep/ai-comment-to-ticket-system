"""
evaluate_ai.py — AI Classification Evaluation for Bachelor Thesis
Project: AI-Based Comment-to-Ticket System for Automated Support Management
Student: Ahammad Yazeen, Vytautas Magnus University, 2026

Run with:
    cd Desktop/backend
    py evaluate_ai.py

Results are printed to console AND saved to: ai_evaluation_results.txt
Backend must be running on http://localhost:9001
"""

import httpx
import time
import json
from datetime import datetime
from collections import defaultdict

BASE_URL   = "http://localhost:9001"
EVAL_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIzIiwicm9sZSI6ImFnZW50IiwiZXhwIjoxNzkyMDAyMjAzfQ.ApuasAOXVfPaFW_YPw5L8jyVvJ4E-kLo3w8_2Rb6FmA"

# ─────────────────────────────────────────────────────────────────────────────
# 30 LABELED TEST COMMENTS
# Format: (text, expected_type, expected_priority, expected_sentiment)
# ─────────────────────────────────────────────────────────────────────────────
TEST_COMMENTS = [
    # ── BUG REPORTS (8) ──────────────────────────────────────────────────────
    (
        "The login page crashes every time I enter my password. I cannot access my account at all.",
        "Bug", "High", "Negative"
    ),
    (
        "URGENT: Payment processing is completely broken. Every checkout attempt fails with a 500 error.",
        "Bug", "High", "Negative"
    ),
    (
        "The mobile app freezes on the dashboard screen after the latest update.",
        "Bug", "High", "Neutral"
    ),
    (
        "Password reset emails are not being delivered. I have been locked out for 2 days.",
        "Bug", "High", "Negative"
    ),
    (
        "The search filter does not work properly — it shows results that don't match my query.",
        "Bug", "Medium", "Neutral"
    ),
    (
        "Profile picture upload fails silently. No error message, the photo just never saves.",
        "Bug", "Medium", "Negative"
    ),
    (
        "Dark mode toggle reverts back to light mode every time I refresh the page.",
        "Bug", "Low", "Neutral"
    ),
    (
        "The date picker in the report section shows incorrect dates for months after October.",
        "Bug", "Medium", "Neutral"
    ),

    # ── BILLING ISSUES (6) ───────────────────────────────────────────────────
    (
        "I was charged twice for my monthly subscription. Please refund the duplicate payment immediately.",
        "Billing", "High", "Negative"
    ),
    (
        "My invoice shows a charge for a plan I never signed up for. This is very concerning.",
        "Billing", "High", "Negative"
    ),
    (
        "I cancelled my subscription 3 weeks ago but I am still being charged every month.",
        "Billing", "High", "Negative"
    ),
    (
        "The promo code I used at checkout was not applied. I was charged full price.",
        "Billing", "Medium", "Negative"
    ),
    (
        "I need a VAT invoice for my company for the payment made last month.",
        "Billing", "Medium", "Neutral"
    ),
    (
        "Can you explain what the extra $9.99 charge on my account is for? I don't recognize it.",
        "Billing", "Medium", "Negative"
    ),

    # ── FEATURE REQUESTS (8) ─────────────────────────────────────────────────
    (
        "It would be great to have a dark mode option in the dashboard settings.",
        "Feature", "Low", "Neutral"
    ),
    (
        "Please add the ability to export reports as PDF. Currently only CSV is available.",
        "Feature", "Medium", "Neutral"
    ),
    (
        "I would love a mobile app for iOS. The mobile website is hard to use on a small screen.",
        "Feature", "Medium", "Neutral"
    ),
    (
        "Could you add two-factor authentication? Security is really important for our team.",
        "Feature", "High", "Neutral"
    ),
    (
        "Please add bulk ticket assignment — assigning tickets one by one takes too much time.",
        "Feature", "Medium", "Neutral"
    ),
    (
        "It would be helpful to have email notifications when a ticket status changes.",
        "Feature", "Low", "Neutral"
    ),
    (
        "Can you add a calendar view so we can see ticket deadlines more easily?",
        "Feature", "Low", "Neutral"
    ),
    (
        "We need an API so we can integrate your system with our internal tools.",
        "Feature", "High", "Neutral"
    ),

    # ── GENERAL INQUIRIES (4) ────────────────────────────────────────────────
    (
        "How do I add a new team member to my organization account?",
        "General", "Low", "Neutral"
    ),
    (
        "What are the differences between the Basic and Pro subscription plans?",
        "General", "Low", "Neutral"
    ),
    (
        "I need to change the email address associated with my account. How do I do that?",
        "General", "Low", "Neutral"
    ),
    (
        "Is there any documentation available for setting up the system for the first time?",
        "General", "Low", "Neutral"
    ),

    # ── POSITIVE FEEDBACK (4) ────────────────────────────────────────────────
    (
        "I absolutely love the new dashboard design! It is so much faster and cleaner than before.",
        "General", "Low", "Positive"
    ),
    (
        "Your support team resolved my issue in under 10 minutes. Incredible service, thank you!",
        "General", "Low", "Positive"
    ),
    (
        "The recent update is amazing. The ticket management workflow is now so much smoother.",
        "General", "Low", "Positive"
    ),
    (
        "Best support tool I have used in years. The AI ticket creation saves us so much time!",
        "General", "Low", "Positive"
    ),
]

# ─────────────────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────────────────

def _headers():
    h = {"Content-Type": "application/json"}
    if EVAL_TOKEN:
        h["Authorization"] = f"Bearer {EVAL_TOKEN}"
    return h


def create_comment(text: str) -> int:
    resp = httpx.post(
        f"{BASE_URL}/comments/",
        json={"author": "EvalScript", "text": text, "source": "Evaluation"},
        headers=_headers(),
    )
    resp.raise_for_status()
    return resp.json()["id"]


def analyze_comment(comment_id: int, text: str) -> tuple[dict, float]:
    t0   = time.time()
    resp = httpx.post(
        f"{BASE_URL}/analyze/",
        json={"comment_id": comment_id, "text": text},
        headers=_headers(),
        timeout=45.0,
    )
    elapsed_ms = (time.time() - t0) * 1000
    resp.raise_for_status()
    return resp.json(), elapsed_ms


def safe_div(a, b):
    return a / b if b else 0.0


def precision_recall_f1(tp, fp, fn):
    precision = safe_div(tp, tp + fp)
    recall    = safe_div(tp, tp + fn)
    f1        = safe_div(2 * precision * recall, precision + recall)
    return precision, recall, f1


# ─────────────────────────────────────────────────────────────────────────────
# MAIN EVALUATION
# ─────────────────────────────────────────────────────────────────────────────

def run_evaluation():
    print("=" * 65)
    print("  AI EVALUATION — AI-Based Comment-to-Ticket System")
    print(f"  Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 65)
    print(f"  Running {len(TEST_COMMENTS)} test comments...\n")

    results        = []
    response_times = []
    errors         = 0

    for i, (text, exp_type, exp_priority, exp_sentiment) in enumerate(TEST_COMMENTS, 1):
        print(f"  [{i:02d}/{len(TEST_COMMENTS)}] {text[:60]}...")
        try:
            cid           = create_comment(text)
            ai_result, ms = analyze_comment(cid, text)
            response_times.append(ms)

            got_type      = ai_result.get("type",      "General")
            got_priority  = ai_result.get("priority",  "Medium")
            got_sentiment = ai_result.get("sentiment", "Neutral")
            confidence    = ai_result.get("confidence", 0.0)

            type_ok      = got_type      == exp_type
            priority_ok  = got_priority  == exp_priority
            sentiment_ok = got_sentiment == exp_sentiment

            status = "✅" if (type_ok and sentiment_ok) else "❌"
            print(f"         {status} type={got_type}({exp_type}) "
                  f"pri={got_priority}({exp_priority}) "
                  f"sent={got_sentiment}({exp_sentiment}) "
                  f"conf={confidence:.2f} [{ms:.0f}ms]")

            results.append({
                "text":          text,
                "exp_type":      exp_type,
                "exp_priority":  exp_priority,
                "exp_sentiment": exp_sentiment,
                "got_type":      got_type,
                "got_priority":  got_priority,
                "got_sentiment": got_sentiment,
                "confidence":    confidence,
                "ms":            ms,
                "type_ok":       type_ok,
                "priority_ok":   priority_ok,
                "sentiment_ok":  sentiment_ok,
            })

        except Exception as e:
            print(f"         ⚠️  ERROR: {e}")
            errors += 1

    # ── CALCULATE METRICS ────────────────────────────────────────────────────
    n = len(results)
    if n == 0:
        print("\n❌ No results to evaluate.")
        return

    # Overall accuracy
    type_correct      = sum(1 for r in results if r["type_ok"])
    priority_correct  = sum(1 for r in results if r["priority_ok"])
    sentiment_correct = sum(1 for r in results if r["sentiment_ok"])

    type_accuracy      = safe_div(type_correct,      n)
    priority_accuracy  = safe_div(priority_correct,  n)
    sentiment_accuracy = safe_div(sentiment_correct, n)

    avg_confidence = sum(r["confidence"] for r in results) / n
    avg_ms         = sum(response_times) / len(response_times) if response_times else 0
    min_ms         = min(response_times) if response_times else 0
    max_ms         = max(response_times) if response_times else 0

    # Per-class precision / recall / F1 for TYPE
    type_classes = ["Bug", "Billing", "Feature", "General"]
    class_metrics = {}
    for cls in type_classes:
        tp = sum(1 for r in results if r["exp_type"] == cls and r["got_type"] == cls)
        fp = sum(1 for r in results if r["exp_type"] != cls and r["got_type"] == cls)
        fn = sum(1 for r in results if r["exp_type"] == cls and r["got_type"] != cls)
        p, rec, f1 = precision_recall_f1(tp, fp, fn)
        class_metrics[cls] = {"tp": tp, "fp": fp, "fn": fn,
                               "precision": p, "recall": rec, "f1": f1}

    # Confusion matrix for TYPE (rows=expected, cols=predicted)
    confusion = defaultdict(lambda: defaultdict(int))
    for r in results:
        confusion[r["exp_type"]][r["got_type"]] += 1

    # Average confidence per expected type
    conf_by_type = defaultdict(list)
    for r in results:
        conf_by_type[r["exp_type"]].append(r["confidence"])
    avg_conf_by_type = {k: sum(v)/len(v) for k, v in conf_by_type.items()}

    # Auto-ticket rate — uses threshold from DB (backend enforces it);
    # we report using 0.72 here to match the default backend setting.
    THRESHOLD    = 0.72
    auto_created = sum(1 for r in results if r["confidence"] >= THRESHOLD)
    flagged      = n - auto_created

    # ── BUILD REPORT ─────────────────────────────────────────────────────────
    lines = []
    lines.append("=" * 65)
    lines.append("  AI EVALUATION RESULTS")
    lines.append(f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"  Total comments evaluated: {n}  |  Errors: {errors}")
    if errors:
        lines.append(f"  ⚠  {errors} comment(s) failed and were excluded from accuracy metrics.")
    lines.append("=" * 65)

    lines.append("\n── OVERALL ACCURACY ─────────────────────────────────────────")
    lines.append(f"  Type classification accuracy    : {type_accuracy*100:.1f}%  ({type_correct}/{n})")
    lines.append(f"  Sentiment classification accuracy: {sentiment_accuracy*100:.1f}%  ({sentiment_correct}/{n})")
    lines.append(f"  Priority classification accuracy : {priority_accuracy*100:.1f}%  ({priority_correct}/{n})")
    lines.append(f"  Average confidence score        : {avg_confidence:.3f}")

    lines.append("\n── TYPE CLASSIFICATION — Precision / Recall / F1 ────────────")
    lines.append(f"  {'Class':<12} {'TP':>4} {'FP':>4} {'FN':>4}  {'Precision':>10} {'Recall':>8} {'F1':>8}")
    lines.append("  " + "-" * 55)
    for cls in type_classes:
        m = class_metrics[cls]
        lines.append(
            f"  {cls:<12} {m['tp']:>4} {m['fp']:>4} {m['fn']:>4}"
            f"  {m['precision']*100:>9.1f}% {m['recall']*100:>7.1f}% {m['f1']*100:>7.1f}%"
        )

    lines.append("\n── CONFUSION MATRIX (rows=Expected, cols=Predicted) ─────────")
    header = f"  {'':12}" + "".join(f"{c:>10}" for c in type_classes)
    lines.append(header)
    lines.append("  " + "-" * (12 + 10 * len(type_classes)))
    for exp in type_classes:
        row = f"  {exp:<12}" + "".join(f"{confusion[exp][pred]:>10}" for pred in type_classes)
        lines.append(row)

    lines.append("\n── AVERAGE CONFIDENCE BY CATEGORY ───────────────────────────")
    for cls in type_classes:
        lines.append(f"  {cls:<12} : {avg_conf_by_type.get(cls, 0):.3f}")

    lines.append("\n── AI RESPONSE TIME ─────────────────────────────────────────")
    lines.append(f"  Average : {avg_ms:.0f} ms")
    lines.append(f"  Minimum : {min_ms:.0f} ms")
    lines.append(f"  Maximum : {max_ms:.0f} ms")

    lines.append(f"\n── AUTO-TICKET CREATION RATE (threshold ≥ {THRESHOLD:.2f}) ──────────")
    lines.append(f"  Auto-created tickets : {auto_created}/{n}  ({auto_created/n*100:.1f}%)")
    lines.append(f"  Flagged for review   : {flagged}/{n}  ({flagged/n*100:.1f}%)")

    lines.append("\n── DETAILED RESULTS ─────────────────────────────────────────")
    lines.append(f"  {'#':<4} {'Expected Type':<12} {'Got Type':<12} "
                 f"{'Exp Sent':<12} {'Got Sent':<12} {'Conf':>6} {'ms':>6} {'✓?'}")
    lines.append("  " + "-" * 72)
    for i, r in enumerate(results, 1):
        ok  = "✅" if (r["type_ok"] and r["sentiment_ok"]) else "❌"
        lines.append(
            f"  {i:<4} {r['exp_type']:<12} {r['got_type']:<12} "
            f"{r['exp_sentiment']:<12} {r['got_sentiment']:<12} "
            f"{r['confidence']:>6.3f} {r['ms']:>5.0f}  {ok}"
        )

    lines.append("\n" + "=" * 65)

    report = "\n".join(lines)
    print("\n" + report)

    output_file = "ai_evaluation_results.txt"
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"\n  ✅ Results saved to: {output_file}")


if __name__ == "__main__":
    run_evaluation()