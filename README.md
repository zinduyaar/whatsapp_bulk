# WhatsApp Bulk Message Sender 📱

Send personalized WhatsApp messages to multiple contacts in batches. Perfect for New Year greetings, festival wishes, or announcements.

## 🚀 Quick Start

### On Mac/Linux:

1. **Setup:** `./setup.sh`
2. **Add contacts:** `contacts.xlsx` (Name, Contact columns)
3. **Run:** `./run.sh`

### On Windows:

1. **Setup:** Double-click `setup.bat`
2. **Add contacts:** `contacts.xlsx` (Name, Contact columns)
3. **Run:** Double-click `run.bat`

## 📋 Requirements

- Python 3.7+
- Chrome browser
- WhatsApp account

## 💬 Current Message

```
Hare Krishna {Name} 🙏

On this auspicious New Year, I offer my humble obeisances and heartfelt wishes to all of you 🌸
May this year bring stronger determination to chant the Holy Names 🕉️, deeper faith in Krishna 💛, and steady progress on the path of bhakti 🌿. Let us keep Krishna at the center of our lives and serve with sincerity, humility, and gratitude.

✨ Wishing you a spiritually uplifting and blissful New Year ✨
```

**To change:** Edit `message_template` in `whatsapp_bulk_sender.py` (line 272-277)

## ⚙️ Configuration

Edit `whatsapp_bulk_sender.py`:

- **Batch size** (line 283): Change `1` to `50` for production
- **Delay** (line 284): `5` seconds between messages

## 🎯 Features

✅ Works on **Windows, Mac, and Linux**
✅ Batch processing with auto-resume
✅ Tracks sent contacts (won't resend)
✅ Stays logged into WhatsApp Web
✅ Auto-detects Excel columns

## 🔄 Progress Tracking

- Creates `sent_log.json` to track progress
- Resume anytime by running again
- To restart: Delete `sent_log.json`

## 📊 For Large Lists (500+)

- Use batch size: 50-100 contacts
- Wait 6-12 hours between batches
- Example: 500 contacts over 5-10 days

---

**Hare Krishna! 🙏**
