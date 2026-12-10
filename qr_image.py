import asyncio
import logging
from io import BytesIO
from random import choice
from urllib.parse import quote

import aiohttp
import qrcode
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

log = logging.getLogger(__name__)
TAGS = ["anime scenery cherry blossoms cinematic", "galaxy nebula stars purple blue", "anime nature waterfall forest"]
_CACHE = None

async def wallpaper(session):
    global _CACHE
    headers = {"User-Agent": "QR-Studio/1.0", "Accept": "image/*,*/*;q=0.8"}
    timeout = aiohttp.ClientTimeout(total=3.5, connect=1.2)
    try:
        async with session.get("https://api.aniwallpaper.workers.dev/random", params={"w":900,"fx":"vibrant"}, headers=headers, timeout=timeout) as r:
            r.raise_for_status(); data = await r.read()
        if len(data) < 20000: raise ValueError("Wallpaper response too small")
        with Image.open(BytesIO(data)) as im: im.verify()
        with Image.open(BytesIO(data)) as im: img = im.convert("RGB")
        img = ImageEnhance.Color(img).enhance(1.3)
        _CACHE = ImageOps.fit(img, (720,800), method=Image.Resampling.LANCZOS)
        return _CACHE.copy()
    except Exception:
        log.warning("AniWallpaper unavailable; trying Wallhaven", exc_info=True)
    try:
        async with session.get("https://wallhaven.cc/api/v1/search", params={"q":choice(TAGS),"sorting":"random","categories":"111","purity":"100"}, headers=headers, timeout=timeout) as r:
            r.raise_for_status(); entries=(await r.json()).get("data",[])
        for item in entries[:5]:
            try:
                async with session.get(item["path"],headers=headers,timeout=timeout) as r:
                    r.raise_for_status(); data=await r.read()
                with Image.open(BytesIO(data)) as im: im.verify()
                with Image.open(BytesIO(data)) as im: img=im.convert("RGB")
                _CACHE=ImageOps.fit(ImageEnhance.Color(img).enhance(1.3),(720,800),method=Image.Resampling.LANCZOS)
                return _CACHE.copy()
            except Exception: continue
    except Exception: log.warning("Wallhaven unavailable",exc_info=True)
    if _CACHE is not None: return _CACHE.copy()
    return None

async def create_qr(upi_id, amount, note="Payment"):
    uri=f"upi://pay?pa={quote(upi_id,safe='')}&pn={quote('QR Studio',safe='')}&am={amount:.2f}&cu=INR&tn={quote(note,safe='')}"
    qr=qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H,box_size=10,border=4)
    qr.add_data(uri); qr.make(fit=True)
    qr_img=qr.make_image(fill_color="#101827",back_color="white").convert("RGB")
    async with aiohttp.ClientSession() as session:
        try: bg=await asyncio.wait_for(wallpaper(session),timeout=5)
        except Exception: bg=None
    if bg is None:
        bg=Image.new("RGB",(720,800),(13,20,48))
        d=ImageDraw.Draw(bg)
        for y in range(800): d.line((0,y,720,y),fill=(10,20+int(y/40),55+int(y/15)))
    bg=bg.convert("RGBA"); overlay=Image.new("RGBA",bg.size,(4,8,24,45)); bg=Image.alpha_composite(bg,overlay)
    glow=Image.new("RGBA",bg.size,(0,0,0,0)); gd=ImageDraw.Draw(glow)
    gd.ellipse((-100,-120,260,240),fill=(100,65,230,100)); gd.ellipse((500,580,850,900),fill=(0,160,210,80))
    bg=Image.alpha_composite(bg,glow.filter(ImageFilter.GaussianBlur(75)))
    draw=ImageDraw.Draw(bg)
    try:
        f1=ImageFont.truetype("DejaVuSans-Bold.ttf",54); f2=ImageFont.truetype("DejaVuSans.ttf",18); f3=ImageFont.truetype("DejaVuSans-Bold.ttf",35)
    except OSError: f1=f2=f3=ImageFont.load_default()
    def center(text,y,font):
        b=draw.textbbox((0,0),text,font=font); draw.text(((720-(b[2]-b[0]))//2,y),text,font=font,fill="white")
    center("UPI",25,f1); center("UNIFIED PAYMENTS INTERFACE",88,f2); center("SCAN & PAY",125,f3)
    x,y,size=135,195,450
    shadow=Image.new("RGBA",bg.size,(0,0,0,0)); sd=ImageDraw.Draw(shadow); sd.rounded_rectangle((x+5,y+10,x+size+5,y+size+10),radius=30,fill=(0,0,0,140))
    bg=Image.alpha_composite(bg,shadow.filter(ImageFilter.GaussianBlur(16)))
    draw=ImageDraw.Draw(bg); draw.rounded_rectangle((x,y,x+size,y+size),radius=28,fill="white")
    qr_img=qr_img.resize((390,390),Image.Resampling.NEAREST); bg.paste(qr_img,(165,225))
    center(f"INR {amount:.2f}",680,f3)
    out=BytesIO(); bg.convert("RGB").save(out,format="PNG",optimize=True); out.seek(0); out.name="payment_qr.png"
    return out
