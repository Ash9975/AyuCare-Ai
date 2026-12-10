"""UI-level end-to-end audit of the repaired frontend.

Where e2e_browser.py proves the symptom pages render, this script exercises
the things the repair work actually changed:

  · landing page: content, working in-page anchor scrolling, real footer links
  · theme: toggle, persistence across reload, system fallback, dark sweep
  · every routed page renders without console/page errors (light + dark)
  · Settings to Appearance drives the real theme
  · conversation rename and delete through the UI, verified against the API
  · mobile viewport does not overflow horizontally

Run with the backend on :5000 and `npm run dev` on :5173.
"""
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request

import websocket

from e2e_browser import BASE_HTTP, CDP, CHROME, DEBUG_PORT, api

PREEXISTING = ("favicon", "script tag while rendering")

failures = []


def check(name, ok, detail=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}")
    if not ok:
        if detail:
            print(f"        {detail}")
        failures.append(name)


def clean(errs):
    return [e for e in errs
            if not any(p in e.lower() for p in PREEXISTING)]


def settle(cdp, seconds=3.0, drain=2.0):
    time.sleep(seconds)
    return clean(sum((list(x) for x in cdp.drain(drain)), []))


def text_of(cdp):
    return (cdp.text() or "").lower()


def js_click(cdp, expr):
    """Click the element produced by `expr` (a JS expression returning a node)."""
    return cdp.evaluate(
        "(() => { const el = " + expr + "; if (!el) return false;"
        " el.click(); return true; })()")


def click_menu_item(cdp, label):
    return cdp.evaluate(
        "(() => { const items = [...document.querySelectorAll('[role=menuitem]')];"
        " const el = items.find(i => i.textContent.trim() === " + json.dumps(label) + ");"
        " if (!el) return false; el.click(); return true; })()")


def click_button_text(cdp, label):
    return cdp.evaluate(
        "(() => { const els = [...document.querySelectorAll('button')];"
        " const el = els.find(b => b.textContent.trim() === " + json.dumps(label) + ");"
        " if (!el) return false; el.click(); return true; })()")


def set_input(cdp, selector, value):
    return cdp.evaluate(
        "(() => { const el = document.querySelector(" + json.dumps(selector) + ");"
        " if (!el) return false;"
        " const setter = Object.getOwnPropertyDescriptor("
        " window.HTMLInputElement.prototype, 'value').set;"
        " setter.call(el, " + json.dumps(value) + ");"
        " el.dispatchEvent(new Event('input', { bubbles: true }));"
        " el.dispatchEvent(new Event('change', { bubbles: true }));"
        " return true; })()")


def set_theme(cdp, theme):
    cdp.evaluate("localStorage.setItem('theme', " + json.dumps(theme) + ")")
    cdp.navigate(BASE_HTTP + "/dashboard")
    time.sleep(2.5)


def is_dark(cdp):
    return bool(cdp.evaluate("document.documentElement.classList.contains('dark')"))


def sweep(cdp, theme, routes, label):
    """Load every route in one theme and assert it renders error-free."""
    set_theme(cdp, theme)
    check(f"{label}: html carries the dark class" if theme == "dark"
          else f"{label}: html is light",
          is_dark(cdp) if theme == "dark" else not is_dark(cdp))

    for path, needles in routes:
        cdp.navigate(BASE_HTTP + path)
        errs = settle(cdp, 3.0, 2.0)
        body = text_of(cdp)
        missing = [n for n in needles if n not in body]
        rgb = [0, 0, 0]
        dark_ok = True
        if theme == "dark":
            # A light page background while the dark class is on <html> means
            # the token swap did not reach this route.
            bg = cdp.evaluate(
                "getComputedStyle(document.body).backgroundColor") or ""
            parts = [p.strip() for p in bg.replace("rgb(", "")
                     .replace("rgba(", "").replace(")", "").split(",")]
            try:
                rgb = [int(float(p)) for p in parts[:3]]
            except ValueError:
                rgb = [255, 255, 255]
            dark_ok = sum(rgb) < 380
        ok = not errs and not missing and dark_ok
        check(f"{label} {path}", ok,
              (f"missing={missing} " if missing else "")
              + (f"js={errs[:2]} " if errs else "")
              + (f"bg={bg}" if theme == "dark" and not dark_ok else ""))
        if theme == "dark" and not dark_ok:
            print(f"        background was {bg!r}")


