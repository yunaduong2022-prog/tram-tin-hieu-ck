"""Shared public Morning Note contact identity for web and export."""
from html import escape
from pathlib import Path
from base64 import b64encode
from PIL import Image, ImageOps
from io import BytesIO

NAME = 'DƯƠNG HOÀI NHI'
ROLE = 'Chuyên viên tư vấn đầu tư tại'
COMPANY = 'VPBank Securities'
PHONE = '0355 455 094'
PHONE_URI = 'tel:+84355455094'
TAGLINE = 'Đồng hành cùng Nhà đầu tư'
PUBLIC_SOURCE_LINE = 'Nguồn: Tổng hợp.'
QR_PATH = Path(__file__).resolve().parent / 'morning_note_assets' / 'zalo_qr.png'


def qr_image():
    # Preserve original pixels; never generate a substitute QR from the phone.
    try:
        with Image.open(QR_PATH) as source:
            if source.format != 'PNG':
                return None
            if source.width < 80 or source.height < 80:
                return None
            return ImageOps.exif_transpose(source).convert('RGB')
    except (OSError, ValueError, Image.DecompressionBombError):
        return None


def qr_data_uri():
    image = qr_image()
    if image is None:
        return ''
    out = BytesIO()
    image.save(out, format='PNG')
    return 'data:image/png;base64,' + b64encode(out.getvalue()).decode('ascii')

CONTACT_CSS = """<style>
.min-mn .mn-foot{background:#fff!important;border-top:4px solid #269b48!important;margin:12px -17px -17px;padding:9px 24px 8px!important;color:#647078!important;font-size:11px;line-height:1.3}
.min-mn .mn-contact{display:flex;align-items:center;justify-content:space-between;gap:14px;margin:0;line-height:1.25}
.min-mn .mn-contact-info{flex:1;min-width:0}
.min-mn .mn-contact-heading{display:flex;align-items:baseline;flex-wrap:wrap;gap:2px 14px}
.min-mn .mn-contact-name{font-size:clamp(20px,2.4vw,30px);font-weight:850;color:#17365b!important}
.min-mn .mn-contact .mn-tagline{font-size:clamp(12px,1.3vw,16px);font-style:italic;font-weight:700;color:#087b72!important;margin:0}
.min-mn .mn-contact-role{font-size:clamp(12px,1.3vw,16px);font-weight:600;color:#56616f!important;margin:3px 0 5px}
.min-mn .mn-contact-company{color:#c52235!important;font-weight:800}
.min-mn .mn-contact-phone{display:inline-block;background:#edf3ef;border-radius:20px;padding:3px 12px;font-size:14px;font-weight:800;color:#17365b!important;text-decoration:none!important}
.min-mn .mn-contact-note{font-size:10px;line-height:1.35;margin:5px 0 0;color:#707980!important;overflow-wrap:anywhere}
.min-mn .mn-contact-qr{flex:none;width:clamp(92px,11vw,132px);text-align:center;line-height:1;align-self:center}
.min-mn .mn-contact-qr img{display:block;width:100%;height:auto;aspect-ratio:1;object-fit:contain;background:#fff;border:2px solid #17365b;border-radius:6px;image-rendering:pixelated}
.min-mn .mn-contact-qr-label{display:inline-block;position:relative;margin-top:-5px;padding:3px 10px;border-radius:10px;background:#17365b;color:#fff!important;font-size:10px;font-weight:750}
.min-mn.dark .mn-foot{background:#10231e!important;color:#a6c3b5!important;border-top-color:#35b579!important}
.min-mn.dark .mn-contact-name{color:#f5d478!important}
.min-mn.dark .mn-contact .mn-tagline{color:#7de5aa!important}
.min-mn.dark .mn-contact-role{color:#edf7f1!important}
.min-mn.dark .mn-contact-company{color:#ff929f!important}
.min-mn.dark .mn-contact-phone{background:#28483d;color:#edf7f1!important}
.min-mn.dark .mn-contact-note{color:#a6c3b5!important}
.min-mn.dark .mn-contact-qr img{border-color:#35b579;background:#fff}
.min-mn.dark .mn-contact-qr-label{background:#285e47;color:#fff!important}
@media(max-width:560px){.min-mn .mn-foot{padding:8px 12px!important}.min-mn .mn-contact-heading{display:block}.min-mn .mn-contact .mn-tagline{display:block}.min-mn .mn-contact-qr{width:92px}}
</style>"""


def contact_html(note=''):
    qr = qr_data_uri()
    qr_html = (f'<div class="mn-contact-qr"><img src="{qr}" alt="Mã QR Zalo Dương Hoài Nhi"><span class="mn-contact-qr-label">Quét Zalo</span></div>' if qr else '')
    return (f'<div class="mn-contact"><div class="mn-contact-info"><div class="mn-contact-heading">'
            f'<strong class="mn-contact-name">{escape(NAME)}</strong>'
            f'<span class="mn-tagline">{escape(TAGLINE)}</span></div>'
            f'<div class="mn-contact-role">{escape(ROLE)} '
            f'<strong class="mn-contact-company">{escape(COMPANY)}</strong></div>'
            f'<a class="mn-contact-phone" href="{escape(PHONE_URI, quote=True)}" '
            f'aria-label="Gọi {escape(PHONE)}">{escape(PHONE)}</a>'
            f'<div class="mn-contact-note">{escape(note)}</div></div>{qr_html}</div>')
