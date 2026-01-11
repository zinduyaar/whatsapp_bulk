"""
WhatsApp Bulk Message Sender - Optimized Batch Version
Sends messages in batches to avoid spam detection
Optimized for speed with safety measures
"""

# ============================================================================
# CONFIGURATION - Edit these settings
# ============================================================================

# Excel file with contacts (Name and Phone columns)
EXCEL_FILE = "contacts.xlsx"

# Image/Poster settings
SEND_POSTER = True  # Set to True to send image with message
IMAGE_PATH = "poster.jpeg"  # Path to image file (used only if SEND_POSTER=True)

# Batch settings
BATCH_SIZE = 50  # Number of contacts to send per batch
DELAY_BETWEEN_MESSAGES = 6  # Seconds to wait between messages (6 for images, 5 for text)

# Message template - use {Name} as placeholder
MESSAGE_TEMPLATE = """Hare Krishna {Name} Ji🙏

Wishing you a very Happy New Year 2026.
May this year bring you closer to Śrī Krishna, filling your life with peace and devotion.
Please do visit the temple whenever possible to seek the Lord's blessings .

Regards
Karuna Chandra Das
ISKCON Temple"""

# ============================================================================
# End of Configuration
# ============================================================================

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


def validate_image_file(image_path):
    """Validate that image file exists and is a valid format"""
    if not image_path:
        return True  # No image specified, text-only mode
    
    if not os.path.exists(image_path):
        print(f"❌ Error: Image file not found: {image_path}")
        return False
    
    valid_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.webp']
    ext = os.path.splitext(image_path)[1].lower()
    
    if ext not in valid_extensions:
        print(f"❌ Error: Invalid image format. Supported: {', '.join(valid_extensions)}")
        return False
    
    file_size = os.path.getsize(image_path) / (1024 * 1024)  # Size in MB
    print(f"✓ Image found: {os.path.basename(image_path)} ({file_size:.2f} MB)")
    
    return True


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
    
    # Keep user data to stay logged in (use absolute path for Windows compatibility)
    import os
    user_data_dir = os.path.abspath("./whatsapp_session")
    chrome_options.add_argument(f"user-data-dir={user_data_dir}")
    chrome_options.add_argument("--profile-directory=Default")
    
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


