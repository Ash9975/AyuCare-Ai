"""Drive a real headless Chrome through the authenticated symptom pages.

Seeds a genuine login token into localStorage, then loads each page and
records: console errors, page errors, and whether the page's key content
actually rendered.  This is the browser-side counterpart to e2e_journey.py.
"""
import json
import subprocess
import sys
import time
import urllib.request

import websocket

BASE_HTTP = "http://localhost:5173"
DEBUG_PORT = 9333
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def api(method, path, body=None, token=None):
    req = urllib.request.Request(
        "http://127.0.0.1:5000" + path, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    data = json.dumps(body).encode() if body is not None else None
    with urllib.request.urlopen(req, data=data, timeout=60) as res:
        return json.loads(res.read().decode())


class CDP:
    def __init__(self, ws_url):
        self.ws = websocket.create_connection(ws_url, timeout=30)
        self._id = 0

    def call(self, method, **params):
        self._id += 1
        self.ws.send(json.dumps(
            {"id": self._id, "method": method, "params": params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == self._id:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg.get("result", {})

    def enable(self):
        self.call("Page.enable")
        self.call("Runtime.enable")
        self.call("Log.enable")

    def drain(self, seconds=2.5):
        """Collect console + page errors that arrive over the socket."""
        errors, logs = [], []
        deadline = time.time() + seconds
        self.ws.settimeout(0.4)
        while time.time() < deadline:
            try:
                raw = self.ws.recv()
            except Exception:
                continue
            msg = json.loads(raw)
            meth = msg.get("method", "")
            p = msg.get("params", {})
            if meth == "Runtime.exceptionThrown":
                d = p.get("exceptionDetails", {})
                text = d.get("text", "")
                exc = d.get("exception", {})
                desc = exc.get("description") or exc.get("value") or ""
                errors.append(f"{text} {desc}".strip())
            elif meth == "Log.entryAdded":
                entry = p.get("entry", {})
                if entry.get("level") == "error":
                    logs.append(entry.get("text", ""))
            elif meth == "Runtime.consoleAPICalled":
                if p.get("type") == "error":
                    vals = " ".join(
                        str(a.get("value", a.get("description", "")))
                        for a in p.get("args", []))
                    logs.append(vals)
        self.ws.settimeout(30)
        return errors, logs

    def navigate(self, url):
        self.call("Page.navigate", url=url)
        time.sleep(0.4)

    def evaluate(self, expr):
        res = self.call("Runtime.evaluate",
                        expression=expr, returnByValue=True)
        if "exceptionDetails" in res:
            return f"<exception: {res['exceptionDetails'].get('text')}>"
        return res.get("result", {}).get("value")

    def text(self):
        return self.evaluate("document.body.innerText") or ""


def main():
    email = f"ui_{int(time.time())}@example.com"
    api("POST", "/api/auth/register", {
        "name": "UI Tester", "email": email, "password": "Passw0rd!123",
        "password_confirm": "Passw0rd!123",
        "consent_terms": True, "consent_privacy": True,
        "consent_medical": True, "consent_data_processing": True,
    })
    login = api("POST", "/api/auth/login",
                {"email": email, "password": "Passw0rd!123"})
    token = (login.get("tokens") or {}).get("access_token")
    assert token, login

    # Seed real assessments so history, progress and the result page have
    # data (progress comparison needs >= 2 runs to render).
    run = api("POST", "/api/symptom-assessments", {
        "symptoms": ["headache", "fatigue", "loss_of_appetite", "nausea"],
        "answers": {"duration": "days_2_3", "severity": "moderate",
                    "trajectory": "about_the_same", "age_range": "18_39"},
    }, token=token)
    aid = run["assessment"]["id"]
    api("POST", f"/api/symptom-assessments/{aid}/followup",
        {"outcome": "improved", "notes": "Better after rest."}, token=token)
    api("POST", "/api/symptom-assessments", {
        "symptoms": ["headache", "fatigue", "nausea"],
        "answers": {"duration": "days_2_3", "severity": "mild",
                    "trajectory": "about_the_same", "age_range": "18_39"},
    }, token=token)

    chrome = subprocess.Popen([
        CHROME, "--headless=new", "--disable-gpu", "--no-sandbox",
        f"--remote-debugging-port={DEBUG_PORT}",
        "--user-data-dir=" + r"C:\Users\ASHISH\AppData\Local\Temp\opencode\cdp-profile",
        "--no-first-run", "--no-default-browser-check",
        "about:blank",
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(3)

    try:
        with urllib.request.urlopen(
                f"http://127.0.0.1:{DEBUG_PORT}/json/list", timeout=10) as r:
            targets = json.loads(r.read().decode())
        page = next(t for t in targets if t["type"] == "page")
        cdp = CDP(page["webSocketDebuggerUrl"])
        cdp.enable()

        # Seed the token exactly the way the app does.
        cdp.navigate(BASE_HTTP + "/login")
        time.sleep(1.5)
        cdp.evaluate(
            "localStorage.setItem('access_token', "
            + json.dumps(token) + ")")
        cdp.drain(0.5)

        # NOTE: needles are matched case-insensitively because innerText
        # reflects CSS text-transform (e.g. .uppercase headings).
        # The script-tag warning below is pre-existing on untouched pages
        # (/login, /settings, /profile) and does not break rendering, so it
        # is filtered out of the js-error check.
        PREEXISTING = "script tag while rendering"

        checks = [
            ("/dashboard", ["check your symptoms", "previous assessments",
                            "emergency", "prakriti"], "dashboard"),
            ("/symptoms", ["what are you feeling?", "continue",
                           "or describe it"], "symptom wizard"),
            ("/symptoms/history", ["previous assessments",
                                   "health progress", "improved"],
             "history + progress"),
            (f"/symptoms/{aid}", ["your possible conditions",
                                  "why it was considered",
                                  "care guidance",
                                  "condition-specific guidance",
                                  "precautions",
                                  "diet & nutrition",
                                  "lifestyle changes",
                                  "ayurvedic herbs",
                                  "medicines the source mentions",
                                  "how did it go?"], "result page"),
        ]

        failures = []
        for path, needles, label in checks:
            cdp.navigate(BASE_HTTP + path)
            time.sleep(3.0)
            errors, logs = cdp.drain(2.0)
            body = (cdp.text() or "").lower()
            missing = [n for n in needles if n not in body]
            # aria-label / placeholder are not text nodes -> query the DOM.
            if path == "/symptoms":
                has_search = cdp.evaluate(
                    "!!document.querySelector("
                    "'input[aria-label=\"Search symptoms\"]')")
                if not has_search:
                    missing.append("<search input>")
            js_errs = [e for e in errors + logs
                       if "favicon" not in e.lower()
                       and PREEXISTING not in e]
            ok = not missing and not js_errs
            print(f"[{'PASS' if ok else 'FAIL'}] {label}  ({path})")
            if missing:
                print(f"        missing text: {missing}")
                failures.append(f"{label}: missing {missing}")
            if js_errs:
                print(f"        js errors: {js_errs[:3]}")
                failures.append(f"{label}: js {js_errs[:2]}")

        # All five condition-specific guidance sections must render in
        # both light and dark theme, and the theme must actually change
        # the palette (a theme toggle that changes nothing is a failure).
        section_needles = [
            "condition-specific guidance",
            "precautions", "diet & nutrition", "lifestyle changes",
            "ayurvedic herbs", "medicines the source mentions",
        ]

        def theme_snapshot(theme):
            cdp.evaluate(f"localStorage.setItem('theme', {json.dumps(theme)})")
            cdp.navigate(BASE_HTTP + f"/symptoms/{aid}")
            time.sleep(3.0)
            errors, logs = cdp.drain(1.5)
            body = (cdp.text() or "").lower()
            bg = cdp.evaluate("getComputedStyle(document.body).backgroundColor")
            js_errs = [e for e in errors + logs
                       if "favicon" not in e.lower()
                       and PREEXISTING not in e]
            missing = [n for n in section_needles if n not in body]
            return missing, bg, js_errs

        light_missing, light_bg, light_errs = theme_snapshot("light")
        dark_missing, dark_bg, dark_errs = theme_snapshot("dark")
        cdp.evaluate("localStorage.setItem('theme', 'light')")
        theme_ok = (not light_missing and not dark_missing
                    and not light_errs and not dark_errs
                    and light_bg != dark_bg)
        print(f"[{'PASS' if theme_ok else 'FAIL'}] guidance sections in "
              f"light + dark ({light_bg} -> {dark_bg})")
        if not theme_ok:
            print(f"        light missing: {light_missing}  "
                  f"dark missing: {dark_missing}")
            print(f"        js: {(light_errs + dark_errs)[:3]}")
            failures.append("guidance sections light/dark")

        # Escalated assessment must render the safety panel, not conditions.
        esc = api("POST", "/api/symptom-assessments", {
            "symptoms": ["chest_pain", "breathlessness"],
            "answers": {"severity": "severe", "duration": "today",
                        "trajectory": "getting_worse"},
        }, token=token)
        esc_id = esc["assessment"]["id"]
        cdp.navigate(BASE_HTTP + f"/symptoms/{esc_id}")
        time.sleep(3.0)
        errors, logs = cdp.drain(2.0)
        body = (cdp.text() or "").lower()
        js_errs = [e for e in errors + logs
                   if "favicon" not in e.lower()
                   and "script tag while rendering" not in e]
        ok = ("urgent" in body or "seek" in body) and \
            "care guidance" not in body and not js_errs
        print(f"[{'PASS' if ok else 'FAIL'}] escalation panel "
              f"({len(body)} chars)")
        if not ok:
            print(f"        js: {js_errs[:3]}")
            print(f"        head: {body[:300]!r}")
            failures.append("escalation panel")

        # Abstention must render as an honest "we cannot tell", NOT as a
        # safety escalation (the old code did exactly that) and NOT as a
        # ranked result.
        ins = api("POST", "/api/symptom-assessments", {
            "symptoms": ["fatigue"],
            "answers": {"duration": "days_2_3", "severity": "mild",
                        "trajectory": "about_the_same", "age_range": "18_39"},
        }, token=token)
        assert ins["assessment"]["status"] == "insufficient_information", \
            ins["assessment"]["status"]
        ins_id = ins["assessment"]["id"]
        cdp.navigate(BASE_HTTP + f"/symptoms/{ins_id}")
        time.sleep(3.0)
        errors, logs = cdp.drain(2.0)
        body = (cdp.text() or "").lower()
        js_errs = [e for e in errors + logs
                   if "favicon" not in e.lower()
                   and "script tag while rendering" not in e]
        missing = [n for n in (
            "no conditions were ranked",
            "care guidance",
            "consistent, not ranked",
        ) if n not in body]
        wrong = [n for n in (
            "stopped by safety screening",   # abstention != escalation
            "your possible conditions",      # no ranked heading
            "most consistent",
        ) if n in body]
        ok = not missing and not wrong and not js_errs
        print(f"[{'PASS' if ok else 'FAIL'}] abstention panel "
              f"({len(body)} chars)")
        if not ok:
            print(f"        missing: {missing}  unexpected: {wrong}")
            print(f"        js: {js_errs[:3]}")
            failures.append("abstention panel")

        print(f"\n== {'ALL PASS' if not failures else str(len(failures)) + ' FAILURES'} ==")
        return 1 if failures else 0
    finally:
        chrome.terminate()
        try:
            chrome.wait(timeout=5)
        except Exception:
            chrome.kill()


if __name__ == "__main__":
    sys.exit(main())
