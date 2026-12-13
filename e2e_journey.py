"""Real end-to-end journey against the live Flask server.

Walks the product's main workflow the way a browser would:
register -> login -> catalog -> preview -> run -> reload -> history ->
progress -> followup -> explain (fails safe offline) -> safety block ->
dosha feature unaffected.
"""
import json
import sys
import time
import urllib.request
import urllib.error

BASE = "http://127.0.0.1:5000"
PASS, FAIL = [], []


def call(method, path, body=None, token=None, expect=None):
    req = urllib.request.Request(BASE + path, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    data = json.dumps(body).encode() if body is not None else None
    try:
        with urllib.request.urlopen(req, data=data, timeout=90) as res:
            status, payload = res.status, json.loads(res.read().decode())
    except urllib.error.HTTPError as e:
        status = e.code
        raw = e.read().decode()
        try:
            payload = json.loads(raw)
        except Exception:
            payload = {"_raw": raw[:300]}
    if expect is not None:
        check(f"{method} {path} -> {status} (want {expect})", status == expect,
              str(payload)[:200])
    return status, payload


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  {detail}" if detail and not ok else ""))


def main():
    print("== waiting for server ==")
    for _ in range(40):
        try:
            urllib.request.urlopen(BASE + "/api/health", timeout=2)
            break
        except Exception:
            time.sleep(0.5)
    else:
        print("server never came up"); sys.exit(2)

    email = f"e2e_{int(time.time())}@example.com"

    # 1. register + login
    creds = {
        "name": "E2E Tester", "email": email, "password": "Passw0rd!123",
        "password_confirm": "Passw0rd!123",
        "consent_terms": True, "consent_privacy": True,
        "consent_medical": True, "consent_data_processing": True,
    }
    st, body = call("POST", "/api/auth/register", creds)
    check("register", st in (200, 201), f"{st} {body}")
    st, body = call("POST", "/api/auth/login", {
        "email": email, "password": "Passw0rd!123",
    })
    check("login", st == 200, f"{st} {body}")
    token = (body.get("tokens") or {}).get("access_token") or body.get("access_token")
    check("token issued", bool(token))

    # 2. catalog
    st, cat = call("GET", "/api/symptoms", token=token)
    check("catalog 132 symptoms", st == 200 and cat.get("total") == 132, str(cat.get("total")))
    check("catalog has 25 conditions", len(cat.get("known_conditions", [])) == 25)

    # 3. preview -> follow-up questions
    st, prev = call("POST", "/api/symptom-assessments/preview",
                    {"symptoms": ["chest_pain", "breathlessness", "fatigue"]},
                    token=token, expect=200)
    ids = [q["id"] for q in prev.get("questions", [])]
    check("preview returns quick-select questions", "duration" in ids and "severity" in ids, str(ids))
    check("preview runs safety early", prev.get("safety", {}).get("blocked") is True)

    # 4. routine run
    st, run = call("POST", "/api/symptom-assessments", {
        "symptoms": ["headache", "fatigue", "loss_of_appetite", "nausea"],
        "answers": {"duration": "days_2_3", "severity": "moderate",
                    "trajectory": "about_the_same", "age_range": "18_39"},
    }, token=token, expect=201)
    aid = run["assessment"]["id"]
    result = run["assessment"]["result"]
    cards = result.get("condition_cards") or []
    check("routine run completed", result["status"] == "completed")
    check("conditions returned", len(cards) >= 1, f"{len(cards)} cards")
    check("cards have why/missing/next",
          all(c.get("why_considered") and c.get("missing_note") and c.get("next_steps")
              for c in cards))
    unc = (result.get("prediction") or {}).get("uncertainty") or {}
    check("no probabilities claimed", unc.get("is_probability") is False, str(unc))
    check("information level present", unc.get("information_level") in
          ("limited", "moderate", "good"), str(unc.get("information_level")))
    guid = result.get("guidance") or {}
    # Key presence plus shape: the five condition-specific sections are
    # objects ({available, items, source, note}) so the page can show a
    # source or an honest "unavailable" state instead of a bare list.
    check("care guidance sections",
          all(k in guid for k in ("general_information", "lifestyle", "diet",
                                  "sleep_and_activity", "monitoring",
                                  "medical_evaluation",
                                  "urgent_care_triggers", "ayurvedic",
                                  "precautions", "medications")))
    five = ("precautions", "diet", "ayurvedic", "medications", "lifestyle")
    check("guidance sections are structured",
          all(isinstance(guid.get(k), dict)
              and {"available", "items", "source", "note"} <= set(guid[k])
              for k in five))
    check("available guidance sections cite a source",
          all((not guid[k]["available"]) or (guid[k]["source"] or {}).get("url")
              for k in five))
    check("unavailable sections explain themselves",
          all(guid[k]["note"] for k in five
              if not guid[k]["available"]))
    # The medicine section exists because an open-licensed NHS page can be
    # quoted -- so it must never carry a dose or a direction.
    import re as _re
    dose_patterns = [
        r"\b\d+\s?(?:mg|mcg|ml|tablets?|pills?|capsules?)\b",
        r"(?<!than )\b(?:once|twice|three times|four times)\s+(?:a|per)\s+"
        r"(?:day|night|week)\b",
        r"\bevery\s+\d+\s?(?:minutes|hours|days)\b",
        r"\bfor (?:at least )?\d+ (?:days?|weeks?|months?|years?)\b",
        r"\bkeep taking\b",
        r"\bfinish (?:all|the|your)\b",
        r"\btake (?:one|two|three) (?:tablet|pill|capsule|dose)\b",
    ]
    blob = json.dumps(guid).lower()
    check("no dosing or course language in guidance",
          not any(_re.search(p, blob) for p in dose_patterns),
          next((p for p in dose_patterns if _re.search(p, blob)), ""))
    check("medicine section disclaims prescribing",
          "not a recommendation" in
          (guid["medications"].get("never_a_prescription") or ""))
    check("disclaimer present", "not a diagnosis" in (result.get("disclaimer") or ""))

    # 5. reload
    st, one = call("GET", f"/api/symptom-assessments/{aid}", token=token, expect=200)
    check("reload returns same result",
          one["assessment"]["result"]["condition_cards"][0]["condition"] ==
          cards[0]["condition"])

    # 6. history + progress
    st, hist = call("GET", "/api/symptom-assessments", token=token, expect=200)
    check("history lists it", hist["total"] >= 1 and
          any(r["id"] == aid for r in hist["assessments"]))
    st, prog = call("GET", "/api/symptom-assessments/progress", token=token, expect=200)
    check("progress has runs + note", prog["total"] >= 1 and prog.get("note"))

    # 7. follow-up outcome
    st, fu = call("POST", f"/api/symptom-assessments/{aid}/followup",
                  {"outcome": "improved", "notes": "Better after rest."},
                  token=token, expect=200)
    check("follow-up recorded", fu["assessment"]["outcome"] == "improved")

    # 8. explain -> must fail safe offline (no fabricated text)
    st, exp = call("POST", f"/api/symptom-assessments/{aid}/explain", {},
                   token=token)
    check("explain is 200 or clean 502 (never fabricated 200 with no model)",
          st in (200, 502), f"{st} {exp}")
    if st == 200:
        check("explain grounded", "model" in exp.get("explanation", {}))
    else:
        check("explain fails safe", exp.get("error") == "llm_unavailable"
              and "content" not in exp, str(exp))

    # 9. emergency blocks
    st, esc = call("POST", "/api/symptom-assessments", {
        "symptoms": ["chest_pain", "breathlessness"],
        "answers": {"severity": "severe", "duration": "today",
                    "trajectory": "getting_worse"},
    }, token=token, expect=201)
    er = esc["assessment"]["result"]
    check("emergency escalates", esc["assessment"]["status"] == "escalated")
    check("emergency has no prediction", er["prediction"] is None and
          er["condition_cards"] == [])
    check("escalation has actions", bool(er["escalation"]["headline"]) and
          bool(er["escalation"]["actions"]))

    # 10. free-text recognition
    st, ft = call("POST", "/api/symptom-assessments/preview",
                  {"free_text": "I have a headache and I feel nauseous"},
                  token=token, expect=200)
    check("free text recognised", "headache" in ft.get("reported_symptoms", []),
          str(ft.get("reported_symptoms")))

    # 11. cross-user isolation
    email2 = f"e2e2_{int(time.time())}@example.com"
    call("POST", "/api/auth/register", {
        "name": "Other", "email": email2, "password": "Passw0rd!123",
        "password_confirm": "Passw0rd!123",
        "consent_terms": True, "consent_privacy": True,
        "consent_medical": True, "consent_data_processing": True,
    })
    _, login2 = call("POST", "/api/auth/login",
                     {"email": email2, "password": "Passw0rd!123"})
    token2 = (login2.get("tokens") or {}).get("access_token") or login2.get("access_token")
    st, other_hist = call("GET", "/api/symptom-assessments", token=token2, expect=200)
    check("other user sees empty history", other_hist["total"] == 0,
          str(other_hist["total"]))
    st, _ = call("GET", f"/api/symptom-assessments/{aid}", token=token2)
    check("other user gets 404 on my assessment", st == 404, str(st))

    # 12. auth required
    st, _ = call("GET", "/api/symptom-assessments")
    check("history requires auth", st == 401, str(st))

    # 13. dosha feature unaffected
    st, q = call("GET", "/api/assessment/questions")
    check("prakriti question bank intact",
          st == 200 and len(q.get("prakriti", [])) == 12 and
          len(q.get("vikriti", [])) == 30, str(st))
    st, save = call("POST", "/api/assessment/save", {
        "answers": {**{f"p{i}": "a" for i in range(1, 13)},
                    **{f"v{i}": "a" for i in range(1, 31)}},
        "status": "completed",
    }, token=token)
    check("dosha assessment still saves", st == 201, f"{st} {str(save)[:150]}")

    print(f"\n== {len(PASS)} passed, {len(FAIL)} failed ==")
    for f in FAIL:
        print("  FAILED:", f)
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
