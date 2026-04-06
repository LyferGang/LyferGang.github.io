#!/usr/bin/env python3
"""
Reddit Account Creator + App Setup for Bot-Wave.
Opens a visible browser. User only needs to solve CAPTCHA.
"""

import time
import json
import os
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

EMAIL = os.environ.get("REDDIT_EMAIL", "")
PASSWORD = os.environ.get("REDDIT_PASSWORD", "")
USERNAME = os.environ.get("REDDIT_USERNAME", "Bot-Wave")

def setup_driver():
    opts = Options()
    opts.binary_location = "/usr/bin/chromium"
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--window-size=1200,900")
    service = Service(executable_path="/usr/bin/chromedriver")
    return webdriver.Chrome(service=service, options=opts)

def create_reddit_account(driver):
    """Step 1: Create Reddit account."""
    print("[1/3] Opening Reddit signup...")
    driver.get("https://www.reddit.com/register/")
    time.sleep(3)

    # Try to fill email
    try:
        email_field = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "input[name='email'], input[type='email'], #regEmail"))
        )
        email_field.clear()
        email_field.send_keys(EMAIL)
        print(f"[OK] Email entered: {EMAIL}")
        time.sleep(1)

        # Look for continue/next button
        buttons = driver.find_elements(By.CSS_SELECTOR, "button[type='submit'], button.continue")
        for btn in buttons:
            if btn.is_displayed():
                btn.click()
                break
        time.sleep(2)
    except Exception as e:
        print(f"[INFO] Email step: {e}")

    # Try to fill username
    try:
        username_field = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "input[name='username'], #regUsername"))
        )
        username_field.clear()
        username_field.send_keys(USERNAME)
        print(f"[OK] Username entered: {USERNAME}")
        time.sleep(1)
    except Exception as e:
        print(f"[INFO] Username step: {e}")

    # Try to fill password
    try:
        pw_field = driver.find_element(By.CSS_SELECTOR, "input[name='password'], input[type='password'], #regPassword")
        pw_field.clear()
        pw_field.send_keys(PASSWORD)
        print(f"[OK] Password entered")
    except Exception as e:
        print(f"[INFO] Password step: {e}")

    print("\n" + "="*60)
    print("SOLVE THE CAPTCHA IN THE BROWSER WINDOW")
    print("Then click the Sign Up / Continue button")
    print("="*60 + "\n")

    # Wait for user to solve CAPTCHA and complete signup
    # Detect when we leave the register page
    for i in range(120):  # Wait up to 2 minutes
        url = driver.current_url
        if "register" not in url and "login" not in url:
            print("[OK] Registration appears complete!")
            break
        time.sleep(1)
        if i % 15 == 0 and i > 0:
            print(f"  Waiting for signup... ({i}s)")

    time.sleep(3)
    return True

def create_reddit_app(driver):
    """Step 2: Create a Reddit API app."""
    print("\n[2/3] Creating Reddit API app...")
    driver.get("https://www.reddit.com/prefs/apps/")
    time.sleep(3)

    # Scroll to bottom to find the create button
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight)")
    time.sleep(1)

    # Try to click "create another app" or "create an app"
    try:
        create_btn = None
        buttons = driver.find_elements(By.CSS_SELECTOR, "button, a")
        for btn in buttons:
            text = btn.text.lower()
            if "create" in text and "app" in text:
                create_btn = btn
                break

        if create_btn:
            create_btn.click()
            time.sleep(2)

        # Fill in app details
        name_field = driver.find_element(By.CSS_SELECTOR, "input[name='name']")
        name_field.clear()
        name_field.send_keys("Bot-Wave-AutoPoster")

        # Select "script" type
        script_radio = driver.find_elements(By.CSS_SELECTOR, "input[type='radio']")
        for radio in script_radio:
            if radio.get_attribute("value") == "script":
                radio.click()
                break

        # Fill redirect URI
        redirect_field = driver.find_element(By.CSS_SELECTOR, "input[name='redirect_uri']")
        redirect_field.clear()
        redirect_field.send_keys("http://localhost:8080")

        # Submit
        submit_btns = driver.find_elements(By.CSS_SELECTOR, "button[type='submit']")
        for btn in submit_btns:
            if btn.is_displayed():
                btn.click()
                break

        time.sleep(3)
        print("[OK] Reddit app created!")

    except Exception as e:
        print(f"[INFO] App creation may need manual help: {e}")
        print("Navigate to https://www.reddit.com/prefs/apps/ and create a 'script' app")

    # Try to extract credentials
    try:
        time.sleep(2)
        page_text = driver.page_source
        # The client_id is usually in a specific element
        app_elements = driver.find_elements(By.CSS_SELECTOR, ".app-details, .developed-app")
        if app_elements:
            for el in app_elements:
                print(f"[INFO] App info found: {el.text[:200]}")
    except Exception as e:
        print(f"[INFO] Could not auto-extract credentials: {e}")

    print("\n" + "="*60)
    print("CHECK THE BROWSER: Copy the client_id and secret")
    print("The client_id is the string under your app name")
    print("The secret is labeled 'secret'")
    print("="*60 + "\n")

    # Keep browser open for user to copy credentials
    input("Press Enter when you've copied the credentials...")

def main():
    os.environ["DISPLAY"] = ":0"
    driver = setup_driver()

    try:
        create_reddit_account(driver)
        create_reddit_app(driver)
    finally:
        driver.quit()

    print("\nDone! Paste your Reddit client_id and secret to continue.")

if __name__ == "__main__":
    main()
