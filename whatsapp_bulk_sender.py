"""
WhatsApp Bulk Message Sender - Optimized Batch Version
Sends messages in batches to avoid spam detection
Optimized for speed with safety measures
"""

import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time
import sys
import urllib.parse
import os
import json
import platform


def read_excel_file(file_path):
    """Read Excel file and extract phone numbers and names - Auto-detects columns"""
    try:
        df = pd.read_excel(file_path)
        
        # Auto-detect Name column
        name_keywords = ['name', 'naam', 'contact name', 'person', 'devotee']
        name_col = None
        for col in df.columns:
            if any(keyword in col.lower() for keyword in name_keywords):
                name_col = col
                break
        
        if name_col is None:
            name_col = df.columns[0]
        
        # Auto-detect Phone column
        phone_keywords = ['phone', 'mobile', 'contact', 'number', 'whatsapp', 'cell']
        phone_col = None
        for col in df.columns:
            if any(keyword in col.lower() for keyword in phone_keywords):
                phone_col = col
                break
        
        if phone_col is None:
            phone_col = df.columns[1] if len(df.columns) > 1 else df.columns[0]
        
        print(f"✓ Using '{name_col}' for names")
        print(f"✓ Using '{phone_col}' for phone numbers")
        
        # Extract relevant columns
        contacts = df[[name_col, phone_col]].copy()
        contacts.columns = ['Name', 'Phone']
        
        # Remove rows with missing data
        contacts = contacts.dropna()
        
        # Clean phone numbers
        contacts['Phone'] = contacts['Phone'].astype(str).str.replace(r'[^\d+]', '', regex=True)
        
        # Ensure phone numbers start with country code
        contacts['Phone'] = contacts['Phone'].apply(lambda x: f"91{x}" if not x.startswith('+') and not x.startswith('91') else x.replace('+', ''))
        
        print(f"✓ Found {len(contacts)} contacts\n")
        return contacts
        
    except Exception as e:
        print(f"❌ Error reading Excel file: {e}")
        sys.exit(1)


def create_message(name, template):
    """Create personalized message by replacing {Name} with actual name"""
    return template.replace("{Name}", name)


def load_sent_log():
    """Load list of already sent phone numbers"""
    if os.path.exists('sent_log.json'):
        with open('sent_log.json', 'r') as f:
            return set(json.load(f))
    return set()


def save_sent_log(sent_phones):
    """Save list of sent phone numbers"""
    with open('sent_log.json', 'w') as f:
        json.dump(list(sent_phones), f)


def initialize_driver():
    """Initialize Chrome driver with WhatsApp Web"""
    print("🌐 Initializing browser...")
    
    chrome_options = Options()
    chrome_options.add_argument("--start-maximized")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    
    # Keep user data to stay logged in
    chrome_options.add_argument("user-data-dir=./whatsapp_session")
    
    driver = webdriver.Chrome(options=chrome_options)
    driver.get("https://web.whatsapp.com")
    
    print("\n" + "="*60)
    print("📱 Please scan QR code if not already logged in")
    print("⏳ Waiting for WhatsApp to load...")
    print("="*60)
    
    # Give WhatsApp time to load
    time.sleep(10)
    
    # Check if loaded - try multiple selectors
    loaded = False
    for attempt in range(3):
        try:
            # Try to find search box or any main element
            driver.find_element(By.CSS_SELECTOR, '[data-testid="chat-list-search"]')
            loaded = True
            break
        except:
            try:
                driver.find_element(By.CSS_SELECTOR, 'div[contenteditable="true"]')
                loaded = True
                break
            except:
                if attempt < 2:
                    print(f"  Attempt {attempt + 1}/3... waiting...")
                    time.sleep(5)
    
    if not loaded:
        print("\n⚠️  Couldn't auto-detect WhatsApp load status")
        manual = input("Is WhatsApp Web loaded and ready? (yes/no): ").strip().lower()
        if manual not in ['yes', 'y']:
            print("❌ Please wait for WhatsApp to load and try again.")
            driver.quit()
            sys.exit(1)
    
    print("✓ WhatsApp Web is ready!")
    print("✓ Starting message sending...\n")
    time.sleep(2)
    
    return driver


