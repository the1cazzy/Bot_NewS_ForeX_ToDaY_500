import os
import cloudscraper
from datetime import datetime, timedelta, timezone

# ================= CONFIGURATIONS =================
# ⚠️ Token และ Chat ID ของคุณ ดึงจาก Secrets 
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")

# ดึง Chat ID จาก Secret (รองรับหลายห้องโดยใช้ลูกน้ำ , คั่น)
raw_chat_ids = os.environ.get("TELEGRAM_CHAT_ID") 
CHAT_IDS = [cid.strip() for cid in raw_chat_ids.split(",") if cid.strip()]

TARGET_CURRENCY = 'USD'
# ==================================================

def send_telegram_message(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    scraper = cloudscraper.create_scraper()
    
    for chat_id in CHAT_IDS:
        payload = {
            'chat_id': chat_id,
            'text': message,
            'parse_mode': 'Markdown'
        }
        try:
            scraper.post(url, json=payload)
            print(f"✅ Sent message to room: {chat_id}")
        except Exception as e:
            print(f"❌ Error sending message to {chat_id}: {e}")

def get_forex_news():
    # 🟢 เปลี่ยนมาใช้ Official Data API ของ ForexFactory แทนการอ่านหน้าเว็บ
    url = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"
    
    # ตั้งค่าเวลาประเทศไทย (UTC+7)
    thai_tz = timezone(timedelta(hours=7))
    thai_now = datetime.now(thai_tz)
    today_str = thai_now.strftime('%Y-%m-%d')
    
    print(f"Checking news for {today_str} via JSON API...")
    
    try:
        scraper = cloudscraper.create_scraper()
        response = scraper.get(url)
        
        if response.status_code != 200:
            print(f"Failed to connect. Status code: {response.status_code}")
            return []

        # แปลงข้อมูลดิบ API เป็นรูปแบบที่อ่านง่าย
        data = response.json()
        news_list = []

        for item in data:
            # กรองเฉพาะสกุลเงินที่ต้องการ
            country = item.get('country', '')
            if country != TARGET_CURRENCY:
                continue 

            # กรองความรุนแรง
            impact = str(item.get('impact', '')).capitalize()
            if impact == 'High':
                emoji = "🔴"
            elif impact == 'Medium':
                emoji = "🟠"
            else:
                continue # ข้าม Low และ Non-Economic

            date_str = item.get('date', '')
            if not date_str:
                continue
            
            try:
                # แปลงวันที่สากล (ISO) ให้เป็นเวลาไทย (+7)
                dt = datetime.fromisoformat(date_str)
                dt_thai = dt.astimezone(thai_tz)
                
                # กรองเอาเฉพาะข่าวของ "วันนี้" (ตามเวลาไทย) เท่านั้น
                if dt_thai.strftime('%Y-%m-%d') != today_str:
                    continue
                    
                thai_time = dt_thai.strftime('%H:%M')
            except Exception as e:
                print(f"Error parsing date {date_str}: {e}")
                continue
                
            title = item.get('title', '').strip()
            forecast = item.get('forecast', '').strip() or "-"
            previous = item.get('previous', '').strip() or "-"
            
            news_item = (
                f"*{thai_time}* | 🇺🇸 {title}\n"
                f"Impact: {emoji}{impact}\n"
                f"Forecast: `{forecast}` | Prev: `{previous}`"
            )
            news_list.append(news_item)

        return news_list

    except Exception as e:
        print(f"Error fetching news: {e}")
        return []

def job():
    print("Starting daily report task...")
    news = get_forex_news()
    
    thai_tz = timezone(timedelta(hours=7))
    thai_now = datetime.now(thai_tz)
    
    header = f"⚠️ *USD Daily News Alert* `({thai_now.strftime('%d/%m/%Y')})`⚠️\n"
    header += "🚨_อ้างอิงจาก ForexFactory_🚨\n---------------------------------\n"
    
    if news:
        body = "\n\n".join(news)
        full_msg = header + body + "\n\n🤖 News ToDay AI "
        send_telegram_message(full_msg)
        print(f"✅ Daily report completed! ({len(news)} items)")
    else:
        msg = header + "\n✅ วันนี้ไม่มีข่าว USD Impact แรง (High/Medium)\nพักผ่อนได้ครับ!"
        msg += "\n\n🤖 News ToDay AI "
        send_telegram_message(msg)
        print("ℹ️ No news found (Message sent).")

# ================= RUNNER =================
if __name__ == "__main__":
    job() 
    print("Job Done. Exiting.")
