"""Certificate service — generates printable HTML milestone certificates."""
from datetime import date


def generate_certificate_html(donor_name: str, donation_count: int, milestone: int) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Donation Certificate — {donor_name}</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700&family=Inter:wght@400;600&display=swap');
  body {{ margin:0; background:#f0fdf4; display:flex; justify-content:center; align-items:center; min-height:100vh; font-family:'Inter',sans-serif; }}
  .cert {{ background:#fff; border:3px solid #0d9488; border-radius:16px; padding:60px; max-width:700px; width:90%; text-align:center; box-shadow:0 8px 32px rgba(13,148,136,.15); position:relative; }}
  .cert::before {{ content:''; position:absolute; inset:8px; border:1px solid #0d9488; border-radius:12px; opacity:.3; pointer-events:none; }}
  .logo {{ font-size:48px; }}
  h1 {{ font-family:'Playfair Display',serif; color:#0d9488; font-size:32px; margin:12px 0 4px; }}
  .subtitle {{ color:#6b7280; font-size:14px; letter-spacing:2px; text-transform:uppercase; }}
  .name {{ font-family:'Playfair Display',serif; font-size:40px; color:#1f2937; margin:24px 0 8px; border-bottom:2px solid #0d9488; display:inline-block; padding-bottom:8px; }}
  .body-text {{ color:#374151; font-size:16px; line-height:1.8; margin:16px 0; }}
  .milestone {{ font-size:64px; font-weight:700; color:#dc2626; }}
  .date {{ color:#9ca3af; font-size:13px; margin-top:32px; }}
  .seal {{ font-size:56px; margin:24px 0 0; }}
  @media print {{ body {{ background:#fff; }} .cert {{ box-shadow:none; border:2px solid #0d9488; }} }}
</style>
</head>
<body>
<div class="cert">
  <div class="logo">🩸</div>
  <div class="subtitle">Smart Blood Donor Portal</div>
  <h1>Certificate of Appreciation</h1>
  <p class="body-text">This is proudly presented to</p>
  <div class="name">{donor_name}</div>
  <p class="body-text">for completing</p>
  <div class="milestone">{milestone}</div>
  <p class="body-text">Blood Donations<br>
  <small style="color:#6b7280">Total confirmed donations: {donation_count}</small></p>
  <p class="body-text" style="color:#059669;font-weight:600;">Your generosity has helped save lives. You are a true hero! 🌟</p>
  <div class="seal">🏆</div>
  <div class="date">Issued on {date.today().strftime('%d %B %Y')} | BloodConnect Visakhapatnam</div>
  <div style="margin-top:24px">
    <button onclick="window.print()" style="background:#0d9488;color:#fff;border:none;padding:12px 28px;border-radius:8px;font-size:15px;cursor:pointer;font-weight:600;">🖨️ Print / Save PDF</button>
  </div>
</div>
</body>
</html>"""
