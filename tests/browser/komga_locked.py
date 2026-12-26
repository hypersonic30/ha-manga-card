"""Child protection: Komga is closed for this person (403 restricted): a calm sentence in place of the library, no banner, no search field;
opening the card again after the administrator released something shows the library. A lock that comes later empties the card."""
from _server import *
from playwright.sync_api import sync_playwright
import urllib.request

lock = lambda on: urllib.request.urlopen(urllib.request.Request(BASE + f"/__komgalocked/{on}", method="POST"))
text = lambda pg, i: pg.evaluate("(i) => card.shadowRoot.getElementById(i).textContent.trim()", i)
hidden = lambda pg, i: pg.evaluate("(i) => { const r = card.shadowRoot.getElementById(i).getBoundingClientRect(); return r.width === 0 || r.height === 0; }", i)

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
    pg = open_card(b)
    check("unlocked: the library and the search field are there", "Test Manga RTL" in text(pg, "mc-body") and not hidden(pg, "mc-searchbar"))
    lock(1)                                                             # the lock arrives while the card is open
    pg.evaluate("() => { const i = card.shadowRoot.getElementById('mc-search'); i.value = 'Test'; i.dispatchEvent(new Event('input', {bubbles: true, composed: true})); }")
    pg.wait_for_timeout(900)
    body = text(pg, "mc-body")
    check("locked while open: no series left, the reason instead", body == "Für dein Konto ist Komga gesperrt (Kinderschutz).", body)
    pg.close()

    reset(); lock(1)
    pg = b.new_page(viewport={"width": 420, "height": 860}); pg.errors = []; pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.goto(BASE + "/page.html")
    pg.evaluate("""() => { localStorage.clear(); const c = document.createElement('manga-card'); c.setConfig({type: 'custom:manga-card'});
        document.body.appendChild(c); c.hass = window.hassStub; window.card = c; }""")
    pg.wait_for_function("() => card._locked", timeout=10000); pg.wait_for_timeout(200)
    check("locked: the reason stands in place of the library", text(pg, "mc-body") == "Für dein Konto ist Komga gesperrt (Kinderschutz).", text(pg, "mc-body"))
    check("locked: no red banner", text(pg, "mc-error") == "", text(pg, "mc-error"))
    check("locked: no search field, no tabs", hidden(pg, "mc-searchbar") and hidden(pg, "mc-tabs"))
    lock(0)
    pg.evaluate("() => { card.remove(); document.body.appendChild(card); }")   # the dashboard is opened again
    pg.wait_for_function("() => card._series.length > 0", timeout=10000); pg.wait_for_timeout(200)
    check("released: the library is back without reloading the page", "Test Manga RTL" in text(pg, "mc-body") and not hidden(pg, "mc-searchbar"), text(pg, "mc-body")[:200])
    check("no page errors", not pg.errors, pg.errors)
    b.close()
finish()