def send_message(driver, phone, message, name):
    """Send message to a specific phone number"""
    try:
        # Open chat with phone number and encoded message
        encoded_message = urllib.parse.quote(message)
        url = f"https://web.whatsapp.com/send?phone={phone}&text={encoded_message}"
        
        driver.get(url)
        
        # Wait for chat to load
        time.sleep(5)
        
        # Check if it's an invalid number
        try:
            driver.find_element(By.XPATH, '//div[contains(text(), "Phone number shared via url is invalid")]')
            print(f"  ❌ Invalid number: {name}")
            return False
        except:
            pass  # Valid number, continue
        
        # Find message input box and press Enter
        try:
            message_box = WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.XPATH, '//div[@contenteditable="true"][@data-tab="10"]'))
            )
            
            message_box.click()
            time.sleep(0.5)
            message_box.send_keys(Keys.ENTER)
            time.sleep(2)
            
            print(f"  ✓ Sent to {name}")
            return True
            
        except TimeoutException:
            print(f"  ❌ Couldn't find message box for {name}")
            return False
            
    except Exception as e:
        print(f"  ❌ Error sending to {name}: {str(e)}")
        return False


def send_bulk_messages(driver, contacts, message_template, batch_size=50, delay=3):
    """Send messages to contacts in batches"""
    # Load already sent contacts
    sent_phones = load_sent_log()
    
    # Filter out already sent contacts
    remaining_contacts = contacts[~contacts['Phone'].isin(sent_phones)]
    
    if len(remaining_contacts) == 0:
        print("\n✅ All contacts have already been sent messages!")
        print(f"Total sent: {len(sent_phones)}")
        return
    
    # Limit to batch size
    batch_contacts = remaining_contacts.head(batch_size)
    
    success_count = 0
    failed_count = 0
    failed_contacts = []
    
    total = len(batch_contacts)
    remaining_total = len(remaining_contacts)
    
    print("="*60)
    print(f"📊 BATCH SENDING MODE")
    print("="*60)
    print(f"✓ Already sent: {len(sent_phones)}")
    print(f"✓ Remaining total: {remaining_total}")
    print(f"📤 Sending to {total} contacts in this batch...")
    print("="*60 + "\n")
    
    for idx, row in batch_contacts.iterrows():
        name = row['Name']
        phone = row['Phone']
        
        print(f"[{idx + 1}/{total}] Sending to {name} ({phone})...")
        
        # Create personalized message
        message = create_message(name, message_template)
        
        # Send message
        if send_message(driver, phone, message, name):
            success_count += 1
            sent_phones.add(phone)
            # Save progress after each successful send
            save_sent_log(sent_phones)
        else:
            failed_count += 1
            failed_contacts.append((name, phone))
        
        # Delay between messages (except for the last one)
        if idx < len(batch_contacts) - 1:
            time.sleep(delay)
    
    # Summary
    print("\n" + "="*60)
    print("✅ BATCH COMPLETED")
    print("="*60)
    print(f"Successfully sent: {success_count}/{total}")
    print(f"Failed: {failed_count}/{total}")
    print(f"\n📊 Overall Progress: {len(sent_phones)}/{len(contacts)} total contacts")
    print(f"📋 Remaining: {len(remaining_contacts) - total}")
    
    if failed_contacts:
        print("\n❌ Failed in this batch:")
        for name, phone in failed_contacts:
            print(f"  - {name}: +{phone}")
    
    if len(remaining_contacts) > total:
        print(f"\n💡 Run again to send to next {min(batch_size, len(remaining_contacts) - total)} contacts")


def main():
    """Main function"""
    print("="*60)
    print("📱 WhatsApp Bulk Message Sender (Batch Edition)")
    print("="*60 + "\n")
    
    # Excel file - default
    excel_file = "contacts.xlsx"
    
    # Read contacts
    contacts = read_excel_file(excel_file)
    
    # Hardcoded message template
    message_template = """Hare Krishna {Name} 🙏

On this auspicious New Year, I offer my humble obeisances and heartfelt wishes to all of you 🌸
May this year bring stronger determination to chant the Holy Names 🕉️, deeper faith in Krishna 💛, and steady progress on the path of bhakti 🌿. Let us keep Krishna at the center of our lives and serve with sincerity, humility, and gratitude.

✨ Wishing you a spiritually uplifting and blissful New Year ✨"""
    
    # Show preview
    print("\n" + "="*60)
    print("✍️  Message Preview:")
    print("="*60)
    sample_message = create_message(contacts.iloc[0]['Name'], message_template)
    print(sample_message)
    print("="*60)
    
    # Batch configuration - hardcoded
    batch_size = 500  # Start with 1 for testing
    delay = 5  # 5 seconds between messages
    
    print(f"\n✓ Batch size: {batch_size} contact(s)")
    print(f"✓ Delay: {delay} seconds")
    print(f"✓ Excel file: {excel_file}")
    
    input("\n✅ Press Enter to start sending messages...")
    
    # Initialize browser
    driver = initialize_driver()
    
    try:
        # Send messages in batch
        send_bulk_messages(driver, contacts, message_template, batch_size, delay)
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user. Closing...")
        
    finally:
        input("\nPress Enter to close the browser...")
        driver.quit()
        print("✓ Browser closed. Done!")


if __name__ == "__main__":
    main()
