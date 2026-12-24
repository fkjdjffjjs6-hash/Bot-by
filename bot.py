#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🇩🇿 Mo7a Cloud Service — VIP Edition v19 (Fast Skip + Quota Fix)
- تخطي أسرع لشاشات الترحيب / API.
- تقليص زمن النشر مع الحفاظ على كل الوظائف.
- إيقاف فوري عند Quota Exceeded.
"""

import asyncio
import os
import sys
import requests
import re
import json
import base64
import random
import time
from datetime import datetime
from playwright.async_api import async_playwright

# ══════════════════════════════════════════════════════════════
# الإعدادات الأساسية
# ══════════════════════════════════════════════════════════════
BOT_TOKEN = "8866000509:AAGkNBR1X0xsK_0kjIWMwApPzo-BTOJv98U"
ADMIN_ID = "6532494160"

DEFAULT_SERVICE_NAME = "moha-dx"
PUBLIC_DOCKER_IMAGE = "docker.io/mhmdbshwndt2/mo7a-dx:latest"

COOKIES_B64 = ""
COOKIES_FILE_PATH = "cookies.json"
GCP_USER = ""
GCP_PASS = ""
HEADLESS = True

# ⚙️ الأوقات (مُقلّصة للنشر السريع)
MAX_DEPLOY_TIME = 220          # كان 320
SHELL_WAIT_TIMEOUT = 35        # كان 60
REGION_TIMEOUT = 65            # كان 90
CONSOLE_LOAD_TIMEOUT = 40      # كان 60

USERS_DB = "users_db.json"
PENDING_DB = "pending_requests.json"
VIP_IMAGES_DB = "vip_images.json"
SETTINGS_DB = "settings.json"
REGIONS_DB = "regions.json"

# ══════════════════════════════════════════════════════════════
# ⚙️ الإعدادات الافتراضية
# ══════════════════════════════════════════════════════════════
DEFAULT_SETTINGS = {
    "cpu": "1",
    "memory": "2Gi",
    "concurrency": "1000",
    "min_instances": "1",
    "max_instances": "10",
    "timeout": "3600",
    "port": "8080",
    "allow_unauthenticated": "true",
    "cpu_throttling": "false",
    "execution_environment": "gen2",
}

# ══════════════════════════════════════════════════════════════
# 🌍 المناطق
# ══════════════════════════════════════════════════════════════
REGIONS_WITH_FLAGS = {
    "europe-west12": "🇮🇹 تورين (إيطاليا)",
    "europe-west3": "🇩🇪 فرانكفورت (ألمانيا)",
    "europe-west10": "🇩🇪 برلين (ألمانيا)",
    "europe-west1": "🇧🇪 بلجيكا",
    "europe-west4": "🇳🇱 هولندا",
    "us-central1": "🇺🇸 أمريكا (أيوا)",
    "us-east4": "🇺🇸 أمريكا (فيرجينيا)",
    "europe-west2": "🇬🇧 لندن",
    "europe-west9": "🇫🇷 باريس",
    "europe-west8": "🇮🇹 ميلان",
    "europe-central2": "🇵🇱 وارسو",
    "europe-north1": "🇫🇮 فنلندا",
    "europe-southwest1": "🇪🇸 مدريد",
}

DEFAULT_EUROPE_REGIONS = list(REGIONS_WITH_FLAGS.keys())

DEFAULT_ALL_REGIONS = DEFAULT_EUROPE_REGIONS + [
    "us-west1", "us-east1", "us-east5", "us-south1", "us-west2", "us-west3", "us-west4",
    "asia-east1", "asia-northeast1", "asia-southeast1",
    "australia-southeast1", "southamerica-east1",
    "northamerica-northeast1", "me-central1", "africa-south1",
]

# ══════════════════════════════════════════════════════════════
# Logging
# ══════════════════════════════════════════════════════════════
def log_info(msg): print(f"[{datetime.now().strftime('%H:%M:%S')}] ℹ️  {msg}", flush=True)
def log_ok(msg):   print(f"[{datetime.now().strftime('%H:%M:%S')}] ✅ {msg}", flush=True)
def log_warn(msg): print(f"[{datetime.now().strftime('%H:%M:%S')}] ⚠️  {msg}", flush=True)
def log_err(msg):  print(f"[{datetime.now().strftime('%H:%M:%S')}] ❌ {msg}", flush=True)

# ══════════════════════════════════════════════════════════════
# قاعدة البيانات
# ══════════════════════════════════════════════════════════════
def load_json(path, default=None):
    if default is None: default = {}
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default
    return default

def save_json(path, data):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        log_err(f"فشل حفظ {path}: {e}")

users_db = load_json(USERS_DB, {})
pending_requests = load_json(PENDING_DB, {})
vip_images_db = load_json(VIP_IMAGES_DB, {})
settings_db = load_json(SETTINGS_DB, DEFAULT_SETTINGS.copy())
regions_db = load_json(REGIONS_DB, {
    "europe": DEFAULT_EUROPE_REGIONS.copy(),
    "all": DEFAULT_ALL_REGIONS.copy()
})

for k, v in DEFAULT_SETTINGS.items():
    if k not in settings_db:
        settings_db[k] = v

def get_user(chat_id):
    chat_id = str(chat_id)
    if chat_id not in users_db:
        users_db[chat_id] = {
            "username": "", "vip": False,
            "approved": False, "history": []
        }
    return users_db[chat_id]

def is_admin(chat_id): return str(chat_id) == str(ADMIN_ID)
def is_vip(chat_id):   return get_user(chat_id).get("vip", False)

def is_approved(chat_id):
    if is_admin(chat_id) or is_vip(chat_id): return True
    return get_user(chat_id).get("approved", False)

def add_history(chat_id, entry):
    u = get_user(chat_id)
    u["history"].insert(0, entry)
    u["history"] = u["history"][:20]
    save_json(USERS_DB, users_db)

def get_user_vip_images(chat_id):
    return vip_images_db.get(str(chat_id), {})

def add_vip_image(chat_id, name, image):
    chat_id = str(chat_id)
    if chat_id not in vip_images_db:
        vip_images_db[chat_id] = {}
    vip_images_db[chat_id][name] = {
        "image": image,
        "added_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    save_json(VIP_IMAGES_DB, vip_images_db)

def remove_vip_image(chat_id, name):
    chat_id = str(chat_id)
    if chat_id in vip_images_db and name in vip_images_db[chat_id]:
        del vip_images_db[chat_id][name]
        save_json(VIP_IMAGES_DB, vip_images_db)
        return True
    return False

# ══════════════════════════════════════════════════════════════
# استخراج اسم الخدمة
# ══════════════════════════════════════════════════════════════
def extract_service_name_from_image(docker_image: str) -> str:
    try:
        image_without_tag = docker_image.split(':')[0]
        name = image_without_tag.split('/')[-1]
        clean_name = re.sub(r'[^a-z0-9\-]', '-', name.lower().strip())
        clean_name = re.sub(r'-+', '-', clean_name).strip('-')
        if len(clean_name) < 2 or len(clean_name) > 49:
            clean_name = "moha-service"
        return clean_name
    except Exception:
        return "moha-service"

# ══════════════════════════════════════════════════════════════
# التحقق من الروابط
# ══════════════════════════════════════════════════════════════
CONSOLE_DOMAINS = [
    "console.cloud.google.com", "accounts.google.com",
    "console.developers.google.com", "console.firebase.google.com",
    "skills.google", "www.skills.google",
    "qwiklabs.net", "www.qwiklabs.com", "qwiklabs.com",
    "cloud.google.com", "partner.cloudskillsboost.google",
    "cloudskillsboost.google",
]

def is_console_link(text):
    if not text: return False
    text = text.strip()
    if not text.lower().startswith(("http://", "https://")): return False
    if " " in text: return False
    if len(text) < 20: return False
    text_lower = text.lower()
    for domain in CONSOLE_DOMAINS:
        if domain in text_lower: return True
    if "console" in text_lower and "google" in text_lower: return True
    return False

DOCKER_IMAGE_REGEX = re.compile(
    r'^(docker\.io/|gcr\.io/|ghcr\.io/|mcr\.microsoft\.com/|[a-z0-9\-]+\.[a-z]{2,}/)?[a-z0-9\-_\.]+/[a-z0-9\-_\./]+(:[a-zA-Z0-9\-_\.]+)?$',
    re.I
)

def is_docker_image(text):
    text = text.strip()
    if not text or len(text) < 5: return False
    if " " in text: return False
    if text.startswith(("http://", "https://")): return False
    return bool(DOCKER_IMAGE_REGEX.match(text))

# ══════════════════════════════════════════════════════════════
# مؤشرات الأخطاء
# ══════════════════════════════════════════════════════════════
ERROR_INDICATORS = [
    "error:", "invalid value for [--region]", "permission_denied",
    "quota exceeded", "quota limit", "unavailable",
    "failed to create service", "organization policy",
    "resourcelocations violated", "constraint constraints/gcp.resourcelocations",
    "deployment failed", "badrequest", "failed_precondition"
]

# ══════════════════════════════════════════════════════════════
# الكوكيز
# ══════════════════════════════════════════════════════════════
def load_cookies_data():
    cookies_b64 = os.environ.get("COOKIES_B64", COOKIES_B64).strip()
    if cookies_b64:
        try:
            data = json.loads(base64.b64decode(cookies_b64).decode("utf-8"))
            if isinstance(data, list) and len(data) > 0 and isinstance(data[0], list):
                return data[0]
            elif isinstance(data, list):
                return data
        except Exception:
            pass
    if os.path.exists(COOKIES_FILE_PATH):
        try:
            with open(COOKIES_FILE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list) and len(data) > 0 and isinstance(data[0], list):
                return data[0]
            elif isinstance(data, list):
                return data
        except Exception:
            pass
    return []

MY_COOKIES = load_cookies_data()

def fix_cookies_for_playwright(cookies):
    valid_samesite = ["Strict", "Lax", "None"]
    cleaned = []
    for cookie in cookies:
        c = cookie.copy()
        if c.get("sameSite") not in valid_samesite:
            if "sameSite" in c: del c["sameSite"]
        cleaned.append(c)
    return cleaned

# ══════════════════════════════════════════════════════════════
# Telegram API
# ══════════════════════════════════════════════════════════════
def send_tg(chat_id, msg, img=None, keyboard=None):
    if not BOT_TOKEN or not chat_id: return None
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/"
    try:
        if img and os.path.exists(img):
            with open(img, "rb") as f:
                data = {"chat_id": chat_id, "caption": msg, "parse_mode": "HTML"}
                if keyboard: data["reply_markup"] = json.dumps(keyboard)
                r = requests.post(url + "sendPhoto", data=data, files={"photo": f}, timeout=30)
                return r.json()
        else:
            payload = {"chat_id": chat_id, "text": msg, "parse_mode": "HTML"}
            if keyboard: payload["reply_markup"] = keyboard
            r = requests.post(url + "sendMessage", json=payload, timeout=30)
            return r.json()
    except Exception as e:
        log_err(f"فشل إرسال: {e}")
        return None

def edit_tg_message(chat_id, message_id, msg, keyboard=None):
    if not BOT_TOKEN or not chat_id or not message_id: return
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/editMessageText"
    try:
        payload = {"chat_id": chat_id, "message_id": message_id, "text": msg, "parse_mode": "HTML"}
        if keyboard: payload["reply_markup"] = keyboard
        requests.post(url, json=payload, timeout=15)
    except Exception:
        pass

def send_admin(msg, img=None, keyboard=None):
    if ADMIN_ID: send_tg(ADMIN_ID, msg, img, keyboard)

def answer_callback(callback_id, text=""):
    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/answerCallbackQuery"
        requests.post(url, json={"callback_query_id": callback_id, "text": text}, timeout=10)
    except Exception:
        pass

def get_server_ip():
    for url in ["https://api.ipify.org?format=json", "https://api.ip.sb/jsonip", "https://httpbin.org/ip"]:
        try:
            r = requests.get(url, timeout=8)
            data = r.json()
            ip = data.get("ip") or data.get("origin") or data.get("IP")
            if ip: return ip.strip()
        except Exception:
            continue
    return "غير معروف"

# ══════════════════════════════════════════════════════════════
# لوحات المفاتيح
# ══════════════════════════════════════════════════════════════
def main_menu_keyboard():
    return {
        "inline_keyboard": [
            [
                {"text": "🔮 طلب جديد", "callback_data": "new_request"},
                {"text": "🔮 سجل", "callback_data": "my_history"}
            ],
            [
                {"text": "📦 اضافة حاويتك", "callback_data": "add_container"}
            ]
        ]
    }

def container_menu_keyboard():
    return {
        "inline_keyboard": [
            [{"text": "➕ إضافة حاوية جديدة", "callback_data": "container_add"}],
            [{"text": "📋 قائمة حاوياتي", "callback_data": "container_list"}],
            [{"text": "🗑️ حذف حاوية", "callback_data": "container_delete"}],
            [{"text": "⬅️ رجوع", "callback_data": "back_main"}]
        ]
    }

def cancel_keyboard(cb="cancel_action"):
    return {"inline_keyboard": [[{"text": "❌ إلغاء", "callback_data": cb}]]}

def image_choice_keyboard(chat_id):
    kb = [[{"text": "📦 صورة عادية (Public)", "callback_data": "img_public"}]]
    user_images = get_user_vip_images(chat_id)
    if user_images and (is_vip(chat_id) or is_admin(chat_id)):
        for name in user_images.keys():
            kb.append([{"text": f"💎 {name}", "callback_data": f"vipimg_{name}"}])
    
    kb.append([{"text": "➕ إضافة حاوية جديدة", "callback_data": "container_add"}])
    kb.append([{"text": "❌ إلغاء", "callback_data": "cancel_request"}])
    return {"inline_keyboard": kb}

def regions_keyboard():
    buttons = []
    for r in DEFAULT_EUROPE_REGIONS:
        flag_text = REGIONS_WITH_FLAGS.get(r, f"🌍 {r}")
        buttons.append([{"text": flag_text, "callback_data": f"region_{r}"}])
    
    buttons.append([
        {"text": "🎲 كل أوروبا (عشوائي)", "callback_data": "region_all_europe"},
        {"text": "🌐 كل المناطق (عشوائي)", "callback_data": "region_all"}
    ])
    buttons.append([{"text": "❌ إلغاء", "callback_data": "cancel_request"}])
    return {"inline_keyboard": buttons}

def admin_approval_keyboard(request_id):
    return {
        "inline_keyboard": [
            [
                {"text": "✅ قبول", "callback_data": f"approve_{request_id}"},
                {"text": "❌ رفض", "callback_data": f"reject_{request_id}"}
            ]
        ]
    }

def vip_images_list_keyboard(chat_id):
    user_images = get_user_vip_images(chat_id)
    kb = []
    for name in user_images.keys():
        kb.append([{"text": f"🗑️ {name}", "callback_data": f"delimg_{name}"}])
    kb.append([{"text": "⬅️ رجوع", "callback_data": "add_container"}])
    return {"inline_keyboard": kb}

def admin_panel_keyboard():
    return {
        "inline_keyboard": [
            [{"text": "⚙️ إعدادات Cloud Run", "callback_data": "adm_settings"}],
            [{"text": "📍 إدارة المناطق", "callback_data": "adm_regions"}],
            [{"text": "👥 قائمة المستخدمين", "callback_data": "adm_users"}],
            [{"text": "📦 إدارة حاويات VIP", "callback_data": "adm_containers"}],
            [{"text": "📊 حالة البوت", "callback_data": "adm_status"}],
            [{"text": "⬅️ رجوع", "callback_data": "back_main"}]
        ]
    }

def admin_settings_keyboard():
    s = settings_db
    return {
        "inline_keyboard": [
            [{"text": f"🔧 CPU: {s['cpu']}", "callback_data": "set_cpu"}],
            [{"text": f"💾 Memory: {s['memory']}", "callback_data": "set_memory"}],
            [{"text": f"🔀 Concurrency: {s['concurrency']}", "callback_data": "set_concurrency"}],
            [{"text": f"📉 Min Instances: {s['min_instances']}", "callback_data": "set_min"}],
            [{"text": f"📈 Max Instances: {s['max_instances']}", "callback_data": "set_max"}],
            [{"text": f"⏱️ Timeout: {s['timeout']}s", "callback_data": "set_timeout"}],
            [{"text": f"🌐 Port: {s['port']}", "callback_data": "set_port"}],
            [{"text": "🔄 استعادة الافتراضي", "callback_data": "set_reset"}],
            [{"text": "⬅️ رجوع", "callback_data": "adm_panel"}]
        ]
    }

def admin_regions_keyboard():
    europe = regions_db.get("europe", [])
    kb = []
    for r in europe:
        flag_text = REGIONS_WITH_FLAGS.get(r, f"🌍 {r}")
        kb.append([{"text": flag_text, "callback_data": f"adm_reg_info_{r}"}])
    kb.append([{"text": "➕ إضافة منطقة", "callback_data": "adm_region_add"}])
    kb.append([{"text": "➖ حذف منطقة", "callback_data": "adm_region_remove"}])
    kb.append([{"text": "🔄 استعادة الافتراضي", "callback_data": "adm_region_reset"}])
    kb.append([{"text": "⬅️ رجوع", "callback_data": "adm_panel"}])
    return {"inline_keyboard": kb}

def admin_region_remove_keyboard():
    europe = regions_db.get("europe", [])
    kb = []
    for r in europe:
        kb.append([{"text": f"🗑️ {r}", "callback_data": f"adm_reg_del_{r}"}])
    kb.append([{"text": "⬅️ رجوع", "callback_data": "adm_regions"}])
    return {"inline_keyboard": kb}

def admin_containers_keyboard():
    return {
        "inline_keyboard": [
            [{"text": "➕ إضافة حاوية لمستخدم VIP", "callback_data": "adm_cont_add"}],
            [{"text": "📋 قائمة كل الحاويات", "callback_data": "adm_cont_list"}],
            [{"text": "⬅️ رجوع", "callback_data": "adm_panel"}]
        ]
    }

# ══════════════════════════════════════════════════════════════
# Playwright Helpers & API Skip
# ══════════════════════════════════════════════════════════════
class LoginRequiredError(Exception): pass

async def detect_couldnt_sign_in(page):
    try:
        txt = await page.inner_text("body")
        if re.search(r"couldn't sign you in|contact your domain admin for help", txt, re.I):
            return True
        headings = await page.locator("h1, #headingText, [role='heading']").all_inner_texts()
        for h in headings:
            if "couldn't sign you in" in h.lower(): return True
    except Exception: pass
    return False

async def dismiss_red_error_banner(page):
    try:
        for sel in ["button[aria-label*='Dismiss']", "button[aria-label*='Close']",
                    "button[aria-label*='close']", ".mat-snack-bar-action button",
                    "div[role='alert'] button"]:
            btn = page.locator(sel).first
            if await btn.count() > 0 and await btn.is_visible():
                await btn.click(force=True); await asyncio.sleep(0.2); return True
    except Exception: pass
    return False

async def dismiss_popup_modal(page):
    try:
        dismissed = await page.evaluate("""() => {
            const buttons = Array.from(document.querySelectorAll('button, [role="button"], div[role="dialog"] button'));
            for (let b of buttons) {
                const text = (b.innerText || b.textContent || '').trim().toLowerCase();
                const aria = (b.getAttribute('aria-label') || '').toLowerCase();
                if (text === 'dismiss' || text.includes('dismiss') || aria.includes('dismiss') || text === 'got it') {
                    if (b.offsetParent !== null) { b.click(); return true; }
                }
            }
            return false;
        }""")
        if dismissed: await asyncio.sleep(0.3); return True
    except Exception: pass
    return False

async def try_click_terms_checkbox(page):
    """محسّن: لفتان فقط بانتظار قصير"""
    terms_regex = re.compile(r"i agree to the google cloud platform", re.I)
    for _ in range(2):  # كان 4
        for target in [page] + list(page.frames):
            try:
                cbs = target.get_by_role("checkbox")
                for i in range(await cbs.count()):
                    cb = cbs.nth(i)
                    if await cb.is_visible():
                        if not await cb.is_checked():
                            await cb.click(timeout=2000, force=True)
                            log_ok("✅ تم النقر على مربع الشروط (Role)")
                            await asyncio.sleep(0.5)  # كان 1
                            return True
                        return True
                
                locs = target.locator("label, div, span, mat-checkbox").filter(has_text=terms_regex)
                for i in range(await locs.count()):
                    el = locs.nth(i)
                    if await el.is_visible():
                        await el.click(timeout=2000, force=True)
                        log_ok("✅ تم النقر على نص الشروط (Locator)")
                        await asyncio.sleep(0.5)  # كان 1
                        return True
                
                clicked = await target.evaluate("""() => {
                    let labels = Array.from(document.querySelectorAll('label, div, span, mat-checkbox'));
                    for (let l of labels) {
                        if (l.innerText && l.innerText.toLowerCase().includes('i agree to the google cloud platform')) {
                            let cb = l.querySelector('input[type="checkbox"]');
                            if (cb) { if (!cb.checked) { cb.click(); return true; } return true; }
                            let mc = l.closest('mat-checkbox');
                            if (mc) { 
                                let innerCb = mc.querySelector('input[type="checkbox"]');
                                if (innerCb && !innerCb.checked) { innerCb.click(); return true; }
                                mc.click(); return true; 
                            }
                        }
                    }
                    return false;
                }""")
                if clicked:
                    log_ok("✅ تم تفعيل الشروط بواسطة JS")
                    await asyncio.sleep(0.5)  # كان 1
                    return True
            except Exception: pass
        await asyncio.sleep(0.5)  # كان 1
    return False

async def handle_welcome_and_api_screens(page):
    """محسّن: 8 لفات فقط بدل 20، انتظارات أقصر"""
    log_info("🔄 تخطي شاشات الترحيب / API...")
    for _ in range(8):  # كان 20
        await try_click_terms_checkbox(page)

        agreed = await click_button_by_text_anywhere(
            page, "Agree and continue", exact=True,
            timeout_loop=1, post_click_wait=1  # كان 2 و 3
        )
        if agreed:
            log_ok("✅ تم تخطي شاشة الشروط (Agree and continue)")
            await asyncio.sleep(0.5)  # كان 2
            continue
        if await dismiss_popup_modal(page):
            log_ok("✅ تم إغلاق نافذة منبثقة")
            await asyncio.sleep(0.3)  # كان 1
            continue
        if await get_cloudshell_frame(page):
            break
        await asyncio.sleep(0.4)  # كان 1
    return

async def click_button_by_text_anywhere(page, text, exact=True, timeout_loop=20, post_click_wait=1):
    pattern = re.compile(rf"^\s*{re.escape(text)}\s*$", re.I) if exact else re.compile(re.escape(text), re.I)
    for _ in range(timeout_loop):
        if await detect_couldnt_sign_in(page): raise Exception("COULDNT_SIGN_IN")
        await dismiss_red_error_banner(page)
        for target in [page] + list(page.frames):
            try:
                btns = target.get_by_role("button", name=pattern)
                for i in range(await btns.count() - 1, -1, -1):
                    b = btns.nth(i)
                    if await b.is_visible() and await b.is_enabled():
                        await b.scroll_into_view_if_needed(timeout=1000)
                        await b.click(timeout=2000, force=True)
                        await asyncio.sleep(post_click_wait)
                        return True
            except Exception: pass
        await asyncio.sleep(0.5)
    return False

async def get_cloudshell_frame(page, retries=3, delay=0.15):
    """محسّن: 3 لفات سريعة بدل 30 لفة طويلة"""
    for _ in range(retries):
        for f in page.frames:
            url = (f.url or "").lower()
            if "shell.cloud.google.com" in url or "embeddedcloudshell" in url:
                return f
        if delay > 0:
            await asyncio.sleep(delay)
    return None

async def wait_for_cloud_shell_prompt(page, timeout_loop=None):
    if timeout_loop is None:
        timeout_loop = SHELL_WAIT_TIMEOUT * 2  # 70 لفة × 0.5 = 35s حد أقصى
    prompt_patterns = [r"\$\s*$", r"cloudshell:~", r"student_.*@cloudshell", r"welcome to cloud shell"]
    for _ in range(timeout_loop):
        if await detect_couldnt_sign_in(page): raise Exception("COULDNT_SIGN_IN")
        f = await get_cloudshell_frame(page)
        if f:
            try:
                txt = await f.inner_text("body")
                if any(re.search(pat, txt, re.I | re.M) for pat in prompt_patterns):
                    return True
            except Exception: pass
        await asyncio.sleep(0.5)
    return False

async def focus_terminal_near_prompt(page, timeout_loop=10):
    for _ in range(timeout_loop):
        f = await get_cloudshell_frame(page)
        if f:
            for sel in ["textarea.xterm-helper-textarea", "textarea", "div.xterm", "div.xterm-screen", "canvas"]:
                try:
                    loc = f.locator(sel).first
                    if await loc.count() > 0 and await loc.is_visible():
                        await loc.click(timeout=800, force=True); return True
                except Exception: pass
        await asyncio.sleep(0.3)
    return False

async def paste_command_and_run(page, command):
    await focus_terminal_near_prompt(page, timeout_loop=5)
    f = await get_cloudshell_frame(page)
    if f:
        try:
            await f.evaluate("""(text) => {
                const ta = document.querySelector('textarea.xterm-helper-textarea');
                if (!ta) throw new Error('no ta');
                ta.focus();
                const dt = new DataTransfer();
                dt.setData('text/plain', text);
                const ev = new ClipboardEvent('paste', { clipboardData: dt, bubbles: true });
                ta.dispatchEvent(ev);
            }""", command)
        except Exception:
            await page.keyboard.insert_text(command)
    else:
        await page.keyboard.insert_text(command)
    await asyncio.sleep(0.2)  # كان 0.3
    await page.keyboard.press("Enter")
    return True

async def wait_for_yes_no_prompt(page, timeout_loop=2):
    patterns = [r"\[y\/n\]", r"\(y\/n\)", r"\[y\/N\]", r"Do you want to continue"]
    for _ in range(timeout_loop):
        f = await get_cloudshell_frame(page)
        if f:
            try:
                txt = await f.inner_text("body")
                if any(re.search(p, txt, re.I | re.M) for p in patterns):
                    return True
            except Exception: pass
        await asyncio.sleep(0.5)
    return False

async def type_short_answer_only(page, answer_text="y"):
    await focus_terminal_near_prompt(page, timeout_loop=5)
    f = await get_cloudshell_frame(page)
    try:
        if f and await f.locator("textarea.xterm-helper-textarea").first.count() > 0:
            ta = f.locator("textarea.xterm-helper-textarea").first
            await ta.focus()
            await ta.type(answer_text, delay=20)
        else:
            await page.keyboard.insert_text(answer_text)
    except Exception:
        await page.keyboard.type(answer_text, delay=20)
    await asyncio.sleep(0.2)
    return True

async def handle_google_login(page, email, password):
    try:
        email_input = page.locator("input#identifierId").first
        if await email_input.count() > 0 and await email_input.is_visible():
            await email_input.fill(email)
            await page.keyboard.press("Enter")
            await asyncio.sleep(2)
        pass_input = page.locator("input[type='password']").first
        if await pass_input.count() > 0 and await pass_input.is_visible():
            await pass_input.fill(password)
            await page.keyboard.press("Enter")
            await asyncio.sleep(2.5)  # كان 3
    except Exception: pass

async def detect_robot_block(page):
    patterns = [r"can't process your request", r"automated queries",
                r"unusual traffic from your", r"verify you're not a robot",
                r"we detected unusual activity"]
    try:
        txt = await page.inner_text("body")
        for pat in patterns:
            if re.search(pat, txt, re.I): return True
    except Exception: pass
    return False

async def extract_allowed_regions(page):
    try:
        cmd = (
            r"gcloud resource-manager org-policies describe "
            r"constraints/gcp.resourceLocations "
            r"--project=$DEVSHELL_PROJECT_ID "
            r'--format="value(listPolicy.allowedValues)" 2>/dev/null | '
            r"tr ';' '\n' | "
            r"grep -oP 'in:\K[a-z0-9]+-[a-z0-9]+(?=-locations)'"
        )
        await paste_command_and_run(page, cmd)
        await asyncio.sleep(3)  # كان 4

        f = await get_cloudshell_frame(page)
        if not f: return None

        txt = await f.inner_text("body")
        pattern = re.compile(
            r'\b(?:us|europe|asia|australia|southamerica|northamerica|me|africa)-[a-z]+\d+\b',
            re.I
        )
        matches = pattern.findall(txt)
        if matches:
            seen = set()
            unique = []
            for r in matches:
                rl = r.lower()
                if rl not in seen:
                    seen.add(rl)
                    unique.append(rl)
            return unique
    except Exception as e:
        log_warn(f"فشل استخراج المناطق: {e}")
    return None

# ══════════════════════════════════════════════════════════════
# عدّاد الثواني
# ══════════════════════════════════════════════════════════════
async def start_counter(chat_id, message_id, region, image_name, max_seconds):
    start_time = time.time()
    while True:
        elapsed = int(time.time() - start_time)
        remaining = max(0, max_seconds - elapsed)
        msg = (
            f"🚀 <b>جاري النشر في:</b> <code>{region}</code>\n"
            f"📦 <b>الصورة:</b> <code>{image_name}</code>\n\n"
            f"⏱️ <b>المنقضي:</b> {elapsed//60:02d}:{elapsed%60:02d}\n"
            f"⏳ <b>المتبقي:</b> ~{remaining//60:02d}:{remaining%60:02d}\n"
            f"⚡ <b>الوضع السريع</b>"
        )
        try: edit_tg_message(chat_id, message_id, msg)
        except Exception: pass
        await asyncio.sleep(1)

# ══════════════════════════════════════════════════════════════
# دوال النشر
# ══════════════════════════════════════════════════════════════
server_ip = "غير معروف"
_active_page = None
_active_browser = None
_active_context = None

def _track_active(page=None, browser=None, context=None):
    global _active_page, _active_browser, _active_context
    if page is not None: _active_page = page
    if browser is not None: _active_browser = browser
    if context is not None: _active_context = context

def build_deploy_cmd(docker_image, region, service_name=None):
    s = settings_db
    svc = service_name or DEFAULT_SERVICE_NAME
    cmd = (
        f"gcloud run deploy {svc} "
        f"--image {docker_image} "
        f"--platform managed "
        f"--region={region} "
        f"--port {s['port']} "
        f"--cpu {s['cpu']} "
        f"--memory {s['memory']} "
        f"--concurrency {s['concurrency']} "
        f"--min-instances {s['min_instances']} "
        f"--max-instances {s['max_instances']} "
        f"--timeout {s['timeout']} "
    )
    if s.get("allow_unauthenticated") == "true":
        cmd += "--allow-unauthenticated "
    else:
        cmd += "--no-allow-unauthenticated "
    if s.get("cpu_throttling") == "true":
        cmd += "--cpu-throttling "
    else:
        cmd += "--no-cpu-throttling "
    cmd += f"--execution-environment={s.get('execution_environment', 'gen2')} "
    cmd += "--quiet"
    return cmd

async def run_deployment(console_link: str, target_chat_id: str, regions: list, docker_image: str, image_name: str, service_name: str = None):
    global server_ip
    server_ip = get_server_ip()
    
    svc_name = service_name or extract_service_name_from_image(docker_image)

    send_admin(
        f"🚀 <b>بدء عملية نشر</b>\n\n"
        f"👤 <code>{target_chat_id}</code>\n"
        f"🏷️ الخدمة: <code>{svc_name}</code>\n"
        f"📦 <code>{image_name}</code>\n"
        f"🌐 IP: <code>{server_ip}</code>\n"
        f"🕐 {datetime.now().strftime('%H:%M:%S')}"
    )

    start_time = time.time()

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=["--lang=en-US", "--no-sandbox", "--disable-gpu",
                  "--disable-dev-shm-usage", "--disable-setuid-sandbox"]
        )
        context = await browser.new_context(locale="en-US", viewport={'width': 1280, 'height': 720})

        if MY_COOKIES:
            await context.add_cookies(fix_cookies_for_playwright(MY_COOKIES))

        page = await context.new_page()
        _track_active(page=page, browser=browser, context=context)

        try:
            await page.goto(console_link, timeout=CONSOLE_LOAD_TIMEOUT * 1000, wait_until="domcontentloaded")
            await asyncio.sleep(1)  # كان 2

            if await detect_couldnt_sign_in(page): raise Exception("COULDNT_SIGN_IN")
            if await detect_robot_block(page): raise Exception("RECAPTCHA_BLOCKED")

            is_login = await page.locator("input#identifierId").first.count() > 0 and await page.locator("input#identifierId").first.is_visible()
            is_google_acc = await page.locator("text='Use your Google Account'").first.count() > 0

            if is_login or is_google_acc:
                if GCP_USER and GCP_PASS:
                    await handle_google_login(page, GCP_USER, GCP_PASS)
                    await asyncio.sleep(1.5)  # كان 2
                    if await detect_couldnt_sign_in(page): raise Exception("COULDNT_SIGN_IN")
                    if await page.locator("input#identifierId").first.count() > 0:
                        raise LoginRequiredError()
                else:
                    raise LoginRequiredError()

            await click_button_by_text_anywhere(page, "I understand", exact=True, timeout_loop=3, post_click_wait=0)
            await asyncio.sleep(1)  # كان 2
            
            await handle_welcome_and_api_screens(page)

            for sel in ['button[aria-label*="Activate Cloud Shell"]', 'button[title*="Cloud Shell"]']:
                try:
                    loc = page.locator(sel).first
                    if await loc.count() > 0 and await loc.is_visible():
                        await loc.click(timeout=1500, force=True); break
                except Exception: pass

            await asyncio.sleep(0.5)  # كان 1
            await click_button_by_text_anywhere(page, "Continue", exact=True, timeout_loop=8)
            await click_button_by_text_anywhere(page, "Authorize", exact=True, timeout_loop=8)

            if not await wait_for_cloud_shell_prompt(page):
                raise Exception("SHELL_TIMEOUT")

            send_tg(target_chat_id, f"✅ <b>Cloud Shell جاهز في {int(time.time()-start_time)}s</b>")

            allowed = await extract_allowed_regions(page)

            if allowed and len(allowed) > 0:
                send_tg(target_chat_id,
                    f"✅ <b>المناطق المسموحة ({len(allowed)}):</b>\n" +
                    "\n".join(f"• <code>{r}</code>" for r in allowed[:12]))
                
                final_regions = []
                for r in regions:
                    if r in allowed:
                        final_regions.append(r)
                
                for r in allowed:
                    if r not in final_regions:
                        final_regions.append(r)
            else:
                final_regions = regions.copy() if regions else DEFAULT_EUROPE_REGIONS.copy()

            if len(final_regions) > 1:
                user_choices = [r for r in regions if r in final_regions]
                fallbacks = [r for r in final_regions if r not in user_choices]
                random.shuffle(fallbacks)
                final_regions = user_choices + fallbacks

            url_re = re.compile(r"Service URL:\s*\n?\s*(https://[a-zA-Z0-9._/-]+\.run\.app)", re.I | re.M)

            for region in final_regions:
                elapsed_total = int(time.time() - start_time)
                remaining = max(30, MAX_DEPLOY_TIME - elapsed_total)
                if remaining < 30: raise Exception("TIME_LIMIT")

                counter_msg = send_tg(
                    target_chat_id,
                    f"🚀 <b>جاري النشر في:</b> <code>{region}</code>\n"
                    f"🏷️ <code>{svc_name}</code>\n"
                    f"📦 <code>{image_name}</code>\n\n"
                    f"⏱️ <b>المنقضي:</b> {elapsed_total//60:02d}:{elapsed_total%60:02d}"
                )
                counter_msg_id = counter_msg.get("result", {}).get("message_id") if counter_msg else None

                counter_task = None
                if counter_msg_id:
                    counter_task = asyncio.create_task(
                        start_counter(target_chat_id, counter_msg_id, region, image_name, MAX_DEPLOY_TIME)
                    )

                try:
                    await focus_terminal_near_prompt(page, timeout_loop=3)
                    await page.keyboard.press("Control+C")
                    await asyncio.sleep(0.3)
                    await paste_command_and_run(page, "clear")
                    await asyncio.sleep(0.4)  # كان 0.5
                except Exception: pass

                cmd = build_deploy_cmd(docker_image, region, svc_name)
                await paste_command_and_run(page, cmd)

                y_sent = False
                success = False
                step = 0
                failed = False

                while step < REGION_TIMEOUT // 2:
                    step += 1
                    if time.time() - start_time > MAX_DEPLOY_TIME: break

                    f = await get_cloudshell_frame(page)
                    if not f:
                        await asyncio.sleep(1.0)  # كان 1.5
                        continue

                    txt = await f.inner_text("body")
                    txt_lower = txt.lower()

                    # 🛑 إيقاف فوري عند Quota
                    if "quota exceeded" in txt_lower or "resource_exhausted" in txt_lower:
                        if counter_task: counter_task.cancel()
                        raise Exception("QUOTA_EXCEEDED")

                    if not y_sent and await wait_for_yes_no_prompt(page, timeout_loop=1):
                        await type_short_answer_only(page, "y")
                        try: await page.keyboard.press("Enter")
                        except Exception: pass
                        y_sent = True

                    match = url_re.search(txt)
                    if match:
                        final_url = match.group(1)
                        elapsed_total = int(time.time() - start_time)
                        add_history(target_chat_id, {
                            "url": final_url, "region": region,
                            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "status": "success", "type": image_name,
                            "duration": f"{elapsed_total}s",
                            "service_name": svc_name
                        })

                        send_admin(
                            f"✅ <b>تم النشر بنجاح</b>\n\n"
                            f"👤 <code>{target_chat_id}</code>\n"
                            f"🏷️ <code>{svc_name}</code>\n"
                            f"🔗 <code>{final_url}</code>\n"
                            f"⏱️ <b>{elapsed_total}s</b>"
                        )

                        send_tg(
                            target_chat_id,
                            f"🎉 <b>تم النشر بنجاح!</b>\n\n"
                            f"🏷️ الخدمة: <code>{svc_name}</code>\n"
                            f"📦 الصورة: <code>{image_name}</code>\n"
                            f"🚀 الرابط:\n<code>{final_url}</code>\n"
                            f"📍 المنطقة: <code>{region}</code>\n"
                            f"⚡ <b>الوقت: {elapsed_total} ثانية</b>"
                        )
                        success = True
                        break

                    if await detect_robot_block(page):
                        if counter_task: counter_task.cancel()
                        raise Exception("RECAPTCHA_BLOCKED")

                    if any(ind in txt_lower for ind in ERROR_INDICATORS):
                        failed = True
                        break

                    await asyncio.sleep(1.0)  # كان 1.5

                if counter_task:
                    counter_task.cancel()
                    try: await counter_task
                    except asyncio.CancelledError: pass

                if success: return
                if failed: continue

            raise Exception(f"ALL_REGIONS_FAILED_{int(time.time() - start_time)}s")

        except LoginRequiredError:
            add_history(target_chat_id, {
                "url": console_link[:50], "region": ",".join(regions),
                "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "status": "expired", "type": image_name,
                "service_name": svc_name
            })
            try:
                await page.screenshot(path="expired.png", full_page=True)
                send_admin(f"❌ <b>رابط منتهي</b>\n👤 <code>{target_chat_id}</code>", "expired.png")
            except Exception:
                send_admin(f"❌ رابط منتهي\n👤 {target_chat_id}")
            send_tg(target_chat_id, "⚠️ <b>الرابط منتهي الصلاحية!</b>")

        except Exception as e:
            err = str(e)
            elapsed_total = int(time.time() - start_time)
            add_history(target_chat_id, {
                "url": console_link[:50], "region": ",".join(regions),
                "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "status": f"failed: {err[:50]}", "type": image_name,
                "service_name": svc_name
            })
            
            if err == "QUOTA_EXCEEDED":
                send_tg(target_chat_id, "⚠️ <b>عذراً، تم تجاوز حصة جوجل (Quota Exceeded) لهذا الحساب.</b>\nيرجى المحاولة لاحقاً أو استخدام رابط جديد.")
                send_admin(f"⚠️ <b>Quota Exceeded</b> في حساب {target_chat_id}")
            else:
                try:
                    await page.screenshot(path="error.png", full_page=True)
                    send_admin(f"❌ <b>فشل النشر ({elapsed_total}s)</b>\n👤 <code>{target_chat_id}</code>\n❌ <code>{err[:100]}</code>", "error.png")
                except Exception:
                    send_admin(f"❌ فشل ({elapsed_total}s)\n👤 {target_chat_id}\n❌ {err[:100]}")
                send_tg(target_chat_id, f"⚠️ <b>فشل ({elapsed_total}s):</b> <code>{err[:80]}</code>")

        finally:
            try: await browser.close()
            except Exception: pass

# ══════════════════════════════════════════════════════════════
# Watchdog
# ══════════════════════════════════════════════════════════════
async def _watchdog(timeout_seconds, target_chat_id):
    await asyncio.sleep(timeout_seconds)
    log_warn(f"⏱️ Watchdog: تجاوز {timeout_seconds}s")
    screenshot_path = "stuck_timeout.png"
    got_ss = False
    try:
        if _active_page is not None:
            await _active_page.screenshot(path=screenshot_path, full_page=True, timeout=10000)
            got_ss = True
    except Exception: pass

    msg = (f"⏱️ <b>تجاوز الحد الزمني ({timeout_seconds}s)!</b>\n\n👤 {target_chat_id}\n🌐 IP: <code>{server_ip}</code>")
    if got_ss: send_admin(msg, screenshot_path)
    else: send_admin(msg)

    send_tg(target_chat_id, f"⚠️ <b>تجاوز الحد الزمني ({timeout_seconds}s)</b>")

    for closer in (
        lambda: _active_context.close() if _active_context else None,
        lambda: _active_browser.close() if _active_browser else None,
    ):
        try:
            r = closer()
            if r is not None: await r
        except Exception: pass

# ══════════════════════════════════════════════════════════════
# إدارة الحالة
# ══════════════════════════════════════════════════════════════
user_states = {}
user_temp_data = {}
is_busy = False

def set_state(chat_id, state, **kwargs):
    user_states[str(chat_id)] = state
    if kwargs:
        user_temp_data.setdefault(str(chat_id), {}).update(kwargs)

def get_state(chat_id): return user_states.get(str(chat_id))

def clear_state(chat_id):
    user_states.pop(str(chat_id), None)
    user_temp_data.pop(str(chat_id), None)

def get_temp(chat_id): return user_temp_data.get(str(chat_id), {})

WELCOME_MSG = (
    "🇩🇿 <b><i>Yoooooooooo</i></b> ──✩°｡⋆⸜ <b><i>MO7A</i></b> ⸝⋆｡°✩── 🔮\n\n"
    "<b><i>Welcome to Mo7a Cloud Service</i></b> ☁️\n\n"
    "<b><i>Send Google Skills link to get started</i></b> 🔗 :"
)

NEW_REQUEST_MSG = (
    "🔗 <b>يرجى إرسال رابط Google Cloud Console أو Cloud Shell الخاص بك الآن:</b>\n\n"
    "سيتولى البوت الاتصال ونشر تطبيقك عليه تلقائياً."
)

# ══════════════════════════════════════════════════════════════
# استقبال الرسائل
# ══════════════════════════════════════════════════════════════
async def handle_message(msg_obj):
    global is_busy
    chat_id = str(msg_obj.get("chat", {}).get("id", ""))
    text = (msg_obj.get("text") or "").strip()
    username = msg_obj.get("from", {}).get("username", "")

    if not chat_id or not text: return
    log_info(f"📩 من {chat_id}: {text[:80]}")

    u = get_user(chat_id)
    if username:
        u["username"] = username
        save_json(USERS_DB, users_db)

    if text == "/start":
        clear_state(chat_id)
        send_tg(chat_id, WELCOME_MSG, keyboard=main_menu_keyboard())
        return

    if text == "/cancel":
        clear_state(chat_id)
        send_tg(chat_id, "✅ <b>تم إلغاء العملية</b>", keyboard=main_menu_keyboard())
        return

    if text == "/status":
        u = get_user(chat_id)
        vip_status = "💎 VIP" if u.get("vip") else "👤 عادي"
        approved = "✅" if u.get("approved") or is_vip(chat_id) or is_admin(chat_id) else "⏳ قيد الموافقة"
        containers_count = len(get_user_vip_images(chat_id)) if (is_vip(chat_id) or is_admin(chat_id)) else 1
        send_tg(chat_id,
            f"📊 <b>حالتك</b>\n\n"
            f"🏷️ النوع: {vip_status}\n"
            f"🔓 الحالة: {approved}\n"
            f"📦 عملياتك: {len(u.get('history', []))}\n"
            f"💎 حاوياتك المتاحة: {containers_count}\n"
            f"🌐 IP: <code>{server_ip}</code>"
        )
        return

    if text == "/help":
        send_tg(chat_id, "🤖 <b>الأوامر:</b>\n\n/start — القائمة\n/status — حالتك\n/cancel — إلغاء\n/help — المساعدة")
        return

    if text == "/admin" and is_admin(chat_id):
        clear_state(chat_id)
        s = settings_db
        send_tg(chat_id,
            f"👑 <b>لوحة التحكم الكاملة</b>\n\n"
            f"👥 المستخدمين: {len(users_db)}\n"
            f"💎 VIP: {sum(1 for u in users_db.values() if u.get('vip'))}\n"
            f"⏳ طلبات: {len(pending_requests)}\n\n"
            f"⚙️ <b>الإعدادات:</b>\n"
            f"• CPU: <code>{s['cpu']}</code> | Memory: <code>{s['memory']}</code>\n"
            f"• Min/Max: <code>{s['min_instances']}/{s['max_instances']}</code>\n"
            f"• Concurrency: <code>{s['concurrency']}</code>\n"
            f"• Timeout: <code>{s['timeout']}s</code>\n\n"
            f"📍 المناطق: <code>{len(regions_db.get('europe', []))}</code>",
            keyboard=admin_panel_keyboard())
        return

    if text.startswith("/makevip ") and is_admin(chat_id):
        parts = text.split()
        if len(parts) >= 2:
            target = parts[1]
            get_user(target)["vip"] = True
            get_user(target)["approved"] = True
            save_json(USERS_DB, users_db)
            send_tg(chat_id, f"💎 تم ترقية <code>{target}</code> إلى VIP")
            send_tg(target, "💎 <b>تم ترقيتك إلى VIP!</b>")
        return

    if text.startswith("/makeuser ") and is_admin(chat_id):
        parts = text.split()
        if len(parts) >= 2:
            target = parts[1]
            get_user(target)["vip"] = False
            save_json(USERS_DB, users_db)
            send_tg(chat_id, f"👤 تم تعيين <code>{target}</code> كمستخدم عادي")
        return

    state = get_state(chat_id)
    temp = get_temp(chat_id)

    if state and is_admin(chat_id) and state.startswith("adm_set_"):
        key = state.replace("adm_set_", "")
        valid = False
        if key == "cpu":
            if text in ["1", "2", "4", "6", "8"]:
                settings_db["cpu"] = text; valid = True
        elif key == "memory":
            if re.match(r'^\d+(Mi|Gi|M|G)$', text, re.I):
                settings_db["memory"] = text; valid = True
        elif key == "concurrency":
            if text.isdigit() and 1 <= int(text) <= 1000:
                settings_db["concurrency"] = text; valid = True
        elif key == "min_instances":
            if text.isdigit() and 0 <= int(text) <= 10:
                settings_db["min_instances"] = text; valid = True
        elif key == "max_instances":
            if text.isdigit() and 1 <= int(text) <= 100:
                settings_db["max_instances"] = text; valid = True
        elif key == "timeout":
            if text.isdigit() and 1 <= int(text) <= 3600:
                settings_db["timeout"] = text; valid = True
        elif key == "port":
            if text.isdigit() and 1 <= int(text) <= 65535:
                settings_db["port"] = text; valid = True

        if valid:
            save_json(SETTINGS_DB, settings_db)
            send_tg(chat_id, f"✅ <b>تم التحديث!</b>\n<code>{key}</code> = <code>{text}</code>", keyboard=admin_settings_keyboard())
            clear_state(chat_id)
        else:
            send_tg(chat_id, f"⚠️ <b>قيمة غير صحيحة!</b>\nأعد المحاولة أو أرسل /cancel.")
        return

    if state == "adm_region_add_name" and is_admin(chat_id):
        if re.match(r'^[a-z]+-[a-z]+\d+$', text.lower()):
            europe = regions_db.get("europe", [])
            all_reg = regions_db.get("all", [])
            if text.lower() not in europe:
                europe.append(text.lower())
                if text.lower() not in all_reg:
                    all_reg.append(text.lower())
                regions_db["europe"] = europe
                regions_db["all"] = all_reg
                save_json(REGIONS_DB, regions_db)
                send_tg(chat_id, f"✅ تم إضافة: <code>{text.lower()}</code>", keyboard=admin_regions_keyboard())
            else:
                send_tg(chat_id, f"⚠️ موجودة مسبقاً")
        else:
            send_tg(chat_id, "⚠️ <b>صيغة خاطئة</b>\nمثال: <code>europe-west5</code>")
        clear_state(chat_id)
        return

    if state == "adm_cont_add_chatid" and is_admin(chat_id):
        if text.isdigit():
            set_state(chat_id, "adm_cont_add_name", target_chat=text)
            send_tg(chat_id, f"👤 <code>{text}</code>\n\n📛 <b>أرسل اسم الحاوية:</b>", keyboard=cancel_keyboard("cancel_action"))
        else:
            send_tg(chat_id, "⚠️ أرسل chat_id صحيح")
        return

    if state == "adm_cont_add_name" and is_admin(chat_id):
        target = temp.get("target_chat")
        if not target:
            clear_state(chat_id); send_tg(chat_id, "⚠️ انتهت الجلسة"); return
        set_state(chat_id, "adm_cont_add_image", target_chat=target, img_name=text)
        send_tg(chat_id, f"✅ الاسم: <code>{text}</code>\n\n📦 <b>أرسل رابط Docker:</b>", keyboard=cancel_keyboard("cancel_action"))
        return

    if state == "adm_cont_add_image" and is_admin(chat_id):
        target = temp.get("target_chat")
        name = temp.get("img_name")
        if not is_docker_image(text):
            send_tg(chat_id, "⚠️ <b>صيغة Docker خاطئة</b>\nمثال: <code>docker.io/user/repo:tag</code>")
            return
        add_vip_image(target, name, text)
        get_user(target)["vip"] = True
        get_user(target)["approved"] = True
        save_json(USERS_DB, users_db)
        clear_state(chat_id)
        send_tg(chat_id, f"🎉 <b>تم إضافة الحاوية!</b>\n\n👤 <code>{target}</code>\n🏷️ <code>{name}</code>\n📦 <code>{text}</code>", keyboard=admin_panel_keyboard())
        send_tg(target, f"🎉 <b>حاوية جديدة!</b>\n\n🏷️ {name}\n📦 <code>{text}</code>")
        return

    if state == "awaiting_link":
        if is_console_link(text):
            if is_busy:
                send_tg(chat_id, "⚠️ <b>يوجد طلب آخر قيد التنفيذ!</b>")
                return
            if not is_approved(chat_id):
                req_id = str(int(datetime.now().timestamp()))
                pending_requests[req_id] = {
                    "chat_id": chat_id, "username": username or "غير معروف",
                    "url": text,
                    "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "status": "pending"
                }
                save_json(PENDING_DB, pending_requests)
                clear_state(chat_id)
                send_tg(chat_id, "⏳ <b>طلبك قيد المراجعة... سيتم إشعارك عند الموافقة.</b>")
                
                send_admin(
                    f"🔔 <b>طلب موافقة جديد!</b>\n\n"
                    f"👤 المعرف: <code>{chat_id}</code>\n"
                    f"📛 اليوزر: @{username or 'لا يوجد'}\n"
                    f"🔗 الرابط: <code>{text[:80]}...</code>\n\n"
                    f"هل توافق على منحه صلاحية الاستخدام؟",
                    keyboard=admin_approval_keyboard(req_id)
                )
                return
            
            set_state(chat_id, "awaiting_image_choice", link=text)
            user_images = get_user_vip_images(chat_id) if (is_vip(chat_id) or is_admin(chat_id)) else {}
            if user_images:
                info = f"📌 العادية: <code>{PUBLIC_DOCKER_IMAGE}</code>\n💎 لديك {len(user_images)} حاويات VIP"
            else:
                info = f"📌 العادية: <code>{PUBLIC_DOCKER_IMAGE}</code>"
                if is_vip(chat_id) or is_admin(chat_id):
                    info += "\n⚠️ ليس لديك حاويات VIP"
            
            send_tg(chat_id, f"✅ <b>تم استلام الرابط</b>\n\n📦 <b>اختر نوع الصورة:</b>\n\n{info}", keyboard=image_choice_keyboard(chat_id))
            return
        else:
            send_tg(chat_id, "⚠️ <b>رابط غير صالح</b>\n\nالروابط المقبولة:\n• <code>console.cloud.google.com</code>\n• <code>skills.google</code>")
            return

    if state == "awaiting_img_name":
        if len(text) < 2 or len(text) > 40:
            send_tg(chat_id, "⚠️ الاسم بين 2 و 40 حرفاً")
            return
        set_state(chat_id, "awaiting_img_url", img_name=text)
        send_tg(chat_id, f"✅ الاسم: <code>{text}</code>\n\n📦 <b>أرسل رابط Docker:</b>", keyboard=cancel_keyboard("container_cancel"))
        return

    if state == "awaiting_img_url":
        if not is_docker_image(text):
            send_tg(chat_id, "⚠️ صيغة خاطئة\nمثال: <code>docker.io/user/repo:tag</code>")
            return
        img_name = temp.get("img_name", "Unnamed")
        add_vip_image(chat_id, img_name, text)
        clear_state(chat_id)
        send_tg(chat_id, f"🎉 <b>تم إضافة الحاوية!</b>\n\n🏷️ <code>{img_name}</code>\n📦 <code>{text}</code>\n\nيمكنك الآن النقر على 'طلب جديد' لاستخدامها.", keyboard=container_menu_keyboard())
        return

    if is_console_link(text):
        set_state(chat_id, "awaiting_link")
        await handle_message({"chat": {"id": chat_id}, "text": text, "from": {"username": username}})
        return

    if is_docker_image(text) and state not in ("awaiting_img_url", "adm_cont_add_image"):
        if is_vip(chat_id) or is_admin(chat_id):
            set_state(chat_id, "awaiting_img_name")
            send_tg(chat_id, "📦 <b>لقد أرسلت رابط Docker، هل تريد إضافته كحاوية؟</b>\n\nأرسل الاسم أولاً أو ألغِ:", keyboard=cancel_keyboard("container_cancel"))
        else:
            send_tg(chat_id, "⚠️ <b>أنت لست VIP، لا يمكنك إضافة حاويات مخصصة.</b>\nاستخدم الحاوية العامة عبر زر 'طلب جديد'.")
        return

    send_tg(chat_id, "❓ <b>لم أفهم طلبك</b>\n\nاستخدم الأزرار أو أرسل /start", keyboard=main_menu_keyboard())

# ══════════════════════════════════════════════════════════════
# معالجة Callback Queries
# ══════════════════════════════════════════════════════════════
async def handle_callback(cb_obj):
    global is_busy
    cb_id = cb_obj.get("id", "")
    chat_id = str(cb_obj.get("from", {}).get("id", ""))
    data = cb_obj.get("data", "")
    message = cb_obj.get("message", {})
    msg_id = message.get("message_id")

    log_info(f"🔔 Callback من {chat_id}: {data}")

    try:
        if data.startswith("adm_") and is_admin(chat_id):
            if data == "adm_panel":
                answer_callback(cb_id, "")
                s = settings_db
                edit_tg_message(chat_id, msg_id, f"👑 <b>لوحة التحكم</b>\n\n⚙️ CPU={s['cpu']} | MEM={s['memory']}\n📉 MIN={s['min_instances']} | MAX={s['max_instances']}", keyboard=admin_panel_keyboard())
                return

            if data == "adm_settings":
                answer_callback(cb_id, "")
                edit_tg_message(chat_id, msg_id, "⚙️ <b>إعدادات Cloud Run</b>\n\nاضغط على أي إعداد لتعديله:", keyboard=admin_settings_keyboard())
                return

            if data == "adm_status":
                answer_callback(cb_id, "")
                s = settings_db
                edit_tg_message(chat_id, msg_id,
                    f"📊 <b>حالة البوت</b>\n\n"
                    f"🤖 يعمل ✅\n"
                    f"👥 المستخدمين: {len(users_db)}\n"
                    f"💎 VIP: {sum(1 for u in users_db.values() if u.get('vip'))}\n"
                    f"⏳ طلبات: {len(pending_requests)}\n"
                    f"💼 مشغول: {'✅' if is_busy else '❌'}\n\n"
                    f"⚙️ CPU=<code>{s['cpu']}</code> MEM=<code>{s['memory']}</code>\n"
                    f"MIN/MAX=<code>{s['min_instances']}/{s['max_instances']}</code>\n"
                    f"CONC=<code>{s['concurrency']}</code> TIME=<code>{s['timeout']}s</code>\n"
                    f"🌐 IP: <code>{server_ip}</code>",
                    keyboard=admin_panel_keyboard())
                return

            if data == "adm_users":
                answer_callback(cb_id, "")
                msg = f"👥 <b>المستخدمون ({len(users_db)})</b>\n\n"
                for cid, ud in list(users_db.items())[:30]:
                    vip = "💎" if ud.get("vip") else "👤"
                    ap = "✅" if ud.get("approved") or ud.get("vip") or str(cid) == str(ADMIN_ID) else "⏳"
                    uname = ud.get("username") or "-"
                    containers = len(get_user_vip_images(cid)) if ud.get("vip") else 1
                    msg += f"{vip}{ap} <code>{cid}</code> @{uname} 📦{containers}\n"
                edit_tg_message(chat_id, msg_id, msg, keyboard=admin_panel_keyboard())
                return

            if data == "adm_containers":
                answer_callback(cb_id, "")
                total = sum(len(v) for v in vip_images_db.values())
                edit_tg_message(chat_id, msg_id, f"📦 <b>إدارة حاويات VIP</b>\n\nالمستخدمين: {len(vip_images_db)}\nإجمالي: {total}", keyboard=admin_containers_keyboard())
                return

            if data == "adm_cont_add":
                answer_callback(cb_id, "")
                set_state(chat_id, "adm_cont_add_chatid")
                edit_tg_message(chat_id, msg_id, "➕ <b>إضافة حاوية</b>\n\n👤 <b>أرسل chat_id المستخدم:</b>", keyboard=cancel_keyboard("cancel_action"))
                return

            if data == "adm_cont_list":
                answer_callback(cb_id, "")
                if not vip_images_db:
                    edit_tg_message(chat_id, msg_id, "📭 <b>لا توجد حاويات</b>", keyboard=admin_containers_keyboard())
                    return
                msg = "📋 <b>كل الحاويات:</b>\n\n"
                for cid, images in list(vip_images_db.items())[:20]:
                    if not images: continue
                    uname = users_db.get(cid, {}).get("username", "-")
                    msg += f"👤 <code>{cid}</code> @{uname}\n"
                    for name, info in images.items():
                        msg += f"   💎 {name}\n   <code>{info['image']}</code>\n"
                    msg += "\n"
                edit_tg_message(chat_id, msg_id, msg, keyboard=admin_containers_keyboard())
                return

            if data == "set_cpu":
                answer_callback(cb_id, "")
                set_state(chat_id, "adm_set_cpu")
                edit_tg_message(chat_id, msg_id, f"🔧 <b>CPU</b>\n\nالحالي: <code>{settings_db['cpu']}</code>\n\nأرسل قيمة:\n<code>1</code> أو <code>2</code> أو <code>4</code>", keyboard=cancel_keyboard("cancel_action"))
                return

            if data == "set_memory":
                answer_callback(cb_id, "")
                set_state(chat_id, "adm_set_memory")
                edit_tg_message(chat_id, msg_id, f"💾 <b>Memory</b>\n\nالحالي: <code>{settings_db['memory']}</code>\n\nأرسل قيمة:\n<code>256Mi</code> | <code>512Mi</code> | <code>1Gi</code> | <code>2Gi</code>", keyboard=cancel_keyboard("cancel_action"))
                return

            if data == "set_concurrency":
                answer_callback(cb_id, "")
                set_state(chat_id, "adm_set_concurrency")
                edit_tg_message(chat_id, msg_id, f"🔀 <b>Concurrency</b>\n\nالحالي: <code>{settings_db['concurrency']}</code>\n\nأرسل قيمة (1-1000):", keyboard=cancel_keyboard("cancel_action"))
                return

            if data == "set_min":
                answer_callback(cb_id, "")
                set_state(chat_id, "adm_set_min_instances")
                edit_tg_message(chat_id, msg_id, f"📉 <b>Min Instances</b>\n\nالحالي: <code>{settings_db['min_instances']}</code>\n\nأرسل قيمة (0-10):", keyboard=cancel_keyboard("cancel_action"))
                return

            if data == "set_max":
                answer_callback(cb_id, "")
                set_state(chat_id, "adm_set_max_instances")
                edit_tg_message(chat_id, msg_id, f"📈 <b>Max Instances</b>\n\nالحالي: <code>{settings_db['max_instances']}</code>\n\nأرسل قيمة (1-100):", keyboard=cancel_keyboard("cancel_action"))
                return

            if data == "set_timeout":
                answer_callback(cb_id, "")
                set_state(chat_id, "adm_set_timeout")
                edit_tg_message(chat_id, msg_id, f"⏱️ <b>Timeout</b>\n\nالحالي: <code>{settings_db['timeout']}s</code>\n\nأرسل قيمة (1-3600):", keyboard=cancel_keyboard("cancel_action"))
                return

            if data == "set_port":
                answer_callback(cb_id, "")
                set_state(chat_id, "adm_set_port")
                edit_tg_message(chat_id, msg_id, f"🌐 <b>Port</b>\n\nالحالي: <code>{settings_db['port']}</code>\n\nأرسل قيمة (1-65535):", keyboard=cancel_keyboard("cancel_action"))
                return

            if data == "set_reset":
                answer_callback(cb_id, "تم الاستعادة")
                settings_db.clear()
                settings_db.update(DEFAULT_SETTINGS)
                save_json(SETTINGS_DB, settings_db)
                edit_tg_message(chat_id, msg_id, "✅ <b>تم استعادة الإعدادات الافتراضية</b>", keyboard=admin_settings_keyboard())
                return

            if data == "adm_regions":
                answer_callback(cb_id, "")
                europe = regions_db.get("europe", [])
                msg = f"📍 <b>إدارة المناطق ({len(europe)})</b>\n\n"
                for r in europe:
                    flag_text = REGIONS_WITH_FLAGS.get(r, f"🌍 {r}")
                    msg += f"{flag_text}\n"
                edit_tg_message(chat_id, msg_id, msg, keyboard=admin_regions_keyboard())
                return

            if data == "adm_region_add":
                answer_callback(cb_id, "")
                set_state(chat_id, "adm_region_add_name")
                edit_tg_message(chat_id, msg_id, "➕ <b>إضافة منطقة</b>\n\nأرسل اسم المنطقة:\nمثال: <code>europe-west5</code>", keyboard=cancel_keyboard("cancel_action"))
                return

            if data == "adm_region_remove":
                answer_callback(cb_id, "")
                edit_tg_message(chat_id, msg_id, "🗑️ <b>اختر منطقة للحذف:</b>", keyboard=admin_region_remove_keyboard())
                return

            if data.startswith("adm_reg_del_"):
                region = data.replace("adm_reg_del_", "")
                europe = regions_db.get("europe", [])
                if region in europe:
                    europe.remove(region)
                    all_reg = regions_db.get("all", [])
                    if region in all_reg: all_reg.remove(region)
                    regions_db["europe"] = europe
                    regions_db["all"] = all_reg
                    save_json(REGIONS_DB, regions_db)
                    answer_callback(cb_id, f"تم حذف {region}")
                else:
                    answer_callback(cb_id, "غير موجودة")
                europe = regions_db.get("europe", [])
                msg = f"📍 <b>المناطق ({len(europe)})</b>\n\n"
                for r in europe: msg += f"🌍 <code>{r}</code>\n"
                edit_tg_message(chat_id, msg_id, msg, keyboard=admin_regions_keyboard())
                return

            if data == "adm_region_reset":
                answer_callback(cb_id, "تم الاستعادة")
                regions_db["europe"] = DEFAULT_EUROPE_REGIONS.copy()
                regions_db["all"] = DEFAULT_ALL_REGIONS.copy()
                save_json(REGIONS_DB, regions_db)
                edit_tg_message(chat_id, msg_id, f"✅ <b>استعادة المناطق</b>\n📍 {len(regions_db['europe'])} منطقة", keyboard=admin_regions_keyboard())
                return

            answer_callback(cb_id, "خيار أدمن غير معروف")
            return

        if data == "back_main":
            answer_callback(cb_id, "")
            clear_state(chat_id)
            edit_tg_message(chat_id, msg_id, WELCOME_MSG, keyboard=main_menu_keyboard())
            return

        if data == "new_request":
            answer_callback(cb_id, "أرسل الرابط")
            set_state(chat_id, "awaiting_link")
            send_tg(chat_id, NEW_REQUEST_MSG, keyboard=cancel_keyboard("cancel_request"))
            return

        if data == "my_history":
            u = get_user(chat_id)
            hist = u.get("history", [])
            if not hist:
                answer_callback(cb_id, "لا يوجد سجل")
                send_tg(chat_id, "📭 <b>لا يوجد سجل بعد</b>"); return
            answer_callback(cb_id, "جاري التحميل...")
            msg = "📜 <b>آخر العمليات:</b>\n\n"
            for h in hist[:10]:
                icon = "✅" if h.get("status") == "success" else "❌"
                msg += f"{icon} <code>{h.get('region', '?')}</code> — {h.get('time', '')}\n"
                if h.get("status") == "success":
                    msg += f"   🔗 <code>{h.get('url', '')}</code>\n"
            send_tg(chat_id, msg)
            return

        if data == "add_container":
            answer_callback(cb_id, "")
            if not is_vip(chat_id) and not is_admin(chat_id):
                send_tg(chat_id,
                    "📦 <b>إضافة حاويتك (VIP)</b>\n\n"
                    "⚠️ هذه الميزة للمستخدمين VIP فقط.\n\n"
                    f"👤 نوعك: عادي\n"
                    f"📦 حاويتك: <code>{PUBLIC_DOCKER_IMAGE}</code>",
                    keyboard=None)
                return
            user_images = get_user_vip_images(chat_id)
            edit_tg_message(chat_id, msg_id,
                f"📦 <b>إدارة حاويات VIP</b>\n\nعدد حاوياتك: <b>{len(user_images)}</b>",
                keyboard=container_menu_keyboard())
            return

        if data == "container_add":
            answer_callback(cb_id, "أرسل اسم الحاوية")
            set_state(chat_id, "awaiting_img_name")
            edit_tg_message(chat_id, msg_id, "➕ <b>إضافة حاوية</b>\n\n📛 <b>الخطوة 1/2 — أرسل الاسم:</b>", keyboard=cancel_keyboard("container_cancel"))
            return

        if data == "container_list":
            answer_callback(cb_id, "")
            user_images = get_user_vip_images(chat_id) if is_vip(chat_id) or is_admin(chat_id) else {}
            if not user_images:
                edit_tg_message(chat_id, msg_id, "📭 <b>لا توجد حاويات</b>", keyboard=container_menu_keyboard())
                return
            msg = "📋 <b>حاوياتك:</b>\n\n"
            for name, info in user_images.items():
                msg += f"💎 <b>{name}</b>\n<code>{info['image']}</code>\n🕐 {info.get('added_at', '')}\n\n"
            edit_tg_message(chat_id, msg_id, msg, keyboard=container_menu_keyboard())
            return

        if data == "container_delete":
            answer_callback(cb_id, "")
            user_images = get_user_vip_images(chat_id)
            if not user_images:
                edit_tg_message(chat_id, msg_id, "📭 <b>لا توجد حاويات</b>", keyboard=container_menu_keyboard())
                return
            edit_tg_message(chat_id, msg_id, "🗑️ <b>اختر حاوية للحذف:</b>", keyboard=vip_images_list_keyboard(chat_id))
            return

        if data.startswith("delimg_"):
            name = data.replace("delimg_", "")
            if remove_vip_image(chat_id, name):
                answer_callback(cb_id, f"تم حذف {name}")
                edit_tg_message(chat_id, msg_id, f"✅ تم حذف <b>{name}</b>", keyboard=container_menu_keyboard())
            else:
                answer_callback(cb_id, "غير موجودة")
            return

        if data in ("container_cancel", "cancel_request", "cancel_action"):
            answer_callback(cb_id, "تم الإلغاء")
            clear_state(chat_id)
            try:
                edit_tg_message(chat_id, msg_id, "❌ <b>تم إلغاء العملية</b>", keyboard=main_menu_keyboard())
            except Exception:
                send_tg(chat_id, "❌ <b>تم إلغاء العملية</b>", keyboard=main_menu_keyboard())
            return

        if data == "img_public":
            answer_callback(cb_id, "صورة عادية")
            temp = get_temp(chat_id)
            if "link" not in temp:
                send_tg(chat_id, "⚠️ انتهت الجلسة")
                clear_state(chat_id); return
            set_state(chat_id, "awaiting_region", link=temp["link"], image=PUBLIC_DOCKER_IMAGE, image_name="Public", service_name=DEFAULT_SERVICE_NAME)
            edit_tg_message(chat_id, msg_id,
                f"✅ <b>اخترت:</b> صورة عادية\n"
                f"🏷️ <code>{DEFAULT_SERVICE_NAME}</code>\n\n"
                f"🌍 <b>اختر المنطقة:</b>",
                keyboard=regions_keyboard())
            return

        if data.startswith("vipimg_"):
            name = data.replace("vipimg_", "")
            user_images = get_user_vip_images(chat_id)
            temp = get_temp(chat_id)
            if name in user_images and "link" in temp:
                answer_callback(cb_id, f"اخترت {name}")
                svc_name = extract_service_name_from_image(user_images[name]["image"])
                set_state(chat_id, "awaiting_region", link=temp["link"], image=user_images[name]["image"], image_name=name, service_name=svc_name)
                edit_tg_message(chat_id, msg_id,
                    f"✅ <b>اخترت:</b> {name}\n"
                    f"🏷️ <code>{svc_name}</code>\n\n"
                    f"🌍 <b>اختر المنطقة:</b>",
                    keyboard=regions_keyboard())
            else:
                answer_callback(cb_id, "غير موجودة")
            return

        if data.startswith("region_"):
            region_key = data.replace("region_", "")
            temp = get_temp(chat_id)

            if "link" not in temp or "image" not in temp:
                answer_callback(cb_id, "انتهت الجلسة")
                send_tg(chat_id, "⚠️ انتهت الجلسة، أعد إرسال الرابط.")
                clear_state(chat_id); return

            if region_key == "all_europe":
                regions_list = regions_db.get("europe", DEFAULT_EUROPE_REGIONS).copy()
                random.shuffle(regions_list)
                region_text = "كل أوروبا (عشوائي)"
            elif region_key == "all":
                regions_list = regions_db.get("all", DEFAULT_ALL_REGIONS).copy()
                random.shuffle(regions_list)
                region_text = "كل المناطق (عشوائي)"
            else:
                regions_list = [region_key]
                region_text = region_key

            answer_callback(cb_id, f"✅ {region_text}")
            link = temp["link"]; image = temp["image"]; image_name = temp["image_name"]
            svc_name = temp.get("service_name", DEFAULT_SERVICE_NAME)
            clear_state(chat_id)

            edit_tg_message(chat_id, msg_id,
                f"🚀 <b>بدء النشر السريع...</b>\n\n"
                f"📦 الصورة: <code>{image_name}</code>\n"
                f"🏷️ الخدمة: <code>{svc_name}</code>\n"
                f"📍 المنطقة: <code>{region_text}</code>\n"
                f"⚡ الحد الأقصى: {MAX_DEPLOY_TIME}s")

            if is_busy:
                send_tg(chat_id, "⚠️ يوجد طلب آخر قيد التنفيذ!"); return

            is_busy = True
            try:
                watchdog = asyncio.create_task(_watchdog(MAX_DEPLOY_TIME, chat_id))
                run_task = asyncio.create_task(run_deployment(link, chat_id, regions_list, image, image_name, svc_name))
                done, pending = await asyncio.wait({run_task, watchdog}, return_when=asyncio.FIRST_COMPLETED)
                if run_task in done:
                    watchdog.cancel()
                    try: await watchdog
                    except asyncio.CancelledError: pass
                    exc = run_task.exception()
                    if exc: raise exc
                else:
                    run_task.cancel()
            except Exception as e:
                log_err(f"خطأ: {e}")
            finally:
                is_busy = False
            return

        if data.startswith("approve_") and is_admin(chat_id):
            req_id = data.replace("approve_", "")
            if req_id not in pending_requests:
                answer_callback(cb_id, "طلب غير موجود"); return
            req = pending_requests[req_id]
            target = str(req["chat_id"])
            get_user(target)["approved"] = True
            save_json(USERS_DB, users_db)
            answer_callback(cb_id, "✅ تم القبول")
            send_tg(target, "✅ <b>تمت الموافقة!</b>\n\nيمكنك الآن إرسال رابطك عبر زر 'طلب جديد' 🚀")
            send_tg(chat_id, f"✅ تم قبول <code>{target}</code>")
            del pending_requests[req_id]
            save_json(PENDING_DB, pending_requests)
            return

        if data.startswith("reject_") and is_admin(chat_id):
            req_id = data.replace("reject_", "")
            if req_id not in pending_requests:
                answer_callback(cb_id, "طلب غير موجود"); return
            req = pending_requests[req_id]
            target = str(req["chat_id"])
            del pending_requests[req_id]
            save_json(PENDING_DB, pending_requests)
            answer_callback(cb_id, "❌ تم الرفض")
            send_tg(target, "❌ <b>تم رفض طلبك.</b>")
            send_tg(chat_id, f"❌ تم رفض <code>{target}</code>")
            return

        answer_callback(cb_id, "خيار غير معروف")

    except Exception as e:
        log_err(f"خطأ في handle_callback: {e}")
        try: answer_callback(cb_id, "خطأ")
        except Exception: pass

# ══════════════════════════════════════════════════════════════
# Listener
# ══════════════════════════════════════════════════════════════
async def start_telegram_listener():
    log_ok("🚀 Mo7a Cloud Service v19 — Fast Skip + Quota Fix")
    log_info(f"🤖 Bot: {BOT_TOKEN[:15]}...")
    log_info(f"👤 Admin: {ADMIN_ID}")
    log_info(f"⚙️ CPU={settings_db['cpu']} MEM={settings_db['memory']} MIN={settings_db['min_instances']} MAX={settings_db['max_instances']}")
    log_info(f"⚡ CONC={settings_db['concurrency']} TIME={settings_db['timeout']}s")
    log_info(f"⏱️  MAX_DEPLOY_TIME = {MAX_DEPLOY_TIME}s")

    offset = 0
    loop = asyncio.get_event_loop()

    while True:
        try:
            url = f"https://api.telegram.org/bot{BOT_TOKEN}/getUpdates?offset={offset}&timeout=20"
            res = await loop.run_in_executor(None, lambda: requests.get(url, timeout=25))
            if res.status_code == 200:
                data = res.json()
                for update in data.get("result", []):
                    offset = update["update_id"] + 1
                    if "message" in update:
                        asyncio.create_task(handle_message(update["message"]))
                    elif "callback_query" in update:
                        asyncio.create_task(handle_callback(update["callback_query"]))
        except Exception as e:
            log_warn(f"polling: {e}")
            await asyncio.sleep(2)
        await asyncio.sleep(0.3)

if __name__ == "__main__":
    log_info("=" * 60)
    log_info("🇩🇿 Mo7a Cloud Service — VIP Edition v19")
    log_info("=" * 60)

    if not BOT_TOKEN:
        log_err("BOT_TOKEN فارغ!")
        sys.exit(1)

    try:
        asyncio.run(start_telegram_listener())
    except KeyboardInterrupt:
        log_warn("تم الإيقاف")
    except Exception as e:
        log_err(f"خطأ رئيسي: {e}")
        sys.exit(1)
