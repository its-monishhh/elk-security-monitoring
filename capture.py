"""Optional visible browser. Review each page before capturing."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from run import KB,rule_id

with sync_playwright() as p:
    browser=p.chromium.launch(headless=False)
    page=browser.new_page(viewport={"width":1680,"height":1050})
    page.goto(KB+"/app/dashboards#/view/auth-lab")
    page.locator('input[name="username"]').first.fill("elastic",timeout=60000)
    password=dict(v.split("=",1) for v in Path(".env").read_text().splitlines())["ADMIN"]
    page.locator('input[type="password"]').first.fill(password)
    page.locator('input[type="password"]').first.press("Enter")
    for name,url in [("dashboard",""),("rule","/app/management/insightsAndAlerting/triggersActions/rule/"+rule_id),("active-alert","")]:
        if url: page.goto(KB+url)
        input("Check "+name+" in browser. Open the correct view, close popups, then press Enter here to capture. ")
        if page.locator('input[type="password"]').count(): raise SystemExit("Sign in before capture.")
        page.screenshot(path=name+".png",full_page=True)
    browser.close()