def main():
    email = f"ui_audit_{int(time.time())}@example.com"
    api("POST", "/api/auth/register", {
        "name": "UI Audit", "email": email, "password": "Passw0rd!123",
        "password_confirm": "Passw0rd!123",
        "consent_terms": True, "consent_privacy": True,
        "consent_medical": True, "consent_data_processing": True,
    })
    login = api("POST", "/api/auth/login",
                {"email": email, "password": "Passw0rd!123"})
    token = (login.get("tokens") or {}).get("access_token")
    assert token, login

    conv = api("POST", "/api/ai/conversations",
               {"title": "Before Rename"}, token=token)["conversation"]
    conv_id = conv["id"]

    chrome = subprocess.Popen([
        CHROME, "--headless=new", "--disable-gpu", "--no-sandbox",
        f"--remote-debugging-port={DEBUG_PORT}",
        "--user-data-dir=" + r"C:\Users\ASHISH\AppData\Local\Temp\opencode\cdp-profile-ui",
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
        cdp.call("Emulation.setDeviceMetricsOverride", width=1440,
                 height=900, deviceScaleFactor=1, mobile=False)

        # ---- 1. Landing page (logged out) --------------------------------
        # Navigate to the origin first: localStorage is origin-scoped and the
        # tab starts on about:blank, where touching it throws.
        cdp.navigate(BASE_HTTP + "/")
        time.sleep(2.0)
        cdp.evaluate("localStorage.clear()")
        cdp.navigate(BASE_HTTP + "/")
        errs = settle(cdp, 4.0, 2.5)
        body = text_of(cdp)
        missing = [n for n in ("check your symptoms", "safety screening",
                               "how it works", "ash.pimpalshende@gmail.com")
                   if n not in body]
        check("landing renders its real content",
              not missing and not errs,
              f"missing={missing} js={errs[:2]}")

        # Fake-content guard: nothing invented may be on the marketing page.
        banned = [n for n in ("testimonial", "loved by", "50,000 users",
                              "star rating", "verified practitioner")
                  if n in body]
        check("landing has no fabricated social proof", not banned,
              f"found {banned}")

        # In-page anchors must actually move the viewport.
        before = cdp.evaluate("window.scrollY") or 0
        clicked = js_click(cdp, "document.querySelector('a[href=\"#features\"]')")
        time.sleep(1.5)
        after = cdp.evaluate("window.scrollY") or 0
        check("landing nav links scroll to their section",
              clicked and after > before + 150,
              f"clicked={clicked} scrollY {before} -> {after}")

        hrefs = cdp.evaluate(
            "[...document.querySelectorAll('footer a')].map(a => a.href)")
        hrefs = hrefs or []
        want = ["https://www.instagram.com/aashish__21_/",
                "https://www.linkedin.com/in/ashish-pimpalshende/",
                "mailto:ash.pimpalshende@gmail.com"]
        check("footer contact links are real",
              all(w in hrefs for w in want),
              f"got {hrefs}")

        # ---- 2. Theme toggle + persistence -------------------------------
        # localStorage was cleared above, so the theme must come from the OS
        # preference (next-themes defaultTheme="system").
        system_dark = bool(cdp.evaluate(
            "window.matchMedia('(prefers-color-scheme: dark)').matches"))
        check("system preference drives the default theme",
              is_dark(cdp) == system_dark,
              f"system_dark={system_dark} html_dark={is_dark(cdp)}")

        was_dark = is_dark(cdp)
        label = "Switch to light theme" if was_dark else "Switch to dark theme"
        clicked = js_click(
            cdp, "document.querySelector('button[aria-label=\"" + label + "\"]')")
        time.sleep(1.0)
        flipped = is_dark(cdp) != was_dark
        check("landing theme toggle flips the theme", clicked and flipped,
              f"clicked={clicked} {was_dark} -> {is_dark(cdp)}")

        cdp.navigate(BASE_HTTP + "/")
        time.sleep(2.5)
        check("chosen theme survives a reload", is_dark(cdp) == (not was_dark),
              f"expected {not was_dark}, got {is_dark(cdp)}")

        label = "Switch to light theme" if not was_dark else "Switch to dark theme"
        js_click(cdp,
                 "document.querySelector('button[aria-label=\"" + label + "\"]')")
        time.sleep(1.0)
        check("theme toggle switches back", is_dark(cdp) == was_dark,
              f"expected {was_dark}, got {is_dark(cdp)}")

        # ---- 3. Auth pages ------------------------------------------------
        for path, needles in (
            ("/login", ("welcome back", "sign in")),
            ("/register", ("create your account", "consents")),
        ):
            cdp.navigate(BASE_HTTP + path)
            errs = settle(cdp, 3.0, 2.0)
            body = text_of(cdp)
            on_page = cdp.evaluate("location.pathname") == path
            missing = [n for n in needles if n not in body]
            has_toggle = cdp.evaluate(
                "!!document.querySelector('button[aria-label*=\"theme\"]')")
            check(f"auth page {path}",
                  on_page and not missing and not errs and has_toggle,
                  f"on_page={on_page} missing={missing} js={errs[:2]} "
                  f"toggle={has_toggle}")

        # ---- 4. Authenticated routes (light) -----------------------------
        cdp.evaluate(
            "localStorage.setItem('access_token', " + json.dumps(token) + ")")
        light_routes = [
            ("/dashboard", ("check your symptoms", "previous assessments")),
            ("/chat", ("new chat", "ayucare ai")),
            ("/settings", ("notifications", "appearance")),
            ("/profile", ("profile",)),
            ("/recommendations", ("recommendation",)),
            ("/daily-planner", ("daily",)),
            ("/progress", ("progress",)),
            ("/assessment", ("prakriti",)),
            ("/symptoms/history", ("previous assessments",)),
        ]
        sweep(cdp, "light", light_routes, "light")

        # ---- 5. Settings to Appearance drives the real theme --------------
        cdp.navigate(BASE_HTTP + "/settings")
        time.sleep(3.0)
        js_click(cdp, "[...document.querySelectorAll('button')]"
                      ".find(b => b.textContent.trim() === 'Appearance')")
        time.sleep(1.0)
        clicked = js_click(cdp, "[...document.querySelectorAll('button')]"
                                ".find(b => b.textContent.trim().toLowerCase() === 'dark')")
        time.sleep(1.5)
        check("Settings to Appearance applies the dark theme",
              clicked and is_dark(cdp), f"clicked={clicked} dark={is_dark(cdp)}")

        cdp.navigate(BASE_HTTP + "/settings")
        time.sleep(3.0)
        check("chosen theme persists across a reload", is_dark(cdp))

        # ---- 6. Onboarding persists real records -------------------------
        cdp.navigate(BASE_HTTP + "/onboarding")
        time.sleep(3.5)
        began = click_button_text(cdp, "Let's Begin")
        time.sleep(0.8)
        typed = all([
            set_input(cdp, 'input[placeholder="Your name"]', "Onboarding Tester"),
            set_input(cdp, 'input[type="date"]', "1995-04-12"),
            set_input(cdp, 'input[placeholder="170"]', "172"),
            set_input(cdp, 'input[placeholder="70"]', "68"),
        ])
        click_button_text(cdp, "Continue")     # basics -> health-goals
        time.sleep(0.8)
        picked_goal = js_click(
            cdp, "[...document.querySelectorAll('button')]"
                 ".find(b => b.textContent.includes('Reduce Stress & Anxiety'))")
        picked_focus = js_click(
            cdp, "[...document.querySelectorAll('button')]"
                 ".find(b => b.textContent.includes('Nutrition & Diet'))")
        time.sleep(0.5)
        click_button_text(cdp, "Continue")     # health-goals -> conditions
        time.sleep(0.8)
        added = js_click(
            cdp, "[...document.querySelectorAll('button')]"
                 ".find(b => b.textContent.trim().startsWith('+'))")
        time.sleep(0.6)
        set_input(cdp, 'input[placeholder^="Condition name"]', "Seasonal asthma")
        click_button_text(cdp, "Continue")     # conditions -> preferences
        time.sleep(0.8)
        submitted = click_button_text(cdp, "Complete Setup")
        time.sleep(3.5)
        body = text_of(cdp)
        check("onboarding completes through the UI",
              began and typed and added and submitted
              and picked_goal and picked_focus and "you're all set" in body,
              f"began={began} typed={typed} goal={picked_goal} "
              f"focus={picked_focus} added={added} submitted={submitted} "
              f"done={('you' + chr(39) + 's all set' in body)}")

        hp = (api("GET", "/api/users/me/health-profile",
                  token=token).get("health_profile") or {})
        lifestyle = hp.get("lifestyle") or {}
        check("health profile saved without inventing prakriti/vikriti",
              str(hp.get("date_of_birth", "")).startswith("1995-04-12")
              and hp.get("prakriti_vata") is None
              and hp.get("prakriti_pitta") is None
              and hp.get("prakriti_kapha") is None
              and hp.get("vikriti_vata") is None
              and lifestyle.get("diet_type") == "vegetarian",
              json.dumps(hp)[:400])

        conds = api("GET", "/api/users/me/conditions",
                    token=token).get("conditions", [])
        check("condition typed during onboarding is persisted",
              any(c.get("name") == "Seasonal asthma" for c in conds),
              json.dumps(conds)[:400])

        prefs = api("GET", "/api/users/me/preferences",
                    token=token).get("preferences", {})
        wellness = prefs.get("wellness") or {}
        goals = wellness.get("goals") or []
        check("onboarding saved goals/focus/language as preferences",
              prefs.get("language") == "en"
              and wellness.get("focus_areas") == ["nutrition"]
              and any(g.get("id") == "stress_reduction" for g in goals),
              json.dumps({"language": prefs.get("language"),
                          "wellness": wellness})[:400])

        # ---- 7. Conversation rename / delete through the UI --------------
        cdp.navigate(BASE_HTTP + "/chat")
        errs = settle(cdp, 4.0, 2.5)

        opened = js_click(
            cdp, "document.querySelector('button[aria-label=\"Options for Before Rename\"]')")
        time.sleep(0.7)
        renamed_menu = click_menu_item(cdp, "Rename")
        time.sleep(0.7)
        typed = set_input(cdp, "#conversation-title", "After Rename")
        time.sleep(0.3)
        saved = click_button_text(cdp, "Save name")
        time.sleep(2.0)
        body = text_of(cdp)
        check("conversation rename works through the UI",
              opened and renamed_menu and typed and saved and "after rename" in body,
              f"open={opened} menu={renamed_menu} typed={typed} "
              f"save={saved} body_has={('after rename' in body)}")

        cdp.navigate(BASE_HTTP + "/chat")
        errs2 = settle(cdp, 4.0, 2.5)
        body = text_of(cdp)
        titles = [c["title"] for c in
                  api("GET", "/api/ai/conversations", token=token)["conversations"]]
        check("renamed title persists after reload (UI + API)",
              "after rename" in body and "After Rename" in titles
              and not errs and not errs2,
              f"body_has={('after rename' in body)} titles={titles} "
              f"js={errs[:1] + errs2[:1]}")

        opened = js_click(
            cdp, "document.querySelector('button[aria-label=\"Options for After Rename\"]')")
        time.sleep(0.7)
        picked = click_menu_item(cdp, "Delete")
        time.sleep(0.7)
        confirmed = click_button_text(cdp, "Delete conversation")
        time.sleep(2.0)
        body = text_of(cdp)
        titles = [c["title"] for c in
                  api("GET", "/api/ai/conversations", token=token)["conversations"]]
        check("conversation delete works through the UI",
              opened and picked and confirmed and "after rename" not in body
              and "After Rename" not in titles,
              f"open={opened} pick={picked} confirm={confirmed} "
              f"titles={titles} body_has={('after rename' in body)}")

        try:
            api("GET", f"/api/ai/conversations/{conv_id}", token=token)
            gone = False
        except urllib.error.HTTPError as e:
            gone = e.code == 404
        check("deleted conversation returns 404 from the API", gone)

        # ---- 8. Dark sweep over every routed page ------------------------
        sweep(cdp, "dark", light_routes, "dark")

        # ---- 9. Mobile viewport ------------------------------------------
        cdp.call("Emulation.setDeviceMetricsOverride", width=390,
                 height=844, deviceScaleFactor=2, mobile=True)
        for path in ("/", "/dashboard", "/settings"):
            cdp.navigate(BASE_HTTP + path)
            time.sleep(3.0)
            size = cdp.evaluate(
                "({sw: document.documentElement.scrollWidth,"
                " iw: window.innerWidth})") or {}
            check(f"mobile {path} has no horizontal overflow",
                  size.get("sw", 9999) <= size.get("iw", 0) + 1,
                  str(size))

        print(f"\n== {'ALL PASS' if not failures else str(len(failures)) + ' FAILURES'} ==")
        if failures:
            for f in failures:
                print(f"   - {f}")
        return 1 if failures else 0
    finally:
        chrome.terminate()
        try:
            chrome.wait(timeout=5)
        except Exception:
            chrome.kill()


if __name__ == "__main__":
    sys.exit(main())