def send_message(driver, phone, message, name, image_path=None):
    """Send message (with optional image) to a specific phone number"""
    try:
        # If image is specified, copy it to clipboard FIRST before opening URL
        if image_path:
            print(f"  📸 Step 1: Copying image to clipboard BEFORE opening URL...")
            abs_image_path = os.path.abspath(image_path)
            
            if platform.system() == 'Darwin':  # macOS
                os.system(f'osascript -e \'set the clipboard to (read (POSIX file "{abs_image_path}") as JPEG picture)\'')  
                print(f"  ✓ Image copied to clipboard (macOS)")
                
            elif platform.system() == 'Windows':
                ps_command = f'powershell -command "Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.Clipboard]::SetImage([System.Drawing.Image]::FromFile(\\"{abs_image_path}\\"))"'
                os.system(ps_command)
                print(f"  ✓ Image copied to clipboard (Windows)")
                
            else:  # Linux
                os.system(f'xclip -selection clipboard -t image/png -i "{abs_image_path}"')
                print(f"  ✓ Image copied to clipboard (Linux)")
            
            time.sleep(1)
        
        print(f"  🔄 Step 2: Opening chat for {name}...")
        # Open chat with phone number and pre-filled message
        encoded_message = urllib.parse.quote(message)
        url = f"https://web.whatsapp.com/send?phone={phone}&text={encoded_message}"
        
        driver.get(url)
        
        # Wait for chat to load by checking for message box presence
        print(f"  ⏳ Step 3: Waiting for chat to load...")
        try:
            WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, 'footer'))
            )
            print(f"  ✓ Step 4: Chat loaded successfully")
        except:
            print(f"  ⚠️ Chat load timeout, continuing anyway...")
            time.sleep(3)
        
        # Check if it's an invalid number
        try:
            driver.find_element(By.XPATH, '//div[contains(text(), "Phone number shared via url is invalid")]')
            print(f"  ❌ Invalid number: {name}")
            return False
        except:
            pass  # Valid number, continue
        
        # If image mode, paste image immediately
        if image_path:
            print(f"  🔍 Step 5: Finding message box...")
            # Find message box (text already pre-filled from URL)
            message_box = None
            msg_selectors = [
                (By.XPATH, '//div[@contenteditable="true"][@data-tab="10"]'),
                (By.CSS_SELECTOR, 'div[contenteditable="true"][data-tab="10"]'),
                (By.XPATH, '//div[@role="textbox"][@contenteditable="true"]'),
                (By.CSS_SELECTOR, 'footer div[contenteditable="true"]')
            ]
            
            for selector_type, selector in msg_selectors:
                try:
                    message_box = WebDriverWait(driver, 5).until(
                        EC.presence_of_element_located((selector_type, selector))
                    )
                    print(f"  ✓ Step 6: Found message box")
                    break
                except:
                    continue
            
            if not message_box:
                print(f"  ❌ Could not find message box for {name}")
                return False
            
            print(f"  👆 Step 7: Clicking message box...")
            message_box.click()
            time.sleep(0.5)
            
            print(f"  📋 Step 8: Pasting image IMMEDIATELY (Cmd+V)...")
            paste_start = time.time()
            # Paste image using Cmd+V (Mac) or Ctrl+V (Windows/Linux)
            if platform.system() == 'Darwin':
                message_box.send_keys(Keys.COMMAND, 'v')
            else:
                message_box.send_keys(Keys.CONTROL, 'v')
            paste_end = time.time()
            print(f"  ⏱️  Paste command took: {paste_end - paste_start:.2f}s")
            
            print(f"  ⏳ Step 9: Waiting for preview dialog (checking for Send button)...")
            search_start = time.time()
            
            try:
                # Use the selector that works perfectly
                send_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, '//div[@aria-label="Send"]'))
                )
                search_end = time.time()
                print(f"  ⏱️  Found Send button in {search_end - search_start:.2f}s")
                print(f"  ✓ Step 10: Preview loaded, Send button found!")
            except Exception as e:
                print(f"  ❌ Could not find Send button: {str(e)}")
                return False
            
            print(f"  🖱️ Step 11: Clicking Send button...")
            # Click the send button using JavaScript to avoid interception
            driver.execute_script("arguments[0].click();", send_button)
            time.sleep(2)  # Brief wait to confirm send
            
            print(f"  ✅ Step 12: Sent image + caption to {name}")
            return True
        
        else:
            # Text-only mode (original behavior)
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


def send_bulk_messages(driver, contacts, message_template, batch_size=50, delay=3, image_path=None):
    """Send messages to contacts in batches (with optional image)"""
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
        
        # Send message (with image if specified)
        if send_message(driver, phone, message, name, image_path):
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
    
    # Use configuration from top of file
    excel_file = EXCEL_FILE
    image_path = IMAGE_PATH if SEND_POSTER else None
    batch_size = BATCH_SIZE
    message_template = MESSAGE_TEMPLATE
    
    # Validate image if specified
    if image_path and not validate_image_file(image_path):
        print("\n❌ Please fix the image file and try again.")
        sys.exit(1)
    
    # Read contacts
    contacts = read_excel_file(excel_file)
    
    # Show preview
    print("\n" + "="*60)
    print("✍️  Message Preview:")
    print("="*60)
    sample_message = create_message(contacts.iloc[0]['Name'], message_template)
    print(sample_message)
    print("="*60)
    
    # Calculate delay based on mode
    delay = DELAY_BETWEEN_MESSAGES
    
    print(f"\n✓ Mode: {'Image + Caption' if image_path else 'Text Only'}")
    print(f"✓ Batch size: {batch_size} contact(s)")
    print(f"✓ Delay: {delay} seconds")
    print(f"✓ Excel file: {excel_file}")
    if image_path:
        print(f"✓ Image: {os.path.basename(image_path)}")
    
    input("\n✅ Press Enter to start sending messages...")
    
    # Initialize browser
    driver = initialize_driver()
    
    try:
        # Send messages in batch (with image if specified)
        send_bulk_messages(driver, contacts, message_template, batch_size, delay, image_path)
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user. Closing...")
        
    finally:
        input("\nPress Enter to close the browser...")
        driver.quit()
        print("✓ Browser closed. Done!")


if __name__ == "__main__":
    main()
