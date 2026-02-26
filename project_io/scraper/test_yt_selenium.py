import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

def test_yt_transcript(url):
    options = Options()
    # options.add_argument('--headless=new')  # comment out for visual debugging
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--window-size=1920,1080')
    options.add_argument('--mute-audio')
    
    driver = webdriver.Chrome(options=options)
    try:
        print(f"Loading {url}")
        driver.get(url)
        time.sleep(3) # Wait for initial load
        
        # Accept cookies if the popup appears (EU/etc)
        try:
            reject_all = driver.find_elements(By.XPATH, "//button[contains(@aria-label, 'Reject all') or contains(@aria-label, 'Reject the use of cookies') or contains(., 'Reject all')]")
            if reject_all:
                reject_all[0].click()
                time.sleep(2)
        except Exception as e:
            pass

        # 1. Expand description
        print("Expanding description...")
        try:
            expand_btn = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "#expand"))
            )
            driver.execute_script("arguments[0].click();", expand_btn)
            time.sleep(1)
        except Exception as e:
            print(f"Could not expand description: {e}")

        # 2. Click Show Transcript button
        print("Clicking Show Transcript...")
        try:
            time.sleep(1)
            # Find all buttons to debug
            all_buttons = driver.find_elements(By.TAG_NAME, "button")
            print(f"Total buttons on page: {len(all_buttons)}")
            
            clicked = False
            for b in all_buttons:
                try:
                    text = b.text.lower()
                    if "transcript" in text or "transcrição" in text or "mostrar transcrição" in text:
                        print(f"Found transcript button with text: '{b.text}'")
                        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", b)
                        time.sleep(1)
                        b.click()
                        clicked = True
                        break
                except Exception:
                    pass
            
            if not clicked:
                print("Could not find button by text. Trying aria-label...")
                for b in all_buttons:
                    try:
                        aria = (b.get_attribute("aria-label") or "").lower()
                        if "transcript" in aria or "transcrição" in aria:
                            print(f"Found transcript button with aria-label: '{aria}'")
                            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", b)
                            time.sleep(1)
                            b.click()
                            clicked = True
                            break
                    except Exception:
                        pass
                
            time.sleep(2)
        except Exception as e:
            print(f"Could not click show transcript: {e}")

        # 3. Extract transcript
        print("Extracting transcript segments...")
        try:
            segments = WebDriverWait(driver, 5).until(
                EC.presence_of_all_elements_located((By.CSS_SELECTOR, "ytd-transcript-segment-renderer"))
            )
            print(f"Found {len(segments)} segments.")
            
            transcript_text = "\n".join([s.text for s in segments if s.text.strip()])
            print(f"Extracted {len(transcript_text)} chars.")
            print("Preview:")
            print(transcript_text[:500])
        except Exception as e:
            print(f"Could not extract segments: {e}")
            with open("yt_dom_dump.html", "w", encoding="utf-8") as f:
                f.write(driver.page_source)
            print("Dumped page source to yt_dom_dump.html")

    finally:
        driver.quit()

if __name__ == '__main__':
    # A video with transcript available
    test_yt_transcript('https://www.youtube.com/watch?v=kYfNvmF0Bqw')
