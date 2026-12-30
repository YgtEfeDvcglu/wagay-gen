import json
import datetime

import streamlit as st
import streamlit.components.v1 as components
import gspread
from google.oauth2.service_account import Credentials

from budget_planner import render_budget_planner

# ======================================================================
# AYARLAR — Burayı kendine göre düzenle
# ======================================================================

# Google Slides linkleri — her biri "Web'de Yayınla" (Publish to web) ile
# alınan embed linki olmalı. Birden fazla slayt eklemek için listeye yeni
# satır ekle.
SLIDE_LINKS = [
    {"baslik": "Senin için hazırladığım ilk slayt", "link": "https://docs.google.com/presentation/d/e/2PACX-1vTEN1GL1WX38hiL706djqrsamUVQ0T56sgnZsKH2vDAyUKhNWV0SagDGp0TGjM9W7gi3KNzv2yH2exo/pubembed?start=true&loop=true&delayms=60000"},
    {"baslik": "Araşmak için özel çabam", "link": "https://docs.google.com/presentation/d/e/2PACX-1vShudHZcWUT119wbSyybEZxjaXW4eW6qi6JPHVvSyaX-zPd_DpljXIUO9JbaKM_rDqGD540Ln0dUwk9/pubembed?start=true&loop=true&delayms=60000"},
    {"baslik": "Doğum gününe özel", "link": "https://docs.google.com/presentation/d/e/2PACX-1vTnYFp7yi0g2ixOiMSSSFXIBoqkTvCyX45Uk_IfBZwP9DSyeDKJrnPqSoZVEMAjuiC4Nyi32XPt0Msm/pubembed?start=true&loop=true&delayms=60000"},
]

# YouTube "Liste Dışı" (Unlisted) video linkleri. İstediğin kadar ekleyebilirsin.
VIDEO_LINKS = [
    {"baslik": "Senle İlk Ortak Anımız", "link": "https://www.youtube.com/watch?v=R80w7Ye5Qz0"},
    {"baslik": "Sana Attığım İlk Video, hediyelerini açmıştım sevinçle", "link": "https://www.youtube.com/watch?v=NmjYdA1Wn-w"},
    {"baslik": "Doğum günün için geçmiştim kamera karşısına", "link": "https://www.youtube.com/watch?v=r7fq_oeVL_I"},
    {"baslik": "Bebeğim canı sıkılmıştı çareyi onla iletişimde bulduk", "link": "https://www.youtube.com/watch?v=HtP57OEh4VE"},
    {"baslik": "Sana olan sevgim dağlara taşlara ve alnıma yazılacak kadar yüce", "link": "https://www.youtube.com/watch?v=EPEGP6KZwK8"},
    {"baslik": "Sevgilime biraz desteğim gerekmişti", "link": "https://www.youtube.com/watch?v=5uyyKv4uxg4"},
    {"baslik": "Bi tanemin bana aldığı muhteşem hediyeyi açmıştım mutlulukla", "link": "https://www.youtube.com/watch?v=TNPneyS7D3o"},
]

# Not kartları — 25-30'a tamamla. Her biri virgülle ayrılmış bir metin.
# Bunlar tamamen senin yazacağın, kişisel notların; burada sadece örnek
# olarak orijinal 5 not duruyor.
NOTES = [
    "Dün de bugün de tüm geleceğimde de benim her şeyimsin",
    "İlk kez göktaşı yağmurunu kayda aldığımdaki heyecanımla seviyorum seni",
    "Ben her an, her saniye seninleyim; en büyük destekçin en büyük inanç kaynağınım",
    "Dünyanın dört bir yanını görmeyi özel kılan şey senin varlığın",
    "Sen benim her anımda şans meleğim, mutluluk kaynağımsın",
    "Yanında olmak bu hayatta isteyebileceğim en yüce şey, senin yanın benim mutluluğum her daim",
    "Senden önce ne kadar umutsuzsam senden sonra bi o kadar (u)mutluyum",
    "Kendime şanssız demeyi senle bıraktım, sana sahip olmak dünyadaki her şanstan öte",
    "Dün olmasa da bugün olamıyorsa da o iş her neyse yarın olacağına yine en çok ben inanırım",
    "Her anımda ve her anımda olmanı istiyorum, ne yaşanır bilmem yeter ki senle yaşansın",
    "Güzelliğinle, zekanla ve kalbinle hayatımın her köşesinde iyi ki sensin benimle",
    "İleride her şey olabilirim yeter ki senle olayım bebeğim",
    "En kötü günde yanındayım çünkü en iyi gününde yanında olmak istiyorum",
    
    # ... diğer notlarını buraya, aynı formatta, virgülle ayırarak ekle
]
MUSIC_LINKS = [
    "https://open.spotify.com/embed/track/3iByXxPXdGsuvlYGCHJ0ED",
    "https://www.youtube.com/embed/SxCZL9C3C1Y?si=v7OEHQ8PmsGD_BWk",
    "https://www.youtube.com/embed/wmCgjLPvueY",
    "https://open.spotify.com/embed/track/0MR22mypm79sVh5ejaTO6x",
    "https://open.spotify.com/embed/track/5rRAOgZOAqHwUMwVAXkUYU",
    "https://open.spotify.com/embed/track/1oDCK7PW72XEZ1pE5rh87A",
    "https://open.spotify.com/embed/track/73hX9ImSkUt2qMnB2BcAZo",
    "https://open.spotify.com/embed/track/4tC96bxgSFkA9tvPI0kCMb",
    "https://open.spotify.com/embed/track/6dknibX4oGFTxWoodrv9wu",
    "https://open.spotify.com/embed/track/1ko2lVN0vKGUl9zrU0qSlT",
    "https://open.spotify.com/embed/track/29Xdknl9fhRsV0oOYyQOKy",
    "https://www.youtube.com/embed/hgRtcsMvLT4",
    "https://open.spotify.com/embed/track/2mrSLrErsXbkcoIzGrD82E",
    "https://open.spotify.com/embed/track/39q7xibBdRboeMKUbZEB6g",
    "https://open.spotify.com/embed/track/5YEBDtfU1CkrYUCJtjRmaa",
    "https://open.spotify.com/embed/track/5arCoiBvRy9G6IMKLUVyzf",
    "https://open.spotify.com/embed/track/41UTnVa6DvcVPUYoXWA97h",
    "https://open.spotify.com/embed/track/1YSPIHUt1JiN9H1GcgH8Ce",
    "https://open.spotify.com/embed/track/48i055G1OT5KxGGftwFxWy",
    "https://open.spotify.com/embed/track/3Xls4cNOwy01dtrNXb1inG",
    "https://open.spotify.com/embed/track/62AuGbAkt8Ox2IrFFb8GKV",
    "https://open.spotify.com/embed/track/1s9tRQg4Mscu53c17qar36",
    "https://open.spotify.com/embed/track/7yzbimr8WVyAtBX3Eg6UL9",
    "https://open.spotify.com/embed/track/6DJ1zVJeXzpfGjFtELxnNw",
    "https://open.spotify.com/embed/track/6NmdCdQGOBVxVLIIJdPw3z",
    "https://open.spotify.com/embed/track/1S2AvHZ9OFDX5EW30mTVKg",
    "https://open.spotify.com/embed/track/2bCQHF9gdG5BNDVuEIEnNk",
    "https://open.spotify.com/embed/track/1qCQTy0fTXerET4x8VHyr9",
    "https://open.spotify.com/embed/track/63T7DJ1AFDD6Bn8VzG6JE8",
    "https://open.spotify.com/embed/track/2RaA6kIcvomt77qlIgGhCT",
    "https://open.spotify.com/embed/track/62oNfnQqObaqARM0DTibAL",
    "https://open.spotify.com/embed/track/3MrRksHupTVEQ7YbA0FsZK",
    "https://open.spotify.com/embed/track/2aibwv5hGXSgw7Yru8IYTO",
    "https://open.spotify.com/embed/track/7LfpUSGgCmK1YlNUDuhYet",
    "https://open.spotify.com/embed/track/7lQWRAjyhTpCWFC0jmclT4",
    "https://open.spotify.com/embed/track/5CGpPUcUahMuLzkNK9ZgPP",
    "https://open.spotify.com/embed/track/1ENLIbxO4Uma773neTHxbp",
    "https://open.spotify.com/embed/track/0uvx2NCmezldX5aPjnKe3g",
    "https://open.spotify.com/embed/track/29FQEJUtBAnxWEkux39d7I",
    "https://open.spotify.com/embed/track/4VqGRYxeWXLGtZLOywd1uB",
    "https://open.spotify.com/embed/track/5xdySZ8v0lEOKblcwXWT3M",
    "https://open.spotify.com/embed/track/2QTzQw5R2C5rL6S9B1zrO7",
    "https://open.spotify.com/embed/track/5bCp9MMG1Qo4QB2OHoSRpN",
    "https://open.spotify.com/embed/track/4UDmDIqJIbrW0hMBQMFOsM",
    "https://open.spotify.com/embed/track/0z1o5L7HJx562xZSATcIpY",
    "https://open.spotify.com/embed/track/5haXbSJqjjM0TCJ5XkfEaC",
    "https://open.spotify.com/embed/track/0IfQ4tp3J7VqTfJbtzPLOq",
    "https://open.spotify.com/embed/track/561F1zqRwGPCTMRsLsXVtL",
    "https://open.spotify.com/embed/track/4mn2kNTqiGLwaUR8JdhJ1l",
    "https://open.spotify.com/embed/track/0oUBuOO4g9P4lREqfqR5nq",
    "https://open.spotify.com/embed/track/2h7c8sfEWiKhDCWlt2KekF",
    "https://open.spotify.com/embed/track/7FXj7Qg3YorUxdrzvrcY25",
    "https://open.spotify.com/embed/track/2e2frIpnZUcPl4vXaxLbCk",
    "https://open.spotify.com/embed/track/5HwAaXDLVDgVcoGIjDRANK",
    "https://open.spotify.com/embed/track/5dUMh0ugelpKfoFp3qChuK",
    "https://open.spotify.com/embed/track/4WOruM7TiQSETsWYy8bDSX",
    "https://open.spotify.com/embed/track/30FURVTCpbKyykjSEQzGkH",
    "https://open.spotify.com/embed/track/12hNVeWLSUXzOySe86H2KI",
    "https://open.spotify.com/embed/track/5MxNLUsfh7uzROypsoO5qe",
    "https://open.spotify.com/embed/track/4C2BEVMCOoTRYLQdxumczm",
    "https://open.spotify.com/embed/track/1LQ2xfAGdiZQBOTzjQwRlh",
    "https://open.spotify.com/embed/track/0x4GSz5C4XZDkNhFswGboC",
    "https://open.spotify.com/embed/track/4s6LhHAV5SEsOV0lC2tjvJ",
    "https://open.spotify.com/embed/track/3spdoTYpuCpmq19tuD0bOe",
    "https://open.spotify.com/embed/track/6b37xrsNCWYIUphFBazqD6",
    "https://open.spotify.com/embed/track/1FWtprHStw6VvFqFXDmLT9",
    "https://open.spotify.com/embed/track/3wMJQ5qeN02ljNn3lRMVka",
    "https://open.spotify.com/embed/track/1hkzQo4E2cxGHZEd706zje",
    "https://open.spotify.com/embed/track/4FmCUATNIarCQh72JYdvnm",
    "https://open.spotify.com/embed/track/3jiaYurK7YVA9hPMIgHwSH",
    "https://open.spotify.com/embed/track/7gmZSC6kk7TGscGMZ86sb4",
    "https://open.spotify.com/embed/track/6tR3guUSh0V3sz5IcZsUrw",
    "https://open.spotify.com/embed/track/0fmNiN85g1XF1NemAGY7G2",
    "https://open.spotify.com/embed/track/1hQFF33xi8ruavZNyovtUN",
    "https://open.spotify.com/embed/track/4BcAcEbp6j6luowfAliUfW",
    "https://open.spotify.com/embed/track/5W9w0b1Nn20jFnPBdQ5LVH",
    "https://open.spotify.com/embed/track/35oDERZK91SJtzPqfSPDil",
    "https://open.spotify.com/embed/track/0ISVTNluQbDYEHVUsstVcb",
    "https://open.spotify.com/embed/track/2pCLg7o60iAnNEbYDW9Lhy",
    "https://open.spotify.com/embed/track/75L9HQapNnbNUEUGwviKON",
    "https://open.spotify.com/embed/track/3P8AIM1rwNA1x5zfAFw8lI",
    "https://www.youtube.com/embed/sezYlHYxs-Q",
    "https://open.spotify.com/embed/track/5kbX6QlSDGgprK3jVuxGt7",
    "https://open.spotify.com/embed/track/74VR3AkGPhbYXnxcOYa16x",
    "https://open.spotify.com/embed/track/4H065d2WS05Pig3f5u0ARg",
    "https://open.spotify.com/embed/track/33KPNILfz7Wv8Nd4etVazJ",
    "https://open.spotify.com/embed/track/7xiw42KTmCcqfZNCZqUcnF",
    "https://open.spotify.com/embed/track/7shYNyB5sVWtKfnnnHdB5P",
    "https://open.spotify.com/embed/track/0cgcD73SD4nFdTK2oKofzW",
    "https://open.spotify.com/embed/track/2S7RApTsKT0CtYojYq2cKz",
    "https://open.spotify.com/embed/track/0ShJKWx4I64bNYogXBoV82",
    "https://open.spotify.com/embed/track/3UPrUZ9mJWEPjXzgF7GS8f",
    "https://open.spotify.com/embed/track/0OGpY82sToZSrrDgk4Iuic",
    "https://open.spotify.com/embed/track/4FGYzQqH2i1E3OtuMydnzY",
    "https://open.spotify.com/embed/track/5dIFM4dkwEjMnFppbHTsEA",
    "https://open.spotify.com/embed/track/4pXQgxhWKlII677i9DBDRL",
    "https://open.spotify.com/embed/track/20k2aZQl6hH0EfGMDxXGey",
    "https://open.spotify.com/embed/track/7rWgGyRK7RAqAAXy4bLft9",
    "https://open.spotify.com/embed/track/2xZfPZxInlDXDKc6NDts8Z",
    "https://open.spotify.com/embed/track/2FEWcWHnDmGD6WSqpW4VYu",
    "https://open.spotify.com/embed/track/6GMbt2Q4g7Qh46Ko7e3rbA",
]     
START_DATE = datetime.date(2025, 8, 16)

# Gizli hediye kutusuna tıklandığında çıkacak spoiler'sız tepki mesajları
MYSTERY_TEASE_MESSAGES = [
    "Hoop, erken açmak yasak 👀",
    "Sallayınca ses çıkmıyor, boşuna uğraşma",
    "İpucu yok, sadece çok seveceğini biliyorum",
    "Biraz daha sabır bi tanem, çok az kaldı",
    "Sadece ikimize ait yeni bir alan geliyor...",
    "Merak kediyi öldürürmüş ama seni biraz daha merakta bırakacağım",
    "Zamanı gelince burası bambaşka bir şeye dönüşecek ✨",
    "Mühür sağlam, ne kadar sallarsan salla açılmıyor 🎀",
]

PARK_HEIGHT = 1150  # Park simülatörü iframe yüksekliği

# Bütçe Planlayıcı sekmesini gizle/göster (tekrar açmak için True yap)
SHOW_BUDGET_PLANNER = False

TR_TZ = datetime.timezone(datetime.timedelta(hours=3))


def turkiye_bugunu() -> datetime.date:
    """Streamlit Cloud sunucuları UTC saatiyle çalışıyor; gün değişimini
    (gece yarısı) bu yüzden Türkiye saatine göre hesaplıyoruz."""
    return datetime.datetime.now(TR_TZ).date()

# ======================================================================
# SAYFA AYARLARI
# ======================================================================

st.set_page_config(page_title="Bizim Arşivimiz", page_icon="💜", layout="wide")

# ======================================================================
# ÖZEL CSS — lila / gece arşivi teması
#   Not: buradaki renk kodlarını değiştirirsen, render_note_sidebar()
#   içindeki HTML_TEMPLATE'teki renkleri de aynı tut — o parça ayrı bir
#   iframe olduğu için bu CSS'i miras almıyor.
# ======================================================================

GLOBAL_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500;600;700&family=Manrope:wght@400;500;600;700&family=Space+Mono:wght@400;700&display=swap');

:root {
    --ink: #1C1225;
    --plum: #3B1F52;
    --plum-light: #4E2A6B;
    --lilac: #C9A6E0;
    --lilac-soft: #E8D9F5;
    --paper-red: #B23A48;
}

.stApp {
    background: radial-gradient(circle at 18% -8%, var(--plum-light) 0%, var(--ink) 55%);
    color: var(--lilac-soft);
    font-family: 'Manrope', sans-serif;
    overflow-x: clip;
}

.main .block-container,
[data-testid="stMainBlockContainer"] {
    max-width: 100%;
    width: 100%;
    padding-top: 2.2rem;
    padding-left: 3rem;
    padding-right: 3rem;
    padding-bottom: 4rem;
    box-sizing: border-box;
}

header[data-testid="stHeader"] { background: transparent; }
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, var(--ink), var(--plum));
    border-right: 1px solid rgba(201,166,224,0.15);
}

/* ---- 3 Sekmeli Ana Navigasyon (st.tabs) ---- */
[data-testid="stTabs"] [data-baseweb="tab-list"] {
    gap: 8px;
    background: rgba(28,18,37,0.68);
    border: 1px solid rgba(201,166,224,0.22);
    border-radius: 999px;
    padding: 5px;
    margin-bottom: 22px;
    width: fit-content;
    max-width: 100%;
    overflow-x: auto;
    scrollbar-width: none;
}
[data-testid="stTabs"] [data-baseweb="tab-list"]::-webkit-scrollbar {
    display: none;
}
[data-testid="stTabs"] button[data-baseweb="tab"] {
    background: transparent;
    border-radius: 999px;
    padding: 9px 18px;
    color: rgba(232,217,245,0.72);
    font-family: 'Manrope', sans-serif;
    font-weight: 600;
    font-size: 14px;
    border: 1px solid transparent;
    transition: all 0.2s ease;
    white-space: nowrap;
}
[data-testid="stTabs"] button[data-baseweb="tab"]:hover {
    color: var(--lilac-soft);
    background: rgba(201,166,224,0.12);
}
[data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] {
    background: linear-gradient(135deg, var(--plum-light), rgba(201,166,224,0.28));
    color: var(--lilac-soft);
    border-color: rgba(201,166,224,0.48);
    box-shadow: 0 6px 18px -8px rgba(0,0,0,0.75);
}
[data-testid="stTabs"] [data-baseweb="tab-highlight"],
[data-testid="stTabs"] [data-baseweb="tab-border"] {
    display: none !important;
}

/* ---- özel içerik blokları ---- */
.arsiv-eyebrow {
    font-family: 'Space Mono', monospace;
    font-size: 11px;
    letter-spacing: 3px;
    text-transform: uppercase;
    color: var(--paper-red);
    margin-bottom: 10px;
}

.st-key-counter_card,
.st-key-todo_card,
.st-key-mystery_card,
.st-key-archive_card,
.st-key-music_card, 
.st-key-movie_card,
.st-key-album_card,
.st-key-park_card {
    background: linear-gradient(155deg, rgba(78,42,107,0.55), rgba(28,18,37,0.9));
    border: 1px solid rgba(201,166,224,0.22);
    border-radius: 18px;
    padding: 30px 34px;
    margin-bottom: 26px;
    box-shadow: 0 24px 48px -28px rgba(0,0,0,0.7);
}

.st-key-budget_header_card,
.st-key-budget_params_card,
.st-key-budget_fixed_card,
.st-key-budget_onetime_card,
.st-key-budget_compare_card,
.st-key-budget_chart_card,
.st-key-budget_table_card {
    background: linear-gradient(155deg, rgba(78,42,107,0.52), rgba(28,18,37,0.92));
    border: 1px solid rgba(201,166,224,0.22);
    border-radius: 18px;
    padding: 22px 24px;
    margin-bottom: 18px;
    box-shadow: 0 22px 44px -26px rgba(0,0,0,0.72);
}

.arsiv-h1 {
    font-family: 'Cormorant Garamond', serif;
    font-weight: 700;
    font-size: 44px;
    color: var(--lilac-soft);
    margin: 4px 0 2px 0;
}

.arsiv-tagline {
    font-family: 'Manrope', sans-serif;
    font-size: 14px;
    color: rgba(232,217,245,0.6);
    margin-bottom: 30px;
}

.arsiv-h3 {
    font-family: 'Cormorant Garamond', serif;
    font-weight: 600;
    font-size: 26px;
    color: var(--lilac-soft);
    margin: 0 0 14px 0;
}

.arsiv-subtitle {
    font-family: 'Space Mono', monospace;
    font-size: 11px;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: var(--lilac);
    margin: 4px 0 10px 0;
}

.arsiv-caption {
    font-size: 13px;
    color: rgba(232,217,245,0.55);
    margin: 4px 0 6px 0;
}

.counter-row {
    display: flex;
    align-items: baseline;
    gap: 10px;
}

.counter-number {
    font-family: 'Space Mono', monospace;
    font-size: 58px;
    font-weight: 700;
    line-height: 1;
    background: linear-gradient(120deg, var(--lilac-soft), var(--lilac) 60%, var(--paper-red));
    -webkit-background-clip: text;
    background-clip: text;
    color: transparent;
}

.counter-unit {
    font-family: 'Manrope', sans-serif;
    font-size: 18px;
    font-weight: 600;
    color: var(--lilac-soft);
}

.counter-label {
    font-size: 14px;
    color: rgba(232,217,245,0.7);
    margin-top: 6px;
}

.anniversary-banner {
    display: inline-block;
    font-family: 'Manrope', sans-serif;
    font-size: 13px;
    font-weight: 600;
    color: var(--ink);
    background: var(--lilac);
    padding: 6px 14px;
    border-radius: 999px;
    margin-bottom: 14px;
}

/* ---- widget'lar ---- */
.stButton > button {
    background: linear-gradient(135deg, var(--plum-light), var(--ink));
    border: 1px solid rgba(201,166,224,0.4);
    color: var(--lilac-soft);
    border-radius: 999px;
    padding: 8px 18px;
    font-family: 'Manrope', sans-serif;
    font-weight: 600;
    font-size: 13.5px;
    letter-spacing: 0.2px;
    transition: all 0.2s ease;
}
.stButton > button:hover {
    border-color: var(--lilac);
    color: var(--ink);
    background: var(--lilac);
}
.stButton > button:disabled {
    opacity: 0.45;
    cursor: not-allowed;
}
.st-key-bp_btn_save button:not(:disabled) {
    background: linear-gradient(135deg, #C9A6E0, #9B6CC2);
    border-color: #E8D9F5;
    color: #1C1225;
    font-weight: 700;
}
.st-key-bp_btn_save button:not(:disabled):hover {
    background: #E8D9F5;
    color: #1C1225;
}

input[type="password"],
input[type="text"],
input[type="number"] {
    background: rgba(255,255,255,0.06) !important;
    color: var(--lilac-soft) !important;
    border: 1px solid rgba(201,166,224,0.3) !important;
    border-radius: 10px !important;
}
div[data-baseweb="select"] > div {
    background: rgba(255,255,255,0.06) !important;
    border: 1px solid rgba(201,166,224,0.3) !important;
    border-radius: 10px !important;
    color: var(--lilac-soft) !important;
}

[data-testid="stCheckbox"] label p { color: var(--lilac-soft); font-size: 14px; }
input[type="checkbox"] { accent-color: var(--lilac); }

[data-testid="stProgress"] > div > div { background: linear-gradient(90deg, var(--lilac), var(--paper-red)); }

hr { border-color: rgba(201,166,224,0.15); }

/* ---- Bütçe Planlayıcı Özel Bileşenleri ---- */
.bp-top-head {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: flex-start;
    gap: 12px;
    margin-bottom: 14px;
}
.bp-sync-pill {
    font-family: 'Space Mono', monospace;
    font-size: 11px;
    color: var(--lilac);
    background: rgba(201,166,224,0.1);
    border: 1px solid rgba(201,166,224,0.28);
    padding: 5px 12px;
    border-radius: 999px;
    white-space: nowrap;
}
.bp-banner {
    padding: 11px 15px;
    border-radius: 12px;
    font-size: 13.5px;
    line-height: 1.5;
    margin: 10px 0 14px 0;
}
.bp-banner-unsaved {
    background: rgba(245, 158, 11, 0.14);
    border: 1px solid rgba(251, 191, 36, 0.48);
    color: #FDE68A;
}
.bp-banner-warn {
    background: rgba(201,166,224,0.12);
    border: 1px solid rgba(201,166,224,0.35);
    color: var(--lilac-soft);
}
.bp-banner-danger {
    background: rgba(178, 58, 72, 0.24);
    border: 1px solid rgba(244, 114, 130, 0.55);
    color: #FFE4E6;
}
.bp-card-head {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    margin-bottom: 14px;
}
.bp-card-title {
    font-family: 'Cormorant Garamond', serif;
    font-size: 23px;
    font-weight: 700;
    color: var(--lilac-soft);
    line-height: 1.2;
}
.bp-badge {
    font-family: 'Space Mono', monospace;
    font-size: 11px;
    font-weight: 700;
    padding: 4px 10px;
    border-radius: 999px;
    background: rgba(201,166,224,0.16);
    border: 1px solid rgba(201,166,224,0.34);
    color: var(--lilac-soft);
    font-variant-numeric: tabular-nums;
}
.bp-badge-emerald {
    background: rgba(16, 185, 129, 0.16);
    border-color: rgba(110, 231, 183, 0.36);
    color: #6EE7B7;
}
.bp-net-pill {
    margin: 12px 0 14px 0;
    padding: 10px 14px;
    border-radius: 12px;
    background: rgba(16, 185, 129, 0.14);
    border: 1px solid rgba(110, 231, 183, 0.35);
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    font-size: 13.5px;
    color: #A7F3D0;
}
.bp-net-pill strong {
    font-family: 'Space Mono', monospace;
    font-size: 16px;
    color: #6EE7B7;
}
.bp-preset-label {
    font-family: 'Space Mono', monospace;
    font-size: 11px;
    letter-spacing: 1.5px;
    text-transform: uppercase;
    color: var(--lilac);
    margin: 4px 0 8px 0;
    padding-top: 10px;
    border-top: 1px dashed rgba(201,166,224,0.22);
}

/* KPI Kartları */
.bp-kpi-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 14px;
    margin-bottom: 18px;
}
.bp-kpi-card {
    background: linear-gradient(155deg, rgba(78,42,107,0.56), rgba(28,18,37,0.92));
    border: 1px solid rgba(201,166,224,0.24);
    border-radius: 16px;
    padding: 16px 18px;
    box-shadow: 0 16px 32px -20px rgba(0,0,0,0.72);
    min-width: 0;
}
.bp-kpi-card.bp-kpi-highlight {
    background: linear-gradient(135deg, #5D317E 0%, #3B1F52 55%, #2B153E 100%);
    border-color: rgba(201,166,224,0.62);
    box-shadow: 0 18px 36px -18px rgba(201,166,224,0.38);
}
.bp-kpi-label {
    font-family: 'Space Mono', monospace;
    font-size: 10.5px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    color: var(--lilac);
}
.bp-kpi-highlight .bp-kpi-label {
    color: var(--lilac-soft);
}
.bp-kpi-value {
    font-family: 'Space Mono', monospace;
    font-size: 22px;
    font-weight: 700;
    color: var(--lilac-soft);
    margin-top: 7px;
    font-variant-numeric: tabular-nums;
    word-break: break-word;
}
.bp-kpi-sub {
    font-size: 12px;
    color: rgba(232,217,245,0.7);
    margin-top: 6px;
    font-variant-numeric: tabular-nums;
}

/* Senaryo Kutuları */
.bp-scenario-box {
    background: rgba(28,18,37,0.64);
    border: 1px solid rgba(201,166,224,0.22);
    border-radius: 13px;
    padding: 13px 15px;
    margin-top: 6px;
}
.bp-scenario-active {
    background: linear-gradient(155deg, rgba(93,49,126,0.55), rgba(28,18,37,0.88));
    border-color: rgba(201,166,224,0.55);
    margin-top: 0;
}
.bp-scenario-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    font-size: 13px;
    font-weight: 700;
    color: var(--lilac-soft);
    margin-bottom: 10px;
}
.bp-scenario-limit {
    font-family: 'Space Mono', monospace;
    font-size: 19px;
    font-weight: 700;
    color: var(--lilac-soft);
    font-variant-numeric: tabular-nums;
}
.bp-scenario-meta {
    font-size: 12px;
    color: rgba(232,217,245,0.68);
    margin-top: 4px;
    font-variant-numeric: tabular-nums;
}
.bp-diff-tag {
    display: inline-block;
    font-family: 'Space Mono', monospace;
    font-size: 11px;
    font-weight: 700;
    padding: 3px 8px;
    border-radius: 6px;
    font-variant-numeric: tabular-nums;
}
.bp-diff-pos {
    background: rgba(16, 185, 129, 0.18);
    color: #6EE7B7;
    border: 1px solid rgba(110, 231, 183, 0.3);
}
.bp-diff-neg {
    background: rgba(178, 58, 72, 0.25);
    color: #FDA4AF;
    border: 1px solid rgba(253, 164, 175, 0.35);
}
.bp-diff-neutral {
    background: rgba(201,166,224,0.14);
    color: var(--lilac);
}

/* 8 Sütunlu Tablo */
.bp-mobile-scroll-hint {
    display: none;
    font-size: 11.5px;
    color: var(--lilac);
    margin-bottom: 8px;
    opacity: 0.85;
}
.bp-table-wrap {
    width: 100%;
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
    border: 1px solid rgba(201,166,224,0.22);
    border-radius: 12px;
    background: rgba(20, 12, 28, 0.62);
}
.bp-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
    font-variant-numeric: tabular-nums;
}
.bp-table thead th {
    background: rgba(59, 31, 82, 0.72);
    color: var(--lilac);
    font-family: 'Space Mono', monospace;
    font-weight: 700;
    font-size: 10.5px;
    text-transform: uppercase;
    letter-spacing: 0.4px;
    padding: 11px 10px;
    text-align: right;
    border-bottom: 1px solid rgba(201,166,224,0.24);
    white-space: nowrap;
}
.bp-table thead th:first-child,
.bp-table tbody td:first-child,
.bp-table tfoot td:first-child {
    text-align: left;
}
.bp-table tbody td {
    padding: 10px 10px;
    text-align: right;
    color: var(--lilac-soft);
    border-bottom: 1px solid rgba(201,166,224,0.12);
    white-space: nowrap;
}
.bp-table tbody tr:hover {
    background: rgba(201,166,224,0.08);
}
.bp-table tbody tr:last-child td {
    border-bottom: none;
}
.bp-table tfoot td {
    padding: 11px 10px;
    text-align: right;
    font-weight: 700;
    color: var(--lilac-soft);
    background: rgba(59, 31, 82, 0.65);
    border-top: 2px solid rgba(201,166,224,0.32);
    white-space: nowrap;
}
.bp-val-pos { color: #6EE7B7 !important; font-weight: 600; }
.bp-val-accent { color: #D7B8EE !important; font-weight: 700; }
.bp-val-neg { color: #FDA4AF !important; font-weight: 700; }
.bp-val-muted { color: rgba(232,217,245,0.45) !important; }
.bp-val-matrah { color: #E8D9F5; background: rgba(201,166,224,0.06); }

/* ---- Sürpriz Mesaj Üst Bildirimi (Masaüstü + Mobil) ---- */
.surprise-top-banner {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    background: linear-gradient(135deg, rgba(178, 58, 72, 0.28), rgba(78, 42, 107, 0.72));
    border: 1px solid rgba(201, 166, 224, 0.52);
    border-radius: 14px;
    padding: 11px 16px;
    margin-bottom: 16px;
    box-shadow: 0 12px 28px -16px rgba(178, 58, 72, 0.65);
}
.surprise-top-text {
    font-size: 14px;
    color: var(--lilac-soft);
    line-height: 1.45;
}
.surprise-top-tag {
    font-family: 'Space Mono', monospace;
    font-size: 10.5px;
    letter-spacing: 1.8px;
    text-transform: uppercase;
    color: #FDE68A;
    margin-right: 8px;
}

.st-key-arsiv_top_grid {
    margin-bottom: 26px;
}

/* ---- Masaüstü Üst 2 Sütun Eşit Alt Kenar Hizalaması (sadece >= 769px) ---- */
@media (min-width: 769px) {
    .st-key-arsiv_top_grid [data-testid="stHorizontalBlock"] {
        align-items: stretch !important;
    }
    .st-key-arsiv_top_grid [data-testid="stColumn"],
    .st-key-arsiv_top_grid [data-testid="column"] {
        display: flex !important;
        flex-direction: column !important;
    }
    .st-key-arsiv_top_grid [data-testid="stColumn"] > [data-testid="stVerticalBlockBorderWrapper"],
    .st-key-arsiv_top_grid [data-testid="stColumn"] > [data-testid="stVerticalBlockBorderWrapper"] > div,
    .st-key-arsiv_top_grid [data-testid="stColumn"] > [data-testid="stVerticalBlock"],
    .st-key-arsiv_top_grid [data-testid="stColumn"] > [data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"],
    .st-key-arsiv_top_grid [data-testid="column"] > [data-testid="stVerticalBlockBorderWrapper"],
    .st-key-arsiv_top_grid [data-testid="column"] > [data-testid="stVerticalBlockBorderWrapper"] > div,
    .st-key-arsiv_top_grid [data-testid="column"] > [data-testid="stVerticalBlock"],
    .st-key-arsiv_top_grid [data-testid="column"] > [data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"] {
        height: 100% !important;
        flex: 1 1 auto !important;
        display: flex !important;
        flex-direction: column !important;
    }
    .st-key-arsiv_top_grid [data-testid="stColumn"] > [data-testid="stVerticalBlock"],
    .st-key-arsiv_top_grid [data-testid="stColumn"] > [data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"],
    .st-key-arsiv_top_grid [data-testid="column"] > [data-testid="stVerticalBlock"],
    .st-key-arsiv_top_grid [data-testid="column"] > [data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"] {
        gap: 22px !important;
    }
    .st-key-arsiv_top_grid .st-key-counter_card,
    .st-key-arsiv_top_grid .st-key-music_card,
    .st-key-arsiv_top_grid .st-key-movie_card,
    .st-key-arsiv_top_grid .st-key-todo_card,
    .st-key-arsiv_top_grid .st-key-mystery_card {
        margin-bottom: 0 !important;
    }
    .st-key-arsiv_top_grid .st-key-counter_card,
    .st-key-arsiv_top_grid .st-key-music_card,
    .st-key-arsiv_top_grid .st-key-movie_card {
        padding: 32px 34px;
    }
    .st-key-arsiv_top_grid .st-key-mystery_card {
        padding: 24px 30px;
    }
    .st-key-arsiv_top_grid [data-testid="stElementContainer"]:has(.st-key-todo_card),
    .st-key-arsiv_top_grid .element-container:has(.st-key-todo_card) {
        flex: 0 0 auto !important;
    }
    .st-key-arsiv_top_grid [data-testid="stElementContainer"]:has(.st-key-counter_card),
    .st-key-arsiv_top_grid [data-testid="stElementContainer"]:has(.st-key-music_card),
    .st-key-arsiv_top_grid [data-testid="stElementContainer"]:has(.st-key-movie_card),
    .st-key-arsiv_top_grid [data-testid="stElementContainer"]:has(.st-key-mystery_card),
    .st-key-arsiv_top_grid .element-container:has(.st-key-counter_card),
    .st-key-arsiv_top_grid .element-container:has(.st-key-music_card),
    .st-key-arsiv_top_grid .element-container:has(.st-key-movie_card),
    .st-key-arsiv_top_grid .element-container:has(.st-key-mystery_card),
    .st-key-arsiv_top_grid [data-testid="stVerticalBlockBorderWrapper"]:has(.st-key-counter_card),
    .st-key-arsiv_top_grid [data-testid="stVerticalBlockBorderWrapper"]:has(.st-key-music_card),
    .st-key-arsiv_top_grid [data-testid="stVerticalBlockBorderWrapper"]:has(.st-key-movie_card),
    .st-key-arsiv_top_grid [data-testid="stVerticalBlockBorderWrapper"]:has(.st-key-mystery_card) {
        flex: 1 1 auto !important;
        display: flex !important;
        flex-direction: column !important;
    }
    .st-key-arsiv_top_grid .st-key-counter_card,
    .st-key-arsiv_top_grid .st-key-music_card,
    .st-key-arsiv_top_grid .st-key-movie_card,
    .st-key-arsiv_top_grid .st-key-mystery_card {
        flex: 1 1 auto !important;
        height: 100% !important;
        display: flex !important;
        flex-direction: column !important;
        justify-content: center !important;
    }
}

/* ---- Mobil ve Tablet Uyumluluk (360px - 960px) ---- */
@media (max-width: 960px) {
    .bp-kpi-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
}

@media (max-width: 768px) {
    .main .block-container,
    [data-testid="stMainBlockContainer"] {
        padding-top: 1.3rem !important;
        padding-left: 0.75rem !important;
        padding-right: 0.75rem !important;
        padding-bottom: 2.5rem !important;
        max-width: 100% !important;
    }
    .arsiv-h1 {
        font-size: 32px;
    }
    .arsiv-h3 {
        font-size: 22px;
    }
    .arsiv-tagline {
        font-size: 13px;
        margin-bottom: 18px;
    }
    .counter-number {
        font-size: 44px;
    }
    .st-key-counter_card,
    .st-key-todo_card,
    .st-key-mystery_card,
    .st-key-archive_card,
    .st-key-music_card,
    .st-key-movie_card,
    .st-key-album_card,
    .st-key-park_card,
    .st-key-budget_header_card,
    .st-key-budget_params_card,
    .st-key-budget_fixed_card,
    .st-key-budget_onetime_card,
    .st-key-budget_compare_card,
    .st-key-budget_chart_card,
    .st-key-budget_table_card {
        padding: 16px 14px;
        border-radius: 14px;
        margin-bottom: 16px;
    }
    [data-testid="stTabs"] [data-baseweb="tab-list"] {
        width: 100%;
        justify-content: flex-start;
        gap: 4px;
        padding: 4px;
        margin-bottom: 16px;
    }
    [data-testid="stTabs"] button[data-baseweb="tab"] {
        padding: 8px 11px;
        font-size: 12.5px;
        flex: 1 0 auto;
    }
    .stButton > button {
        padding: 8px 12px;
        font-size: 13px;
    }
    .bp-card-title {
        font-size: 20px;
    }
    .bp-kpi-value {
        font-size: 19px;
    }
    .bp-sync-pill {
        white-space: normal;
        font-size: 10.5px;
    }
    .bp-mobile-scroll-hint {
        display: block;
    }
    .bp-table {
        font-size: 12px;
    }
    .bp-table thead th,
    .bp-table tbody td,
    .bp-table tfoot td {
        padding: 8px 8px;
    }
    .bp-table thead th:first-child,
    .bp-table tbody td:first-child,
    .bp-table tfoot td:first-child {
        position: sticky;
        left: 0;
        z-index: 2;
        background: #281738;
        box-shadow: 2px 0 6px rgba(0,0,0,0.35);
    }
    .bp-table thead th:first-child,
    .bp-table tfoot td:first-child {
        background: #3B1F52;
    }
}

@media (max-width: 520px) {
    .bp-kpi-grid {
        grid-template-columns: 1fr;
        gap: 10px;
    }
    .bp-net-pill {
        flex-direction: column;
        align-items: flex-start;
        gap: 4px;
    }
}

/* --- ATAÇ İKONLARINI KÖKÜNDEN SİLEN KOD --- */
.stMarkdown a[href^="#"],
.arsiv-h1 a, 
.arsiv-h3 a {
    display: none !important;
    pointer-events: none !important;
}
</style>
"""

st.markdown(GLOBAL_CSS, unsafe_allow_html=True)


# ======================================================================
# ŞİFRE KONTROLÜ
# ======================================================================

def check_password() -> None:
    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False

    if st.session_state.logged_in:
        return

    try:
        correct_password = st.secrets["password"]
    except Exception:
        st.error(
            "⚠️ Şifre henüz tanımlanmamış. `.streamlit/secrets.toml` içine "
            '`password = "..."` satırını eklemen gerekiyor (bkz. KURULUM.md).'
        )
        st.stop()

    _, mid, _ = st.columns([1, 1.1, 1])
    with mid:
        st.markdown("<div class='arsiv-eyebrow' style='text-align:center;'>ÖZEL ARŞİV</div>", unsafe_allow_html=True)
        st.markdown("<h1 class='arsiv-h1' style='text-align:center; font-size:32px;'>Bu kapı sadece ikimize açılıyor</h1>", unsafe_allow_html=True)
        pwd = st.text_input("Şifre", type="password", label_visibility="collapsed", placeholder="Şifre")
        if pwd and pwd == correct_password:
            st.session_state.logged_in = True
            st.rerun()
        elif pwd:
            st.error("Yanlış şifre, tekrar dene.")

    st.stop()


check_password()

# ======================================================================
# GOOGLE SHEETS — to-do listesinin iki cihazdan da senkron kalması için
# ======================================================================

@st.cache_resource(show_spinner=False)
def get_gsheet():
    scopes = ["https://www.googleapis.com/auth/spreadsheets"]
    creds = Credentials.from_service_account_info(dict(st.secrets["gcp_service_account"]), scopes=scopes)
    client = gspread.authorize(creds)
    return client.open_by_key(st.secrets["sheet_id"]).sheet1


try:
    _sheet = get_gsheet()
    SHEETS_READY = True
except Exception as e:
    _sheet = None
    SHEETS_READY = False
    _sheets_error = str(e)


# ======================================================================
# BÖLÜMLER
# ======================================================================

def render_header() -> None:
    st.markdown("<div class='arsiv-eyebrow'>💜 ÖZEL ARŞİV</div>", unsafe_allow_html=True)
    st.markdown("<h1 class='arsiv-h1'>Bizim Arşivimiz</h1>", unsafe_allow_html=True)
    st.markdown("<div class='arsiv-tagline'>Seninle olan ve olacak her şeyimiz olacak burada</div>", unsafe_allow_html=True)


def render_counter() -> None:
    today = turkiye_bugunu()
    delta_days = (today - START_DATE).days
    months_passed = (today.year - START_DATE.year) * 12 + (today.month - START_DATE.month)
    if today.day < START_DATE.day:
        months_passed -= 1
    is_anniversary_day = today.day == START_DATE.day

    with st.container(key="counter_card"):
        if is_anniversary_day and months_passed > 0:
            if months_passed % 12 == 0:
                y = months_passed // 12
                kutlama_mesaji = f"Güzelim senle {y}. yılımız oldu benim Bİ TANEMM. Umarım senle nice {y} yıllara ve ömürlere OH MİS. İyi ki benimlesin, sen benim her şeyimsin. SENİ SONSUZ SEVİYORUM"
            else:
                x = months_passed
                kutlama_mesaji = f"{x}. ayımız kutlu olsun bebeğim benim, {x}. ayımızda da {x}. yılımızda da beraber olalım OH ve de MİS. İYİ Kİ BENİMLESİN"
                
            st.markdown(
                f"<div class='anniversary-banner' style='white-space: normal; line-height: 1.5; font-size: 14px; margin-bottom: 15px;'>🎉 {kutlama_mesaji}</div>",
                unsafe_allow_html=True,
            )
            
        st.markdown(
            f"<div class='counter-row'><span class='counter-number'>{delta_days}</span>"
            f"<span class='counter-unit'>gün</span></div>"
            f"<div class='counter-label'>{months_passed} aydır birlikteyiz</div>",
            unsafe_allow_html=True,
        )

def render_music_box() -> None:
    if not MUSIC_LINKS:
        return
    import random
    # Her gün için o güne özel sabit bir rastgelelik (seed) oluşturuyoruz.
    # Böylece şarkı gün boyu değişmez ama her gün listeden tamamen rastgele seçilir.
    rng = random.Random(turkiye_bugunu().toordinal())
    gunun_sarkisi = rng.choice(MUSIC_LINKS)
    #gunun_sarkisi = "https://open.spotify.com/embed/track/29Xdknl9fhRsV0oOYyQOKy" (Tek bir şarkı atamak istemediğimde burası işime yarayacak)
    with st.container(key="music_card"):
        st.markdown("<div class='arsiv-eyebrow'>GÜNÜN FREKANSI</div>", unsafe_allow_html=True)
        # Spotify'ın varsayılan embed yüksekliği 152, Apple Music'in 175'tir.
        components.iframe(gunun_sarkisi, height=152 if "spotify" in gunun_sarkisi else 175)
# --- DEĞİŞECEK / EKLENECEK KISIM BAŞLANGICI ---
@st.cache_data(ttl=86400)
def get_movie_of_the_day(date_str):
    import csv, random, re
    import urllib.request
    try:
        # 1. Excel'in bozduğu noktalı virgül ve görünmez BOM (utf-8-sig) sorunlarını otomatik çözer
        with open("watchlist.csv", "r", encoding="utf-8-sig") as f:
            ilk_satir = f.readline()
            ayirici = ";" if ";" in ilk_satir else ","
            f.seek(0)
            reader = csv.DictReader(f, delimiter=ayirici)
            # Boş satırları atlayarak filmleri listeye çeker
            movies = [row for row in reader if row.get("Name")]
        
        if not movies:
            return "Hata: Liste okunamadı (Sütunlar bozuk)", "", "", "https://s.ltrbxd.com/static/img/empty-poster-250.8461d43a.png"

        rng = random.Random(turkiye_bugunu().toordinal() + 1)
        gunun_filmi = rng.choice(movies)
        
        ad = gunun_filmi.get("Name", "Bilinmeyen Film")
        link = gunun_filmi.get("Letterboxd URI", "")
        yil = gunun_filmi.get("Year", "")
        
        # 2. Harici kütüphane gerektirmeyen (built-in) urllib ile afişi çekiyoruz
        afis = "https://s.ltrbxd.com/static/img/empty-poster-250.8461d43a.png"
        if link:
            req = urllib.request.Request(link, headers={"User-Agent": "Mozilla/5.0"})
            try:
                with urllib.request.urlopen(req, timeout=5) as response:
                    html = response.read().decode('utf-8')
                    match = re.search(r'"image":"(https://a\.ltrbxd\.com/resized/.*?.jpg.*?)"', html)
                    if match: afis = match.group(1)
            except Exception:
                pass # Siteden afiş çekilemezse varsayılan gri görselle devam eder
        
        return ad, yil, link, afis
    except Exception as e:
        # 3. Kod patlarsa saklanmasın, hatayı ekrana bassın ki sorunu görelim
        return f"Sistem Hatası: {str(e)}", "", "", "https://s.ltrbxd.com/static/img/empty-poster-250.8461d43a.png"


def render_movie_box() -> None:
    ad, yil, link, afis = get_movie_of_the_day(turkiye_bugunu().isoformat())
    if not ad: return
    
    with st.container(key="movie_card"):
        st.markdown("<div class='arsiv-eyebrow'>BANA FİLM ÖNER</div>", unsafe_allow_html=True)
        html = f"""
        <div style="display: flex; flex-wrap: wrap; gap: 16px; align-items: center; background: rgba(255,255,255,0.05); padding: 14px; border-radius: 12px; border: 1px solid rgba(201,166,224,0.2);">
            <img src="{afis}" style="width: 84px; border-radius: 7px; box-shadow: 0 4px 10px rgba(0,0,0,0.35); flex-shrink: 0;">
            <div style="min-width: 0; flex: 1;">
                <div style="color: #E8D9F5; font-weight: bold; font-size: 16px; font-family: 'Manrope', sans-serif; word-break: break-word;">{ad} <span style="font-size: 12px; color: rgba(232,217,245,0.6);">({yil})</span></div>
                <a href="{link}" target="_blank" style="display: inline-block; margin-top: 8px; color: #1C1225; background: #C9A6E0; padding: 5px 12px; border-radius: 999px; text-decoration: none; font-size: 12px; font-weight: bold; font-family: 'Manrope', sans-serif; transition: opacity 0.2s;">Letterboxd'da İncele</a>
            </div>
        </div>
        """
        st.markdown(html, unsafe_allow_html=True)
# --- DEĞİŞECEK / EKLENECEK KISIM BİTİŞİ ---
# ---- çalışma zamanlayıcısı: kronometre + geri sayım ----
# Not kağıtları gibi bu da ayrı bir HTML/JS bileşeni. Saniyede bir
# güncellenmesi gerekiyor; bunu Streamlit'in sunucu taraflı rerun'larıyla
# yapsaydık hem görüntü titrer hem de (Google Sheets bağlıyken) saniyede
# bir gereksiz API isteği atardık. Bu yüzden tamamen tarayıcıda, kendi
# başına çalışıyor.
TIMER_WIDGET_HTML = """
<div id="zaman-widget">
<style>
  #zaman-widget { font-family: 'Manrope', sans-serif; color: #E8D9F5; }
  .zaman-modlar { display: flex; gap: 8px; margin-bottom: 14px; }
  .zaman-mod-buton {
    flex: 1;
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(201,166,224,0.3);
    color: rgba(232,217,245,0.6);
    border-radius: 999px;
    padding: 7px 10px;
    font-family: 'Manrope', sans-serif;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    transition: all .2s ease;
  }
  .zaman-mod-buton.aktif { background: #C9A6E0; color: #1C1225; border-color: #C9A6E0; }
  .zaman-mod-buton:disabled { cursor: not-allowed; opacity: 0.5; }

  .zaman-sure-girisi {
    display: none;
    align-items: center;
    gap: 8px;
    margin-bottom: 10px;
    font-size: 12px;
    color: rgba(232,217,245,0.6);
  }
  .zaman-sure-girisi input {
    width: 56px;
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(201,166,224,0.3);
    border-radius: 8px;
    color: #E8D9F5;
    padding: 4px 8px;
    font-family: 'Space Mono', monospace;
    font-size: 13px;
  }

  .zaman-gosterge {
    font-family: 'Space Mono', monospace;
    font-size: 42px;
    font-weight: 700;
    text-align: center;
    padding: 6px 0 16px 0;
    letter-spacing: 1px;
    color: #E8D9F5;
  }
  .zaman-gosterge.bitti { color: #B23A48; animation: zamanVurgu 0.6s ease 3; }
  @keyframes zamanVurgu { 50% { transform: scale(1.08); } }

  .zaman-kontroller { display: flex; gap: 8px; }
  .zaman-buton {
    flex: 1;
    background: linear-gradient(135deg, #4E2A6B, #1C1225);
    border: 1px solid rgba(201,166,224,0.4);
    color: #E8D9F5;
    border-radius: 999px;
    padding: 9px 14px;
    font-family: 'Manrope', sans-serif;
    font-weight: 600;
    font-size: 13px;
    cursor: pointer;
    transition: all .2s ease;
  }
  .zaman-buton:hover { background: #C9A6E0; color: #1C1225; border-color: #C9A6E0; }
</style>

<div class="zaman-modlar">
  <button class="zaman-mod-buton aktif" id="mod-kronometre">⏱ Kronometre</button>
  <button class="zaman-mod-buton" id="mod-geri-sayim">⏳ Geri Sayım</button>
</div>

<div class="zaman-sure-girisi" id="sure-girisi-alani">
  <span>Süre (dakika):</span>
  <input type="number" id="sure-input" value="25" min="1" max="180">
</div>

<div class="zaman-gosterge" id="zaman-gosterge">00:00</div>

<div class="zaman-kontroller">
  <button class="zaman-buton" id="zaman-baslat">Başlat</button>
  <button class="zaman-buton" id="zaman-sifirla">Sıfırla</button>
</div>

<script>
  let mod = 'up';
  let saniye = 0;
  let hedefSaniye = 25 * 60;
  let calisiyor = false;
  let zamanlayici = null;

  const gosterge = document.getElementById('zaman-gosterge');
  const baslatBtn = document.getElementById('zaman-baslat');
  const sifirlaBtn = document.getElementById('zaman-sifirla');
  const modKronometre = document.getElementById('mod-kronometre');
  const modGeriSayim = document.getElementById('mod-geri-sayim');
  const sureGirisiAlani = document.getElementById('sure-girisi-alani');
  const sureInput = document.getElementById('sure-input');

  function formatla(sn) {
    const s = Math.max(0, sn);
    const dk = Math.floor(s / 60);
    const saniyeK = s % 60;
    return String(dk).padStart(2, '0') + ':' + String(saniyeK).padStart(2, '0');
  }

  function goster() {
    gosterge.textContent = mod === 'up' ? formatla(saniye) : formatla(hedefSaniye - saniye);
  }

  function beepCal() {
    try {
      const ctx = new (window.AudioContext || window.webkitAudioContext)();
      const osc = ctx.createOscillator();
      const kazanc = ctx.createGain();
      osc.connect(kazanc);
      kazanc.connect(ctx.destination);
      osc.frequency.value = 720;
      kazanc.gain.setValueAtTime(0.15, ctx.currentTime);
      osc.start();
      osc.stop(ctx.currentTime + 0.35);
    } catch (e) { /* sessiz geç */ }
  }

  function tikla() {
    saniye += 1;
    if (mod === 'down' && saniye >= hedefSaniye) {
      saniye = hedefSaniye;
      durdur();
      gosterge.classList.add('bitti');
      beepCal();
    }
    goster();
  }

  function baslatDurdur() {
    if (calisiyor) {
      durdur();
    } else {
      calisiyor = true;
      baslatBtn.textContent = 'Duraklat';
      modKronometre.disabled = true;
      modGeriSayim.disabled = true;
      zamanlayici = setInterval(tikla, 1000);
    }
  }

  function durdur() {
    calisiyor = false;
    baslatBtn.textContent = 'Başlat';
    clearInterval(zamanlayici);
  }

  function sifirla() {
    durdur();
    saniye = 0;
    gosterge.classList.remove('bitti');
    modKronometre.disabled = false;
    modGeriSayim.disabled = false;
    goster();
  }

  modKronometre.addEventListener('click', function () {
    if (calisiyor) return;
    mod = 'up';
    modKronometre.classList.add('aktif');
    modGeriSayim.classList.remove('aktif');
    sureGirisiAlani.style.display = 'none';
    sifirla();
  });

  modGeriSayim.addEventListener('click', function () {
    if (calisiyor) return;
    mod = 'down';
    modGeriSayim.classList.add('aktif');
    modKronometre.classList.remove('aktif');
    sureGirisiAlani.style.display = 'flex';
    sifirla();
  });

  sureInput.addEventListener('change', function () {
    const dk = Math.max(1, Math.min(180, parseInt(sureInput.value) || 25));
    sureInput.value = dk;
    hedefSaniye = dk * 60;
    if (!calisiyor) { saniye = 0; goster(); }
  });

  baslatBtn.addEventListener('click', baslatDurdur);
  sifirlaBtn.addEventListener('click', sifirla);

  goster();
</script>
</div>
"""
def render_shared_timer():
    if not SHEETS_READY:
        st.warning("Ortak kronometre için Google Sheets bağlantısı gerekiyor.")
        return

    ws = get_shared_timer_sheet()
    records = ws.get_all_values()
    
    # Veritabanındaki son durumu okuyoruz
    durum = records[1][0] if len(records) > 1 and len(records[1]) > 0 else "DURDU"
    baslangic_str = records[1][1] if len(records) > 1 and len(records[1]) > 1 else "0"

    col_btn1, col_btn2 = st.columns(2)
    if durum == "DURDU":
        if col_btn1.button("▶ Ortak Başlat", use_container_width=True):
            now_str = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3))).isoformat()
            ws.update([["CALISIYOR", now_str]], "A2")
            st.rerun()
    else:
        if col_btn1.button("⏸ Herkes İçin Durdur", use_container_width=True):
            ws.update([["DURDU", "0"]], "A2")
            st.rerun()

    if col_btn2.button("🔄 Eşitle", use_container_width=True, help="Diğer cihazdan başlatıldıysa süreyi çeker"):
        st.rerun()

    # Eğer çalışıyorsa, aradaki zaman farkını bulup sadece sayaç kısmını HTML ile akıcı gösteriyoruz
    if durum == "CALISIYOR" and baslangic_str != "0":
        baslangic = datetime.datetime.fromisoformat(baslangic_str)
        now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3)))
        diff_seconds = int((now - baslangic).total_seconds())
        if diff_seconds < 0: diff_seconds = 0
        
        mini_html = f"""
        <div style="font-family: 'Space Mono', monospace; font-size: 48px; font-weight: 700; text-align: center; color: #E8D9F5; padding: 15px 0;">
            <span id="shared-time"></span>
        </div>
        <script>
            let saniye = {diff_seconds};
            function formatla(sn) {{
                const dk = Math.floor(sn / 60);
                const saniyeK = sn % 60;
                return String(dk).padStart(2, '0') + ':' + String(saniyeK).padStart(2, '0');
            }}
            document.getElementById('shared-time').textContent = formatla(saniye);
            setInterval(() => {{
                saniye++;
                document.getElementById('shared-time').textContent = formatla(saniye);
            }}, 1000);
        </script>
        """
        components.html(mini_html, height=120)
    else:
        st.markdown("<div style=\"font-family: 'Space Mono', monospace; font-size: 48px; font-weight: 700; text-align: center; color: #E8D9F5; padding: 15px 0;\">00:00</div>", unsafe_allow_html=True)

def render_todo() -> None:
    with st.container(key="todo_card"):
        st.markdown(
            "<div class='arsiv-subtitle' style='margin-top:0;'>Çalışma Zamanlayıcısı</div>",
            unsafe_allow_html=True,
        )
        mod = st.radio("Zamanlayıcı Modu", ["Kişisel (Kronometre / Geri Sayım)", "Ortak Kronometre"], horizontal=True, label_visibility="collapsed")
        if mod == "Kişisel (Kronometre / Geri Sayım)":
            components.html(TIMER_WIDGET_HTML, height=215, scrolling=False)
        else:
            render_shared_timer()


def render_archive() -> None:
    with st.container(key="archive_card"):
        st.markdown("<h3 class='arsiv-h3'>Anılarımız</h3>", unsafe_allow_html=True)

        col1, col2 = st.columns(2)
        
        with col1:
            with st.expander("Slaytlar", expanded=False):
                for slayt in SLIDE_LINKS:
                    st.markdown(f"<div class='arsiv-caption' style='margin-top: 10px;'>{slayt['baslik']}</div>", unsafe_allow_html=True)
                    components.iframe(slayt["link"], height=260)

        with col2:
            with st.expander("Videolar", expanded=False):
                for video in VIDEO_LINKS:
                    st.markdown(f"<div class='arsiv-caption' style='margin-top: 10px;'>{video['baslik']}</div>", unsafe_allow_html=True)
                    st.video(video["link"])

# ---- kırmızı not kağıtları: bağımsız bir HTML/CSS/JS bileşeni ----
# Bunu ayrı bir bileşen olarak yazmamızın nedeni: Streamlit her tıklamada
# sunucu tarafında tüm sayfayı yeniden çalıştırıp yeniden çizer, bu da
# animasyonu her seferinde "kesip" baştan başlatır. Bu bileşen kendi
# iframe'i içinde, Streamlit'ten bağımsız, saf JS ile çalışıyor — bu yüzden
# animasyon pürüzsüz oluyor ve sayfanın geri kalanı hiç yeniden çizilmiyor.
def render_album() -> None:
    with st.container(key="album_card"):
        st.markdown("<h3 class='arsiv-h3'>Ömür Albümümüz</h3>", unsafe_allow_html=True)
        st.markdown("<div class='arsiv-tagline'>Senle her birini en mutlu ve en güzel şekilde dolduracağız bebeğim</div>", unsafe_allow_html=True)
        
        album_html = """
        <style>
          @import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,600;1,600&family=Manrope:wght@600&family=Space+Mono&display=swap');
          
          #album-widget { 
            font-family: 'Manrope', sans-serif; 
            color: #E8D9F5; 
            padding: 5px;
          }
          .album-container {
            position: relative;
            background: #23142B;
            border: 1px solid rgba(201,166,224,0.15);
            border-radius: 12px;
            box-shadow: inset 0 0 40px rgba(0,0,0,0.6), 0 15px 30px rgba(0,0,0,0.5);
            height: 320px;
            display: flex;
            overflow: hidden;
          }
          /* Albümün ortasındaki defter kıvrımı gölgesi */
          .album-container::before {
            content: '';
            position: absolute; left: 50%; top: 0; bottom: 0;
            width: 40px; transform: translateX(-50%);
            background: linear-gradient(to right, transparent, rgba(0,0,0,0.35) 45%, rgba(0,0,0,0.6) 50%, rgba(0,0,0,0.35) 55%, transparent);
            z-index: 5; pointer-events: none;
          }
          /* Sarmal (Spiral) Cilt Çizgisi */
          .album-container::after {
            content: '';
            position: absolute;
            left: 50%; top: 15px; bottom: 15px;
            width: 44px; transform: translateX(-50%);
            z-index: 10;
            opacity: 0.25; /* Sarmalı saydamlaştırıp silikleştiren kod */
            /* 1: Sol delikler, 2: Sağ delikler, 3: Sarmal Teli */
            background-image: 
                radial-gradient(circle at 8px 15px, #110917 5px, transparent 6px),
                radial-gradient(circle at 36px 15px, #110917 5px, transparent 6px),
                linear-gradient(20deg, transparent 16px, #9a7eb0 17px, #E8D9F5 19px, #9a7eb0 21px, transparent 23px);
            background-size: 44px 30px; /* 30 pikselde bir tekrar eder */
            background-repeat: repeat-y;
            filter: blur(0.8px) drop-shadow(0px 2px 3px rgba(0,0,0,0.6)); /* Sarmalı blurlayan ve gölgeyi yumuşatan kod */
          }
          /* Sayfa Katmanları */
          .album-page {
            position: absolute;
            top: 0; left: 0; right: 0; bottom: 0;
            display: flex;
            z-index: 20;
            opacity: 0;
            transform: scale(0.96) translateY(10px);
            transition: all 0.6s cubic-bezier(0.4, 0, 0.2, 1);
            pointer-events: none;
          }
          .album-page.active {
            opacity: 1;
            transform: scale(1) translateY(0);
            pointer-events: auto;
          }
          .page-half {
            flex: 1;
            padding: 20px;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            gap: 15px;
          }
          .photo-frame {
            width: 140px; height: 125px;
            border: 2px dashed rgba(201,166,224,0.3);
            border-radius: 4px;
            background: rgba(255,255,255,0.02);
            display: flex; align-items: center; justify-content: center;
            text-align: center;
            color: rgba(232,217,245,0.6);
            font-family: 'Cormorant Garamond', serif;
            font-size: 20px; font-weight: 600;
            line-height: 1.15;
            box-shadow: 0 4px 10px rgba(0,0,0,0.3);
            transition: border-color 0.3s, color 0.3s;
          }
          .photo-frame:hover {
            border-color: rgba(201,166,224,0.7);
            color: rgba(232,217,245,0.9);
          }
          /* Alt Navigasyon */
          .nav-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-top: 15px;
            padding: 0 5px;
          }
          .page-indicator {
            font-size: 11px;
            color: rgba(232,217,245,0.4);
            font-family: 'Space Mono', monospace;
            letter-spacing: 2px;
          }
          .btn {
            background: linear-gradient(135deg, #4E2A6B, #1C1225);
            border: 1px solid rgba(201,166,224,0.4);
            color: #E8D9F5;
            padding: 8px 16px;
            border-radius: 999px;
            cursor: pointer;
            font-family: 'Manrope', sans-serif;
            font-size: 12px; font-weight: 600;
            transition: all 0.2s;
          }
          .btn:hover { background: #C9A6E0; color: #1C1225; border-color: #C9A6E0; }
          @media (max-width: 520px) {
            .album-container { height: 280px; }
            .album-container::after { width: 32px; background-size: 32px 26px; opacity: 0.2; }
            .page-half { padding: 10px 8px; gap: 10px; }
            .photo-frame { width: 100%; max-width: 118px; height: 102px; font-size: 15px; padding: 4px; }
            .nav-bar { flex-wrap: wrap; gap: 8px; }
            .btn { padding: 7px 12px; font-size: 11.5px; }
          }
        </style>

        <div id="album-widget">
          <div class="album-container">
            <!-- SAYFA 1 -->
            <div id="sayfa-1" class="album-page active">
              <div class="page-half">
                <div class="photo-frame" style="transform: rotate(-4deg);">İlk<br>buluşmamız</div>
                <div class="photo-frame" style="transform: rotate(2deg);">Senle ilk<br>date'imiz</div>
              </div>
              <div class="page-half">
                <div class="photo-frame" style="transform: rotate(-2deg);">İlk yaptığımız<br>yemek</div>
                <div class="photo-frame" style="transform: rotate(3deg);">İlk<br>tatilimiz</div>
              </div>
            </div>
            <!-- SAYFA 2 -->
            <div id="sayfa-2" class="album-page">
              <div class="page-half" style="flex: 2;">
                <div style="font-family: 'Cormorant Garamond', serif; font-size: 44px; color: #C9A6E0; font-style: italic; text-align: center; line-height: 1.3;">
                  ...ve<br>Daha Niceleri
                </div>
              </div>
            </div>
          </div>

          <div class="nav-bar">
            <div class="page-indicator">SAYFA <span id="sayfa-no">1</span> / 2</div>
            <div>
              <button id="btn-geri" class="btn" style="display:none; margin-right: 8px;">⬅ Önceki Sayfa</button>
              <button id="btn-ileri" class="btn">Sonraki Sayfa ➔</button>
            </div>
          </div>
        </div>

        <script>
          const s1 = document.getElementById('sayfa-1');
          const s2 = document.getElementById('sayfa-2');
          const bIleri = document.getElementById('btn-ileri');
          const bGeri = document.getElementById('btn-geri');
          const no = document.getElementById('sayfa-no');

          bIleri.addEventListener('click', () => {
            s1.classList.remove('active');
            s2.classList.add('active');
            bIleri.style.display = 'none';
            bGeri.style.display = 'inline-block';
            no.textContent = '2';
          });

          bGeri.addEventListener('click', () => {
            s2.classList.remove('active');
            s1.classList.add('active');
            bGeri.style.display = 'none';
            bIleri.style.display = 'inline-block';
            no.textContent = '1';
          });
        </script>
        """
        components.html(album_html, height=410, scrolling=False)
NOTE_WIDGET_TEMPLATE = """
<div id="not-widget">
<style>
  #not-widget { font-family: 'Manrope', sans-serif; }
  #not-buton {
    width: 100%;
    background: linear-gradient(135deg, #4E2A6B, #1C1225);
    border: 1px solid rgba(201,166,224,0.4);
    color: #E8D9F5;
    border-radius: 999px;
    padding: 10px 18px;
    font-family: 'Manrope', sans-serif;
    font-weight: 600;
    font-size: 14px;
    cursor: pointer;
    transition: all .2s ease;
  }
  #not-buton:hover { background: #C9A6E0; color: #1C1225; border-color: #C9A6E0; }

  #kagit-alani {
    position: relative;
    margin-top: 18px;
    height: 340px;
    overflow-y: auto;
    overflow-x: hidden;
  }
  #kagit-alani:empty::before {
    content: "Henüz bir not okumadın. Butona bas.";
    display: block;
    color: rgba(232,217,245,0.35);
    font-size: 13px;
    padding-top: 24px;
    text-align: center;
  }

  .kagit-konum {
    position: absolute;
    left: 50%;
    width: 150px;
    margin-left: -75px;
  }
  .kagit {
    background: linear-gradient(160deg, #c9505c, #8e2836);
    color: #fdeceb;
    font-size: 12.5px;
    line-height: 1.45;
    padding: 16px 14px 14px 14px;
    border-radius: 3px;
    box-shadow: 0 12px 22px -10px rgba(0,0,0,0.65);
    position: relative;
    opacity: 0;
    transform: translateY(-22px) scale(0.9);
  }
  .kagit.goster {
    animation: dropIn .45s cubic-bezier(.2,.8,.3,1.05) forwards;
  }
  .kagit::before {
    content: '';
    position: absolute;
    top: -6px;
    left: 50%;
    transform: translateX(-50%);
    width: 11px;
    height: 11px;
    border-radius: 50%;
    background: #C9A6E0;
    box-shadow: 0 2px 4px rgba(0,0,0,0.4);
  }
  @keyframes dropIn { to { opacity: 1; transform: translateY(0) scale(1); } }

  #temizle-link {
    display: inline-block;
    margin-top: 8px;
    font-size: 11px;
    color: rgba(232,217,245,0.4);
    text-decoration: none;
    cursor: pointer;
  }
  #temizle-link:hover { color: #C9A6E0; }
</style>

<button id="not-buton">💌 Bir Not Oku</button>
<div id="kagit-alani"></div>
<a id="temizle-link" href="#">kağıtları topla</a>

<script>
  const notlar = __NOTLAR_JSON__;

  function karistir(dizi) {
    for (let i = dizi.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [dizi[i], dizi[j]] = [dizi[j], dizi[i]];
    }
    return dizi;
  }

  let havuz = karistir(notlar.slice());
  let sayac = 0;
  const alan = document.getElementById('kagit-alani');

  document.getElementById('not-buton').addEventListener('click', function () {
    if (havuz.length === 0) havuz = karistir(notlar.slice());
    const metin = havuz.pop();
    sayac += 1;

    const konum = document.createElement('div');
    konum.className = 'kagit-konum';
    const aci = (Math.random() * 22 - 11).toFixed(1);
    const dx = (Math.random() * 36 - 18).toFixed(0);
    konum.style.transform = 'translateX(' + dx + 'px) rotate(' + aci + 'deg)';
    konum.style.top = ((sayac - 1) * 14) + 'px';
    konum.style.zIndex = String(sayac);

    const kagit = document.createElement('div');
    kagit.className = 'kagit';
    kagit.textContent = metin;
    konum.appendChild(kagit);
    alan.appendChild(konum);

    requestAnimationFrame(function () {
      requestAnimationFrame(function () { kagit.classList.add('goster'); });
    });
    konum.scrollIntoView({ behavior: 'smooth', block: 'end' });
  });

  document.getElementById('temizle-link').addEventListener('click', function (e) {
    e.preventDefault();
    alan.innerHTML = '';
    sayac = 0;
  });
</script>
</div>
"""        
@st.cache_resource(show_spinner=False)
def _get_or_create_worksheet(
    title: str,
    rows: int,
    cols: int,
    init_values: tuple[tuple[str, ...], ...],
    init_range: str,
):
    for ws in _sheet.spreadsheet.worksheets():
        if ws.title == title:
            return ws
    ws = _sheet.spreadsheet.add_worksheet(title, rows, cols)
    ws.update([list(r) for r in init_values], init_range)
    return ws


def get_messages_sheet():
    if not SHEETS_READY:
        return None
    return _get_or_create_worksheet(
        "Mesajlar",
        100,
        5,
        (("Tarih", "Mesaj", "Okundu_mu", "Gonderen", "Hedef_Tarih"),),
        "A1",
    )


@st.cache_data(ttl=60, show_spinner=False)
def get_messages_records() -> list[list[str]]:
    msg_sheet = get_messages_sheet()
    if msg_sheet is None:
        return []
    return msg_sheet.get_all_values()


def get_unread_surprise_message():
    """Vadesi gelmiş ilk okunmamış sürpriz mesajı döndürür (60 sn önbellekli)."""
    if not SHEETS_READY:
        return None, None, -1, ""
    if "just_sent" not in st.session_state:
        st.session_state.just_sent = False

    msg_sheet = get_messages_sheet()
    if msg_sheet is None:
        return None, None, -1, ""

    try:
        records = get_messages_records()
    except Exception:
        return msg_sheet, None, -1, ""

    bugun = turkiye_bugunu()
    for i, row in enumerate(records):
        if i == 0:
            continue
        if len(row) >= 3 and row[2] == "FALSE":
            gndrn = row[3] if len(row) >= 4 else "Gizemli Biri"
            hdf_trh = row[4] if len(row) >= 5 else ""

            goster = False
            if not hdf_trh:
                goster = True
            else:
                try:
                    hdf_dt = datetime.datetime.strptime(hdf_trh, "%d.%m.%Y").date()
                    if bugun >= hdf_dt:
                        goster = True
                except ValueError:
                    goster = True  # Tarih formatı bozuksa mesaj içeride kilitli kalmasın

            if goster:
                return msg_sheet, row[1], i + 1, gndrn

    return msg_sheet, None, -1, ""


@st.dialog("Sürpriz Mesaj Yaz")
def mesaj_yaz_modal(msg_sheet):
    st.markdown("Sürpriz notunu aşağıya bırak. Seçtiğin zamana göre ekranında belirecek.", unsafe_allow_html=True)
    
    gonderen = st.radio("Kimden?", ["Yiğit Beyden", "Güzeller Güzeli Bi tanemden"], horizontal=True)
    mesaj_turu = st.radio("Mesaj Türü", ["Âna bir anektod", "Geleceğe bir not"], horizontal=True)
    
    hedef_tarih_str = ""
    if mesaj_turu == "Geleceğe bir not":
        hedef_tarih_str = st.text_input("Hangi tarihte açılsın?", placeholder="GG.AA.YYYY (Örn: 24.11.2026)")
        
    yeni_mesaj = st.text_area("Mesaj", label_visibility="collapsed", placeholder="İçinden geçenleri yaz...")
    
    if st.button("Gönder", use_container_width=True):
        if yeni_mesaj.strip():
            if mesaj_turu == "Geleceğe bir not":
                try:
                    # Tarih formatını kontrol et
                    datetime.datetime.strptime(hedef_tarih_str, "%d.%m.%Y")
                except ValueError:
                    st.error("Lütfen tarihi örnekteki gibi GG.AA.YYYY formatında gir (Örn: 24.11.2026)")
                    return
                    
            tarih = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3))).isoformat()
            msg_sheet.append_row([tarih, yeni_mesaj.strip(), "FALSE", gonderen, hedef_tarih_str])
            get_messages_records.clear()
            # Gönderen kişinin ekranında bildirim çıkmaması için o anlık oturum damgası basıyoruz
            st.session_state.just_sent = True
            st.rerun()

@st.dialog("Sana Bir Mesaj Var! 💌")
def mesaj_oku_modal(msg_sheet, mesaj_metni, row_index):
    st.markdown(f"<div style='font-size:18px; text-align:center; padding: 20px 0; color: #E8D9F5; font-family: \"Manrope\", sans-serif;'>{mesaj_metni}</div>", unsafe_allow_html=True)
    if st.button("Okudum, kalbime sakladım", use_container_width=True):
        # Okunduğu an veritabanında TRUE olur ve kalıcı olarak imha edilmiş gibi görünmez olur
        msg_sheet.update_cell(row_index, 3, "TRUE")
        get_messages_records.clear()
        st.rerun()


def get_shared_timer_sheet():
    if not SHEETS_READY:
        return None
    return _get_or_create_worksheet(
        "OrtakKronometre",
        10,
        2,
        (("Durum", "Baslangic_Tarihi"), ("DURDU", "0")),
        "A1",
    )


def get_budget_sheet():
    """Google Sheets içinde 'ButcePlanlayici' sekmesini döndürür; yoksa otomatik oluşturur."""
    if not SHEETS_READY:
        return None
    return _get_or_create_worksheet(
        "ButcePlanlayici",
        10,
        2,
        (("Guncelleme_Tarihi", "State_JSON"),),
        "A1:B1",
    )


def render_surprise_banner() -> None:
    """Okunmamış sürpriz mesaj varsa ana sayfa üstünde mobilde de görünen bildirim gösterir."""
    msg_sheet, unread_msg, unread_row, gonderen_etiketi = get_unread_surprise_message()
    if not (msg_sheet and unread_msg and not st.session_state.get("just_sent", False)):
        return

    import html as _html
    safe_sender = _html.escape(str(gonderen_etiketi))
    col_msg, col_btn = st.columns([3.4, 1.1], vertical_alignment="center")
    with col_msg:
        st.markdown(
            "<div class='surprise-top-banner'>"
            f"<div class='surprise-top-text'><span class='surprise-top-tag'>💌 SÜRPRİZ</span>"
            f"<strong>{safe_sender}</strong> sana bir mesaj bıraktı!</div>"
            "</div>",
            unsafe_allow_html=True,
        )
    with col_btn:
        if st.button("💌 Mesajı Aç", key="top_surprise_open_btn", use_container_width=True):
            mesaj_oku_modal(msg_sheet, unread_msg, unread_row)


def render_note_sidebar() -> None:
    with st.sidebar:
        st.markdown("<h3 class='arsiv-h3' style='font-size:22px;'>Sana bir notum var</h3>", unsafe_allow_html=True)
        html = NOTE_WIDGET_TEMPLATE.replace("__NOTLAR_JSON__", json.dumps(NOTES, ensure_ascii=False))
        components.html(html, height=430, scrolling=False)

        st.markdown("<hr style='margin: 30px 0 20px 0;'>", unsafe_allow_html=True)

        if SHEETS_READY:
            msg_sheet, unread_msg, unread_row, gonderen_etiketi = get_unread_surprise_message()
            if msg_sheet is None:
                return

            if unread_msg and not st.session_state.get("just_sent", False):
                st.markdown("<div class='arsiv-eyebrow' style='color:#C9A6E0; text-align:center;'>SÜRPRİZ!</div>", unsafe_allow_html=True)
                if st.button(f"💌 {gonderen_etiketi}'den bir mesajın var!", use_container_width=True):
                    mesaj_oku_modal(msg_sheet, unread_msg, unread_row)
            else:
                if st.button("📝 Yeni Sürpriz Mesaj Yaz", use_container_width=True):
                    mesaj_yaz_modal(msg_sheet)

PARK_SIM_HTML = r'''<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Paralel Park Simülatörü — Kural 2 (Teker &amp; Beyaz Çizgi Yöntemi)</title>
  <style>
    :root {
      --bg: #0b1120;
      --panel: #111827;
      --panel-2: #0f172a;
      --border: #1f2937;
      --border-light: #334155;
      --text: #f1f5f9;
      --muted: #94a3b8;
      --amber: #f59e0b;
      --cyan: #06b6d4;
      --emerald: #10b981;
      --rose: #ef4444;
      --yellow: #f5c418;
    }

    * {
      box-sizing: border-box;
      margin: 0;
      padding: 0;
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    }

    body {
      background: var(--bg);
      color: var(--text);
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      overflow-x: hidden;
    }

    /* Header */
    header {
      background: rgba(15, 23, 42, 0.96);
      border-bottom: 1px solid var(--border);
      padding: 10px 16px;
      position: sticky;
      top: 0;
      z-index: 40;
      backdrop-filter: blur(8px);
    }

    .header-inner {
      max-width: 1520px;
      margin: 0 auto;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
    }

    .brand {
      display: flex;
      align-items: center;
      gap: 10px;
    }

    .brand-icon {
      width: 36px;
      height: 36px;
      border-radius: 10px;
      background: linear-gradient(135deg, #f5c418, #f97316);
      color: #0b1120;
      font-weight: 900;
      font-size: 18px;
      display: flex;
      align-items: center;
      justify-content: center;
      box-shadow: 0 4px 14px rgba(245, 196, 24, 0.25);
    }

    .brand-title {
      font-size: 15px;
      font-weight: 800;
      letter-spacing: -0.01em;
      line-height: 1.2;
    }

    .brand-sub {
      font-size: 11px;
      color: var(--muted);
    }

    .mode-tabs {
      display: inline-flex;
      background: #090d16;
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 4px;
      gap: 4px;
    }

    .mode-tab {
      border: none;
      background: transparent;
      color: var(--muted);
      font-size: 12px;
      font-weight: 700;
      padding: 7px 12px;
      border-radius: 8px;
      cursor: pointer;
      transition: all 0.15s ease;
    }

    .mode-tab:hover {
      color: #fff;
    }

    .mode-tab.active {
      background: linear-gradient(135deg, #06b6d4, #2563eb);
      color: #fff;
      box-shadow: 0 2px 10px rgba(6, 182, 212, 0.3);
    }

    /* Main Layout */
    main {
      flex: 1;
      max-width: 1520px;
      width: 100%;
      margin: 0 auto;
      padding: 12px 14px 18px;
      display: grid;
      grid-template-columns: 270px 1fr 270px;
      gap: 12px;
      align-items: start;
    }

    @media (max-width: 1120px) {
      main {
        grid-template-columns: 210px 1fr 210px;
      }
    }

    @media (max-width: 768px) {
      main {
        grid-template-columns: 1fr;
        padding: 10px 10px 16px;
      }
      .header-inner {
        justify-content: center;
      }
      .mode-tabs {
        width: 100%;
        justify-content: center;
        flex-wrap: wrap;
      }
      .mode-tab {
        flex: 1 1 auto;
        text-align: center;
        padding: 7px 8px;
        font-size: 11px;
      }
      .steer-grid {
        grid-template-columns: 1fr !important;
        justify-items: center;
        text-align: center;
      }
      .steer-btns {
        width: 100%;
      }
      .steer-info {
        text-align: center !important;
      }
      .drive-btn {
        padding: 11px 10px;
        font-size: 13px;
      }
      .action-row {
        justify-content: center;
      }
    }

    /* Fullscreen Cockpit Mode */
    body.fullscreen-cockpit header {
      display: none;
    }

    body.fullscreen-cockpit main {
      max-width: 100%;
      height: 100vh;
      padding: 8px;
      grid-template-columns: 260px 1fr 260px;
      align-items: stretch;
    }

    body.fullscreen-cockpit .fs-hide {
      display: none !important;
    }

    /* Cards */
    .card {
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 16px;
      overflow: hidden;
      box-shadow: 0 10px 26px rgba(0, 0, 0, 0.35);
    }

    .card-header {
      padding: 8px 12px;
      background: rgba(15, 23, 42, 0.9);
      border-bottom: 1px solid var(--border);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      font-size: 12px;
      font-weight: 700;
    }

    .badge {
      font-size: 10px;
      font-weight: 800;
      padding: 2px 8px;
      border-radius: 999px;
      background: rgba(6, 182, 212, 0.15);
      color: #67e8f9;
      border: 1px solid rgba(6, 182, 212, 0.3);
    }

    .badge.amber {
      background: rgba(245, 158, 11, 0.16);
      color: #fcd34d;
      border-color: rgba(245, 158, 11, 0.35);
    }

    .badge.emerald {
      background: rgba(16, 185, 129, 0.16);
      color: #6ee7b7;
      border-color: rgba(16, 185, 129, 0.35);
    }

    /* Mirror Containers */
    .mirror-card {
      position: relative;
      border: 2px solid var(--border);
      transition: border-color 0.2s, box-shadow 0.2s;
    }

    .mirror-card.highlight {
      border-color: var(--amber);
      box-shadow: 0 0 0 2px rgba(245, 158, 11, 0.55), 0 0 24px rgba(245, 158, 11, 0.35);
      animation: pulseBorder 1.5s infinite ease-in-out;
    }

    @keyframes pulseBorder {
      0%, 100% { box-shadow: 0 0 0 2px rgba(245, 158, 11, 0.6), 0 0 20px rgba(245, 158, 11, 0.3); }
      50% { box-shadow: 0 0 0 3px rgba(34, 211, 238, 0.8), 0 0 26px rgba(34, 211, 238, 0.4); }
    }

    .mirror-wrap {
      position: relative;
      width: 100%;
      aspect-ratio: 3 / 4;
      background: #090d16;
    }

    .quarter-wrap {
      position: relative;
      width: 100%;
      aspect-ratio: 16 / 10;
      background: #090d16;
    }

    .main-wrap {
      position: relative;
      width: 100%;
      aspect-ratio: 16 / 9;
      background: #0f172a;
    }

    canvas {
      display: block;
      width: 100%;
      height: 100%;
    }

    .look-pill {
      display: none;
      position: absolute;
      bottom: 8px;
      left: 50%;
      transform: translateX(-50%);
      background: var(--amber);
      color: #0b1120;
      font-size: 10px;
      font-weight: 900;
      padding: 3px 10px;
      border-radius: 999px;
      white-space: nowrap;
      box-shadow: 0 4px 12px rgba(0, 0, 0, 0.45);
      z-index: 5;
    }

    .mirror-card.highlight .look-pill {
      display: block;
    }

    .right-col {
      display: flex;
      flex-direction: column;
      gap: 12px;
    }

    .center-col {
      display: flex;
      flex-direction: column;
      gap: 10px;
    }

    /* View Switcher Buttons */
    .view-btns {
      display: flex;
      align-items: center;
      gap: 6px;
      flex-wrap: wrap;
    }

    .btn-sm {
      border: 1px solid var(--border-light);
      background: #1e293b;
      color: #e2e8f0;
      font-size: 11px;
      font-weight: 700;
      padding: 5px 9px;
      border-radius: 8px;
      cursor: pointer;
      transition: all 0.15s;
    }

    .btn-sm:hover {
      background: #334155;
    }

    .btn-sm.active {
      background: var(--amber);
      color: #0b1120;
      border-color: var(--amber);
    }

    /* Controls Panel */
    .controls-body {
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }

    .drive-row {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
    }

    .drive-btn {
      border: none;
      border-radius: 12px;
      padding: 13px 14px;
      font-size: 14px;
      font-weight: 800;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
      transition: transform 0.08s, box-shadow 0.15s, background 0.15s;
      user-select: none;
    }

    .drive-btn:active {
      transform: scale(0.98);
    }

    .drive-btn.fwd {
      background: linear-gradient(135deg, #10b981, #059669);
      color: #042f2e;
      box-shadow: 0 4px 14px rgba(16, 185, 129, 0.28);
    }

    .drive-btn.rev {
      background: linear-gradient(135deg, #38bdf8, #2563eb);
      color: #fff;
      box-shadow: 0 4px 14px rgba(37, 99, 235, 0.3);
    }

    .drive-btn.stop-active {
      background: linear-gradient(135deg, #ef4444, #dc2626) !important;
      color: #fff !important;
      box-shadow: 0 0 0 3px rgba(239, 68, 68, 0.35), 0 6px 18px rgba(239, 68, 68, 0.45) !important;
      animation: stopPulse 0.9s infinite ease-in-out;
    }

    @keyframes stopPulse {
      0%, 100% { transform: scale(1); }
      50% { transform: scale(1.015); }
    }

    /* Steering Row */
    .steer-grid {
      display: grid;
      grid-template-columns: 1fr auto 1fr;
      gap: 10px;
      align-items: center;
      background: #0b1120;
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 8px 10px;
    }

    .steer-btns {
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
    }

    .steer-btn {
      flex: 1;
      min-width: 78px;
      border: 1px solid var(--border-light);
      background: #1e293b;
      color: #f8fafc;
      font-size: 12px;
      font-weight: 700;
      padding: 9px 8px;
      border-radius: 9px;
      cursor: pointer;
      transition: all 0.15s;
    }

    .steer-btn:hover {
      background: #334155;
    }

    .steer-btn.active {
      background: #f59e0b;
      color: #0b1120;
      border-color: #f59e0b;
    }

    .wheel-widget {
      width: 64px;
      height: 64px;
      cursor: grab;
      touch-action: none;
      display: flex;
      align-items: center;
      justify-content: center;
      position: relative;
    }

    .wheel-widget:active {
      cursor: grabbing;
    }

    .steer-info {
      text-align: right;
      font-size: 11px;
    }

    .steer-info .val {
      font-size: 13px;
      font-weight: 800;
      color: #fcd34d;
    }

    /* Action Toolbar */
    .action-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
      justify-content: space-between;
    }

    .action-group {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }

    .action-btn {
      border: 1px solid var(--border-light);
      background: #1e293b;
      color: #e2e8f0;
      font-size: 12px;
      font-weight: 700;
      padding: 8px 11px;
      border-radius: 10px;
      cursor: pointer;
      transition: all 0.15s;
    }

    .action-btn:hover {
      background: #334155;
    }

    .action-btn.on {
      background: rgba(6, 182, 212, 0.2);
      border-color: #22d3ee;
      color: #67e8f9;
    }

    .action-btn.finish {
      background: linear-gradient(135deg, #f59e0b, #ea580c);
      border-color: transparent;
      color: #0b1120;
      font-weight: 800;
    }

    /* Sensor Pills (Rehber Açık) */
    .sensors-grid {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 6px;
    }

    @media (max-width: 640px) {
      .sensors-grid {
        grid-template-columns: repeat(2, 1fr);
      }
    }

    .sensor-pill {
      background: #0b1120;
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 6px 8px;
      font-size: 10px;
    }

    .sensor-pill .lbl {
      color: var(--muted);
      font-weight: 600;
      margin-bottom: 2px;
    }

    .sensor-pill .st {
      font-size: 11px;
      font-weight: 800;
      color: #e2e8f0;
    }

    .sensor-pill.ok {
      border-color: rgba(16, 185, 129, 0.5);
      background: rgba(16, 185, 129, 0.08);
    }

    .sensor-pill.ok .st {
      color: #6ee7b7;
    }

    .sensor-pill.warn {
      border-color: rgba(245, 158, 11, 0.5);
      background: rgba(245, 158, 11, 0.08);
    }

    .sensor-pill.warn .st {
      color: #fcd34d;
    }

    /* Guidance Banner */
    .guide-banner {
      background: rgba(15, 23, 42, 0.9);
      border: 1px solid rgba(56, 189, 248, 0.3);
      border-radius: 10px;
      padding: 8px 11px;
      font-size: 12px;
      line-height: 1.4;
      color: #e2e8f0;
      display: flex;
      align-items: center;
      gap: 8px;
    }

    /* Toast / Warning Overlay on Main Canvas */
    .canvas-toast {
      position: absolute;
      top: 10px;
      left: 50%;
      transform: translateX(-50%);
      background: rgba(15, 23, 42, 0.92);
      border: 1px solid var(--border-light);
      color: #fff;
      padding: 7px 14px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 700;
      pointer-events: none;
      opacity: 0;
      transition: opacity 0.2s;
      z-index: 10;
      text-align: center;
      max-width: 92%;
      box-shadow: 0 6px 20px rgba(0, 0, 0, 0.45);
    }

    .canvas-toast.show {
      opacity: 1;
    }

    .canvas-toast.danger {
      background: rgba(185, 28, 28, 0.95);
      border-color: #f87171;
    }

    .canvas-toast.warning {
      background: rgba(180, 83, 9, 0.95);
      border-color: #fbbf24;
    }

    .canvas-toast.success {
      background: rgba(4, 120, 87, 0.95);
      border-color: #34d399;
    }

    /* Quiz & Watch Panels */
    .hidden {
      display: none !important;
    }

    .quiz-box {
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }

    .quiz-q {
      background: rgba(245, 158, 11, 0.1);
      border: 1px solid rgba(245, 158, 11, 0.35);
      border-radius: 12px;
      padding: 10px 12px;
    }

    .quiz-q-title {
      font-size: 11px;
      font-weight: 800;
      color: #fcd34d;
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }

    .quiz-q-text {
      font-size: 13px;
      font-weight: 700;
      margin-top: 4px;
      line-height: 1.4;
    }

    .quiz-opts {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
    }

    @media (max-width: 640px) {
      .quiz-opts {
        grid-template-columns: 1fr;
      }
    }

    .quiz-opt {
      text-align: left;
      background: #0b1120;
      border: 1px solid var(--border-light);
      color: #e2e8f0;
      padding: 9px 11px;
      border-radius: 10px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.15s;
    }

    .quiz-opt:hover:not(:disabled) {
      background: #1e293b;
      border-color: #64748b;
    }

    .quiz-opt.correct {
      background: rgba(16, 185, 129, 0.2);
      border-color: #34d399;
      color: #a7f3d0;
    }

    .quiz-opt.wrong {
      background: rgba(239, 68, 68, 0.2);
      border-color: #f87171;
      color: #fecaca;
    }

    .quiz-fb {
      font-size: 12px;
      padding: 9px 11px;
      border-radius: 10px;
      line-height: 1.4;
    }

    .quiz-fb.ok {
      background: rgba(16, 185, 129, 0.15);
      border: 1px solid rgba(16, 185, 129, 0.4);
      color: #a7f3d0;
    }

    .quiz-fb.err {
      background: rgba(239, 68, 68, 0.15);
      border: 1px solid rgba(239, 68, 68, 0.4);
      color: #fecaca;
    }

    /* Watch Slider */
    input[type="range"] {
      width: 100%;
      accent-color: #06b6d4;
      cursor: pointer;
    }

    /* Modal */
    .modal-backdrop {
      position: fixed;
      inset: 0;
      background: rgba(2, 6, 23, 0.8);
      backdrop-filter: blur(4px);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 16px;
      z-index: 60;
    }

    .modal-card {
      background: #111827;
      border: 1px solid var(--border-light);
      border-radius: 18px;
      max-width: 480px;
      width: 100%;
      padding: 18px;
      box-shadow: 0 20px 50px rgba(0, 0, 0, 0.6);
    }

    .score-item {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 8px 10px;
      background: #0b1120;
      border: 1px solid var(--border);
      border-radius: 10px;
      font-size: 12px;
      margin-bottom: 6px;
    }
  </style>
</head>
<body>

  <!-- HEADER -->
  <header>
    <div class="header-inner">
      <div class="brand">
        <div class="brand-icon">P</div>
        <div>
          <div class="brand-title">Paralel Park Simülatörü — Kural 2</div>
          <div class="brand-sub">Teker &amp; Beyaz Çizgi Yöntemi • Gerçekçi 3B Aynalar &amp; Kokpit</div>
        </div>
      </div>

      <div class="mode-tabs">
        <button id="tabSim" class="mode-tab active">🎮 Sürüş Simülasyonu</button>
        <button id="tabQuiz" class="mode-tab">🧠 İnteraktif Test</button>
        <button id="tabWatch" class="mode-tab">🎬 İzle &amp; Öğren</button>
      </div>
    </div>
  </header>

  <!-- MAIN WORKSPACE -->
  <main>
    <!-- LEFT COLUMN: SOL AYNA -->
    <section class="card mirror-card" id="cardLeftMirror">
      <div class="card-header">
        <span>🪞 Sol Ayna</span>
        <span id="badgeLeftMirror" class="badge">Normal Açı</span>
      </div>
      <div class="mirror-wrap">
        <canvas id="canvasLeftMirror"></canvas>
        <div class="look-pill">👁️ SOL TEKER &amp; BEYAZ ÇİZGİ!</div>
      </div>
    </section>

    <!-- CENTER COLUMN: MAIN VIEW + CONTROLS -->
    <section class="center-col">
      <!-- Main View Card -->
      <div class="card">
        <div class="card-header">
          <div class="view-btns">
            <button id="btnViewCockpit" class="btn-sm active">🚗 Sürücü Gözü (Kokpit)</button>
            <button id="btnViewTop" class="btn-sm">🗺️ Kuşbakışı</button>
          </div>
          <div class="view-btns">
            <button id="btnFullscreen" class="btn-sm">⛶ Tam Ekran Kokpit</button>
          </div>
        </div>
        <div class="main-wrap">
          <canvas id="canvasMain"></canvas>
          <div id="canvasToast" class="canvas-toast"></div>
        </div>
      </div>

      <!-- MODE 1: SÜRÜŞ SİMÜLASYONU CONTROLS -->
      <div id="panelSim" class="card">
        <div class="controls-body">
          <!-- Combined Drive / STOP Buttons -->
          <div class="drive-row">
            <button id="btnForward" class="drive-btn fwd">⬆️ İLERİ GİT</button>
            <button id="btnReverse" class="drive-btn rev">⬇️ GERİ GEL</button>
          </div>

          <!-- Steering Controls + Draggable Wheel -->
          <div class="steer-grid">
            <div class="steer-btns">
              <button id="btnSteerLeft" class="steer-btn">⬅️ Tam Sol</button>
              <button id="btnSteerStraight" class="steer-btn active">⬆️ Düzle</button>
              <button id="btnSteerRight" class="steer-btn">➡️ Tam Sağ</button>
            </div>
            <div id="wheelWidget" class="wheel-widget" title="Direksiyonu sürükleyerek çevirebilirsin">
              <svg id="wheelSvg" viewBox="0 0 100 100" width="58" height="58">
                <circle cx="50" cy="50" r="42" fill="none" stroke="#334155" stroke-width="10" />
                <circle cx="50" cy="50" r="42" fill="none" stroke="#64748b" stroke-width="2" />
                <rect x="46" y="3" width="8" height="12" rx="2" fill="#f5c418" />
                <path d="M12 50 L36 50 M64 50 L88 50 M50 64 L50 88" stroke="#334155" stroke-width="8" stroke-linecap="round" />
                <circle cx="50" cy="50" r="14" fill="#1e293b" stroke="#64748b" stroke-width="2" />
                <circle cx="50" cy="50" r="4" fill="#38bdf8" />
              </svg>
            </div>
            <div class="steer-info">
              <div style="color:var(--muted)">Direksiyon</div>
              <div id="steerReadout" class="val">Düz (0°)</div>
            </div>
          </div>

          <!-- Mirror, Speed, Guide/Exam, Finish, Reset -->
          <div class="action-row">
            <div class="action-group">
              <button id="btnMirrors" class="action-btn">🪞 Aynaları İndir</button>
              <button id="btnSpeed" class="action-btn on">🐢 Yavaş / Hassas</button>
              <button id="btnGuideToggle" class="action-btn on">👁️ Rehber Açık</button>
            </div>
            <div class="action-group">
              <button id="btnFinish" class="action-btn finish">✅ Parkı Bitir &amp; Değerlendir</button>
              <button id="btnResetSim" class="action-btn">🔄 Sıfırla</button>
            </div>
          </div>

          <!-- Live Guide & Sensors (hidden in Sınav Modu) -->
          <div id="guideContainer" class="fs-hide" style="display:flex; flex-direction:column; gap:8px;">
            <div id="guideBanner" class="guide-banner">
              <span>💡</span>
              <span id="guideText">Adım 1: Sağ arka kelebek camda 1 numaralı duba kaybolmak üzereyken dur.</span>
            </div>
            <div class="sensors-grid">
              <div id="sensQuarter" class="sensor-pill">
                <div class="lbl">Sağ Kelebek</div>
                <div class="st">İlerle...</div>
              </div>
              <div id="sensLeftRear" class="sensor-pill">
                <div class="lbl">Sol Arka Teker</div>
                <div class="st">Çizgi dışında</div>
              </div>
              <div id="sensRightRear" class="sensor-pill">
                <div class="lbl">Sağ Arka Teker</div>
                <div class="st">Sarı şerit dışı</div>
              </div>
              <div id="sensRightFront" class="sensor-pill">
                <div class="lbl">Sağ Ön &amp; Açı</div>
                <div class="st">0.0°</div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- MODE 2: İNTERAKTİF TEST PANEL -->
      <div id="panelQuiz" class="card hidden">
        <div class="card-header">
          <span>🧠 İnteraktif Test Modu (Kural 2)</span>
          <div class="view-btns">
            <button data-qspeed="0.5" class="btn-sm qspeed-btn">0.5x</button>
            <button data-qspeed="1" class="btn-sm qspeed-btn active">1x</button>
            <button id="btnQuizReset" class="btn-sm">↺ Başa Al</button>
          </div>
        </div>
        <div id="quizBody" class="quiz-box"></div>
      </div>

      <!-- MODE 3: İZLE & ÖĞREN PANEL -->
      <div id="panelWatch" class="card hidden">
        <div class="card-header">
          <span>🎬 İzle &amp; Öğren Modu (Kural 2)</span>
          <div class="view-btns">
            <button data-wspeed="0.5" class="btn-sm wspeed-btn">0.5x</button>
            <button data-wspeed="0.75" class="btn-sm wspeed-btn active">0.75x</button>
            <button data-wspeed="1" class="btn-sm wspeed-btn">1x</button>
          </div>
        </div>
        <div class="quiz-box">
          <div class="guide-banner">
            <span>📌</span>
            <span id="watchStepText">Adım 1: Paralel ilerleyip 1 numaralı dubayı sağ arka kelebek camda kaybetmeye ramak kala dur.</span>
          </div>
          <input id="watchSlider" type="range" min="0" max="1000" value="0" />
          <div class="action-row">
            <button id="btnWatchPlay" class="action-btn finish">▶ Oynat</button>
            <span id="watchPct" style="font-size:12px; font-weight:800; color:#67e8f9;">0%</span>
            <button id="btnWatchReset" class="action-btn">↺ Başa Al</button>
          </div>
        </div>
      </div>
    </section>

    <!-- RIGHT COLUMN: SAĞ AYNA + SAĞ ARKA KELEBEK CAM -->
    <section class="right-col">
      <div class="card mirror-card" id="cardRightMirror">
        <div class="card-header">
          <span>🪞 Sağ Ayna</span>
          <span id="badgeRightMirror" class="badge">Normal Açı</span>
        </div>
        <div class="mirror-wrap">
          <canvas id="canvasRightMirror"></canvas>
          <div class="look-pill">👁️ SARI ŞERİT &amp; KALDIRIM!</div>
        </div>
      </div>

      <div class="card mirror-card" id="cardQuarter">
        <div class="card-header">
          <span>🪟 Sağ Arka Kelebek Cam</span>
          <span class="badge amber">1 Nolu Duba</span>
        </div>
        <div class="quarter-wrap">
          <canvas id="canvasQuarter"></canvas>
          <div class="look-pill">👁️ 1 NOLU DUBAYA BAK!</div>
        </div>
      </div>
    </section>
  </main>

  <!-- EXAM / FINISH MODAL -->
  <div id="resultModal" class="modal-backdrop hidden">
    <div class="modal-card">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
        <h3 id="modalTitle" style="font-size:17px; font-weight:900;">Park Değerlendirmesi</h3>
        <button id="btnCloseModal" class="btn-sm">✕</button>
      </div>
      <div id="modalBody"></div>
      <div style="display:flex; gap:8px; margin-top:14px;">
        <button id="btnModalRetry" class="action-btn finish" style="flex:1; text-align:center;">🔄 Tekrar Dene</button>
        <button id="btnModalKeep" class="action-btn" style="flex:1; text-align:center;">Kapat</button>
      </div>
    </div>
  </div>

  <script>
    /**
     * =========================================================================
     * PARALEL PARK SİMÜLATÖRÜ — KURAL 2 (TEKER & BEYAZ ÇİZGİ YÖNTEMİ)
     * Single-File Zero-Dependency Engine
     * =========================================================================
     */

    // =========================================================================
    // 1. EXACT CALIBRATED WORLD & VEHICLE CONSTANTS (Meters)
    // =========================================================================
    const CAR_SPEC = {
      rearBumper: -0.72,
      frontBumper: 3.28,
      length: 4.00,
      width: 1.68,
      halfW: 0.84,
      wheelbase: 2.50,
      wheelY: 0.74,
      turnRadius: 3.30,
      deltaMax: Math.atan(2.50 / 3.30) // ~37.15 deg
    };

    const BAY = {
      whiteY: 0.00,
      yellowY1: 2.35,
      yellowY2: 2.95, // 100% SOLID FILLED #f5c418
      curbY: 2.95,
      curbOuterY: 3.80,
      rearX: -0.40,
      frontX: 6.40,
      coneRadius: 0.12
    };

    const CONES = [
      // Rear cones
      { x: -0.40, y: 0.00, label: '' },
      { x: -0.40, y: 1.40, label: '' },
      { x: -0.40, y: 2.75, label: '' },
      // Front cones (Reference cone "1" at (6.40, 0.00))
      { x: 6.40, y: 0.00, label: '1' },
      { x: 6.40, y: 1.40, label: '' },
      { x: 6.40, y: 2.75, label: '' }
    ];

    // Starting pose: 22cm clean lateral gap from cones (car right edge = -0.34m, cone edge = -0.12m)
    const START_POSE = { x: 2.10, y: -1.18, theta: 0 };

    // Single shared ideal stop X coordinate for quarter-window alignment across all modes
    const IDEAL_STOP_X = 6.55;

    // =========================================================================
    // 2. EXACT VERIFIED KURAL 2 AUTOMATED TRAJECTORY (For Quiz & Watch Modes)
    // =========================================================================
    const AUTO_PATH = (() => {
      const R = CAR_SPEC.turnRadius; // 3.30
      const alpha = 58.6 * Math.PI / 180; // ~1.0227 rad
      const x1 = IDEAL_STOP_X;
      const y1 = START_POSE.y; // -1.18

      // Center of Tam Sağ arc
      const cx1 = x1;
      const cy1 = y1 + R; // 2.12

      // End of Tam Sağ arc (where left rear tire crosses whiteY = 0.00)
      const x2 = cx1 - R * Math.sin(alpha); // ~3.733
      const y2 = cy1 - R * Math.cos(alpha); // ~0.400

      // Center of Tam Sol arc
      const cx2 = x2 - R * Math.sin(alpha); // ~0.916
      const cy2 = y2 + R * Math.cos(alpha); // ~2.120 - wait:
      // Actually for Tam Sol reverse from theta = -alpha to 0:
      // At theta = -alpha, rear axle is at (x2, y2).
      // Center of Tam Sol circle is perpendicular to car to the LEFT (-Y local):
      // Local -Y in world is (sin(theta), -cos(theta)).
      // So center = (x2 + R * sin(-alpha), y2 - R * cos(-alpha)) = (x2 - R*sin(alpha), y2 - R*cos(alpha))
      // Wait: let's verify! At theta = 0, rear axle is at (cx2, cy2 + R).
      // Let's check: y_end = cy2 + R = y2 - R*cos(alpha) + R = y2 + R*(1 - cos(alpha)) = 0.400 + 3.30*(1 - 0.521) = 1.981!
      const cxSol = x2 - R * Math.sin(alpha);
      const cySol = y2 - R * Math.cos(alpha);

      // Timeline t in [0, 1]:
      // [0.00 -> 0.28]: Drive forward to x = 6.55 (quarter window cone about to disappear)
      // [0.28 -> 0.36]: Pause & lower mirrors, turn steering Tam Sağ
      // [0.36 -> 0.68]: Reverse Tam Sağ until left rear tire crosses white line (theta = -alpha)
      // [0.68 -> 0.72]: Pause & turn steering Tam Sol
      // [0.72 -> 1.00]: Reverse Tam Sol until parallel (theta = 0) on solid yellow strip
      return {
        checkpoints: [0.28, 0.36, 0.68, 0.72, 0.995],
        sample(t) {
          t = Math.max(0, Math.min(1, t));
          if (t <= 0.28) {
            const u = t / 0.28;
            return {
              x: START_POSE.x + (x1 - START_POSE.x) * u,
              y: y1,
              theta: 0,
              steer: 0,
              mirrorsDown: false,
              mirrorAnim: 0,
              step: 0
            };
          } else if (t <= 0.36) {
            const u = (t - 0.28) / 0.08;
            return {
              x: x1,
              y: y1,
              theta: 0,
              steer: Math.min(1, u * 1.4),
              mirrorsDown: true,
              mirrorAnim: Math.min(1, u * 1.4),
              step: 1
            };
          } else if (t <= 0.68) {
            const u = (t - 0.36) / 0.32;
            const a = alpha * u;
            return {
              x: cx1 - R * Math.sin(a),
              y: cy1 - R * Math.cos(a),
              theta: -a,
              steer: 1,
              mirrorsDown: true,
              mirrorAnim: 1,
              step: 2
            };
          } else if (t <= 0.72) {
            const u = (t - 0.68) / 0.04;
            return {
              x: x2,
              y: y2,
              theta: -alpha,
              steer: 1 - 2 * u,
              mirrorsDown: true,
              mirrorAnim: 1,
              step: 3
            };
          } else {
            const u = (t - 0.72) / 0.28;
            const a = alpha * (1 - u);
            return {
              x: cxSol + R * Math.sin(a),
              y: cySol + R * Math.cos(a),
              theta: -a,
              steer: -1,
              mirrorsDown: true,
              mirrorAnim: 1,
              step: 4
            };
          }
        }
      };
    })();

    // =========================================================================
    // 3. QUIZ QUESTIONS (5 Critical Kural 2 Checkpoints)
    // =========================================================================
    const QUIZ_DATA = [
      {
        stopT: 0.28,
        focus: 'quarter',
        title: 'Durak 1: Kelebek Cam Hizası',
        q: '1 numaralı duba sağ arka kelebek camının arka köşesinde kaybolmak üzere. Şimdi ilk ne yapmalısın?',
        opts: [
          { text: 'Dur, sol ve sağ aynaları aşağı indir ve direksiyonu tam sağa kır.', ok: true, fb: 'Harika! Kural 2\'de önce dubayı kelebek camda yakalayıp durur, aynaları aşağı indirir ve tam sağ yaparız.' },
          { text: 'Durmadan direksiyonu tam sola kırıp ileri devam et.', ok: false, fb: 'İleri tam sol yaparsan park alanından tamamen uzaklaşırsın.' },
          { text: 'Aynaları indirmeden direksiyon düz şekilde geri gel.', ok: false, fb: 'Direksiyon düz geri gelirsen araç park alanına hiç girmez.' },
          { text: '1 numaralı dubayı tamamen geçip 2 metre daha ilerle.', ok: false, fb: 'Çok ileri gidersen geri manevrada ön dubaya çarparsın veya açın bozulur.' }
        ]
      },
      {
        stopT: 0.36,
        focus: 'left',
        title: 'Durak 2: Aynalar İndi & Tam Sağ',
        q: 'Aynaları aşağı indirdin ve direksiyonu tam sağa kırdın. Aynaları neden aşağı indirdik?',
        opts: [
          { text: 'Sol arka tekerin beyaz çizgiyi geçişini ve sağ tekerin sarı şeride yaklaşmasını net görmek için.', ok: true, fb: 'Aynen öyle! Aşağı inen sol aynada sol arka tekeri ve beyaz çizgiyi milimetrik takip edebilirsin.' },
          { text: 'Arkadaki araçların plakasını okumak için.', ok: false, fb: 'Hayır, park sırasında yerdeki beyaz çizgi ve sarı şeridi görmek için indirilir.' },
          { text: 'Ön kaputu daha iyi görmek için.', ok: false, fb: 'Yan aynalar arka tekerleri ve şeritleri gösterir.' },
          { text: 'Sadece sınav komisyonuna göstermek için, bakmaya gerek yok.', ok: false, fb: 'Kural 2\'nin en kritik referansı sol aynadaki sol arka teker ve beyaz çizgidir!' }
        ]
      },
      {
        stopT: 0.68,
        focus: 'left',
        title: 'Durak 3: Sol Arka Teker & Beyaz Çizgi',
        q: 'Tam sağ ile geri gelirken sol aynana baktın: Sol arka teker beyaz çizgiyi tam geçti! Şimdi ne yapmalısın?',
        opts: [
          { text: 'Hemen DUR! Direksiyonu TAM SOLA kır ve geri gelmeye devam et.', ok: true, fb: 'Mükemmel! Sol arka teker beyaz çizgiyi geçer geçmez durup doğrudan tam sol yapılır.' },
          { text: 'Direksiyonu düzleyip 1 metre daha düz geri gel.', ok: false, fb: 'Dikkat! Kural 2\'de düz geri gelinmez; düz geri gelirsen sağ arka teker kaldırıma çarpar!' },
          { text: 'Tam sağ ile biraz daha geri gelmeye devam et.', ok: false, fb: 'Daha fazla tam sağ gelirsen arka sağ teker kaldırıma vurur.' },
          { text: 'Vitesi ileriye (D) alıp öne çık.', ok: false, fb: 'Öne çıkmaya gerek yok, tam sol geri gelerek tek hamlede paralel oturacaksın.' }
        ]
      },
      {
        stopT: 0.72,
        focus: 'right',
        title: 'Durak 4: Tam Sol Manevrası',
        q: 'Direksiyonu tam sola kırdın ve geri geliyorsun. Artık hangi aynadan neyi kontrol etmelisin?',
        opts: [
          { text: 'Sağ aynadan aracın sarı şeride oturmasını ve kaldırıma paralel olmasını.', ok: true, fb: 'Doğru! Sağ aynada araç gövdesi sarı şerit ve kaldırımla paralel olduğunda park tamamlanır.' },
          { text: 'Sadece kelebek camına bakmaya devam etmelisin.', ok: false, fb: 'Kelebek cam görevi bitti, artık sağ aynadan sarı şerit ve kaldırım paralelliğine bakılır.' },
          { text: 'Direksiyonu tekrar tam sağa çevirmelisin.', ok: false, fb: 'Tam sağa çevirirsen aracın burnu dışarıda kalır ve kaldırıma çarparsın.' },
          { text: 'Gözünü kapatıp arkadaki dubaya değene kadar gitmelisin.', ok: false, fb: 'Dubaya değmek sınavda doğrudan kalma sebebidir!' }
        ]
      },
      {
        stopT: 0.995,
        focus: 'right',
        title: 'Durak 5: Parkın Tamamlanması',
        q: 'Araç kaldırıma paralel oldu ve sağ iki teker de komple sarı şeridin üzerinde. Park bitti mi?',
        opts: [
          { text: 'Evet! Dur, direksiyonu düzle (opsiyonel) ve parkı tamamla.', ok: true, fb: 'Tebrikler! İki sağ teker sarı şeritte, araç paralel ve dubalara/kaldırıma temas yok — tam puan!' },
          { text: 'Hayır, kaldırıma temas edene kadar geri gelmelisin.', ok: false, fb: 'Kaldırıma değmek sınavda kalma sebebidir.' },
          { text: 'Hayır, sol tekerler beyaz çizginin dışında kalmalı.', ok: false, fb: 'Araç tamamen beyaz çizginin içinde olmalıdır.' },
          { text: 'Hayır, tekrar tam sağ yapıp çıkmalısın.', ok: false, fb: 'Park başarıyla tamamlandı!' }
        ]
      }
    ];

    const WATCH_STEPS = [
      'Adım 1: Paralel ilerle. 1 numaralı duba sağ arka kelebek camda kaybolmaya ramak kala dur.',
      'Adım 2: Sol ve sağ aynaları aşağı indir, direksiyonu TAM SAĞA kır.',
      'Adım 3: Sol aynadan bakarak geri gel. Sol arka teker beyaz çizgiyi geçer geçmez dur!',
      'Adım 4: Direksiyonu doğrudan TAM SOLA kır (düz geri gelme!).',
      'Adım 5: Sağ aynadan sarı şeridi ve paralelliği izle; iki sağ teker sarı şeride oturunca dur!'
    ];

    // =========================================================================
    // 4. APPLICATION STATE
    // =========================================================================
    const state = {
      mode: 'sim',          // 'sim' | 'quiz' | 'watch'
      view: 'cockpit',      // 'cockpit' | 'top'
      fullscreen: false,

      // Live vehicle state
      car: {
        x: START_POSE.x,
        y: START_POSE.y,
        theta: START_POSE.theta,
        steer: 0,           // -1 (Tam Sol) to +1 (Tam Sağ)
        targetSteer: 0,
        driveDir: 0,        // -1 rev, 0 stop, +1 fwd
        mirrorsDown: false,
        mirrorAnim: 0       // 0 = normal (-7 deg), 1 = lowered (-22 deg)
      },

      // Sim settings
      slowSpeed: true,      // true = 0.75 m/s, false = 1.25 m/s
      guideOn: true,
      crashed: false,
      crashMsg: '',
      trail: [],

      // Quiz state
      quizT: 0,
      quizTargetT: QUIZ_DATA[0].stopT,
      quizIdx: -1,          // paused checkpoint index, or -1 if driving
      quizMoving: true,
      quizSpeed: 1,
      quizErrors: 0,
      quizDone: false,

      // Watch state
      watchT: 0,
      watchPlaying: false,
      watchSpeed: 0.75,

      toastTimer: null,
      lastTime: 0
    };

    // =========================================================================
    // 5. DOM REFERENCES
    // =========================================================================
    const el = {
      tabSim: document.getElementById('tabSim'),
      tabQuiz: document.getElementById('tabQuiz'),
      tabWatch: document.getElementById('tabWatch'),

      btnViewCockpit: document.getElementById('btnViewCockpit'),
      btnViewTop: document.getElementById('btnViewTop'),
      btnFullscreen: document.getElementById('btnFullscreen'),

      canvasMain: document.getElementById('canvasMain'),
      canvasLeftMirror: document.getElementById('canvasLeftMirror'),
      canvasRightMirror: document.getElementById('canvasRightMirror'),
      canvasQuarter: document.getElementById('canvasQuarter'),

      cardLeftMirror: document.getElementById('cardLeftMirror'),
      cardRightMirror: document.getElementById('cardRightMirror'),
      cardQuarter: document.getElementById('cardQuarter'),
      badgeLeftMirror: document.getElementById('badgeLeftMirror'),
      badgeRightMirror: document.getElementById('badgeRightMirror'),
      canvasToast: document.getElementById('canvasToast'),

      panelSim: document.getElementById('panelSim'),
      panelQuiz: document.getElementById('panelQuiz'),
      panelWatch: document.getElementById('panelWatch'),

      btnForward: document.getElementById('btnForward'),
      btnReverse: document.getElementById('btnReverse'),
      btnSteerLeft: document.getElementById('btnSteerLeft'),
      btnSteerStraight: document.getElementById('btnSteerStraight'),
      btnSteerRight: document.getElementById('btnSteerRight'),
      wheelWidget: document.getElementById('wheelWidget'),
      wheelSvg: document.getElementById('wheelSvg'),
      steerReadout: document.getElementById('steerReadout'),

      btnMirrors: document.getElementById('btnMirrors'),
      btnSpeed: document.getElementById('btnSpeed'),
      btnGuideToggle: document.getElementById('btnGuideToggle'),
      btnFinish: document.getElementById('btnFinish'),
      btnResetSim: document.getElementById('btnResetSim'),

      guideContainer: document.getElementById('guideContainer'),
      guideText: document.getElementById('guideText'),
      sensQuarter: document.getElementById('sensQuarter'),
      sensLeftRear: document.getElementById('sensLeftRear'),
      sensRightRear: document.getElementById('sensRightRear'),
      sensRightFront: document.getElementById('sensRightFront'),

      quizBody: document.getElementById('quizBody'),
      btnQuizReset: document.getElementById('btnQuizReset'),
      qspeedBtns: document.querySelectorAll('.qspeed-btn'),

      watchStepText: document.getElementById('watchStepText'),
      watchSlider: document.getElementById('watchSlider'),
      watchPct: document.getElementById('watchPct'),
      btnWatchPlay: document.getElementById('btnWatchPlay'),
      btnWatchReset: document.getElementById('btnWatchReset'),
      wspeedBtns: document.querySelectorAll('.wspeed-btn'),

      resultModal: document.getElementById('resultModal'),
      modalTitle: document.getElementById('modalTitle'),
      modalBody: document.getElementById('modalBody'),
      btnCloseModal: document.getElementById('btnCloseModal'),
      btnModalRetry: document.getElementById('btnModalRetry'),
      btnModalKeep: document.getElementById('btnModalKeep')
    };

    // =========================================================================
    // 6. GEOMETRY & COLLISION HELPERS (Exact OBB vs Circle + Curb)
    // =========================================================================
    function localToWorld(car, lx, ly) {
      const c = Math.cos(car.theta);
      const s = Math.sin(car.theta);
      return {
        x: car.x + lx * c - ly * s,
        y: car.y + lx * s + ly * c
      };
    }

    function worldToLocal(car, wx, wy) {
      const dx = wx - car.x;
      const dy = wy - car.y;
      const c = Math.cos(car.theta);
      const s = Math.sin(car.theta);
      return {
        x: dx * c + dy * s,
        y: -dx * s + dy * c
      };
    }

    function checkCollisions(car) {
      // 1. OBB vs Cone circles
      for (const cone of CONES) {
        const loc = worldToLocal(car, cone.x, cone.y);
        const clampedX = Math.max(CAR_SPEC.rearBumper, Math.min(CAR_SPEC.frontBumper, loc.x));
        const clampedY = Math.max(-CAR_SPEC.halfW, Math.min(CAR_SPEC.halfW, loc.y));
        const dist = Math.hypot(loc.x - clampedX, loc.y - clampedY);
        if (dist < BAY.coneRadius) {
          return { hit: true, msg: cone.label ? `${cone.label} numaralı dubaya çarptın!` : 'Dubaya çarptın!' };
        }
      }
      // 2. 4 corners vs Curb (y >= 2.95)
      const corners = [
        localToWorld(car, CAR_SPEC.rearBumper, -CAR_SPEC.halfW),
        localToWorld(car, CAR_SPEC.rearBumper, CAR_SPEC.halfW),
        localToWorld(car, CAR_SPEC.frontBumper, -CAR_SPEC.halfW),
        localToWorld(car, CAR_SPEC.frontBumper, CAR_SPEC.halfW)
      ];
      for (const pt of corners) {
        if (pt.y >= BAY.curbY) {
          return { hit: true, msg: 'Kaldırıma çarptın!' };
        }
      }
      return { hit: false, msg: '' };
    }

    // =========================================================================
    // 7. CACHED DAYLIGHT ASPHALT NOISE PATTERN (Realistic Concrete/Asphalt)
    // =========================================================================
    const asphaltPatternCanvas = (() => {
      const c = document.createElement('canvas');
      c.width = 128;
      c.height = 128;
      const ctx = c.getContext('2d');
      ctx.fillStyle = '#b8b0a2';
      ctx.fillRect(0, 0, 128, 128);
      // Fine warm concrete/asphalt grain
      for (let i = 0; i < 1600; i++) {
        const x = Math.random() * 128;
        const y = Math.random() * 128;
        const light = Math.random() > 0.5;
        ctx.fillStyle = light ? 'rgba(255,250,240,0.12)' : 'rgba(60,54,46,0.12)';
        ctx.fillRect(x, y, 1.5, 1.5);
      }
      return c;
    })();

    function resizeCanvas(canvas) {
      const rect = canvas.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const w = Math.max(1, Math.round(rect.width * dpr));
      const h = Math.max(1, Math.round(rect.height * dpr));
      if (canvas.width !== w || canvas.height !== h) {
        canvas.width = w;
        canvas.height = h;
      }
      return { w, h, dpr };
    }

    // =========================================================================
    // 8. UNIFIED 3D SIDE MIRROR RENDERER (SOL AYNA & SAĞ AYNA)
    //    Car body, wheel arch, door handle, rear tire, asphalt, white line,
    //    and 100% SOLID FILLED yellow strip ALL share ONE 3D camera projection!
    // =========================================================================
    function drawSideMirror(canvas, car, side) {
      // side = -1 for Left Mirror (Sol Ayna), +1 for Right Mirror (Sağ Ayna)
      const { w, h } = resizeCanvas(canvas);
      const ctx = canvas.getContext('2d');
      ctx.clearRect(0, 0, w, h);

      // Outer automotive mirror bezel
      const pad = Math.round(Math.min(w, h) * 0.035);
      const rad = Math.round(Math.min(w, h) * 0.13);

      ctx.save();
      ctx.fillStyle = '#111317';
      ctx.beginPath();
      ctx.roundRect(0, 0, w, h, rad + 4);
      ctx.fill();

      // Clip to mirror glass
      ctx.beginPath();
      ctx.roundRect(pad, pad, w - pad * 2, h - pad * 2, rad);
      ctx.clip();

      // --- UNIFIED 3D CAMERA IN CAR-LOCAL COORDINATES ---
      // Mirror glass sits at front door (x = 2.05, y = side * 0.96, z = 1.00)
      // Looking backward (-X), slightly inward toward car body so white body fills ~42% of glass
      const camX = 2.05;
      const camY = side * 0.96;
      const camZ = 1.00;

      // Pitch smoothly interpolates from -7° (normal) to -22° (lowered)
      const pitchDeg = -7 - car.mirrorAnim * 15;
      const pitch = pitchDeg * Math.PI / 180;
      // Yaw inward toward car body by 4.5° so rear fender & tucked tire are framed cleanly
      const yaw = side * (-4.5 * Math.PI / 180);

      const cosP = Math.cos(pitch), sinP = Math.sin(pitch);
      const cosY = Math.cos(yaw), sinY = Math.sin(yaw);

      // Camera basis in car-local coords:
      // Forward (looking backward along -X, yawed slightly inward, pitched down)
      // Base forward = (-1, 0, 0)
      const fX0 = -cosY;
      const fY0 = sinY;
      // Right vector on screen (accounting for mirror horizontal flip!):
      // In Left Mirror (side = -1): road (-Y) is LEFT, car body (+Y) is RIGHT -> +screenX = +Y_local!
      // In Right Mirror (side = +1): car body (-Y) is LEFT, road (+Y) is RIGHT -> +screenX = +Y_local!
      // Wait: let's verify!
      // For Left Mirror (side=-1): car body is at y = -0.84, camera is at y = -0.96 -> dy = +0.12 (positive!) -> RIGHT of screen!
      // Road is at y < -0.96 -> dy < 0 -> LEFT of screen!
      // For Right Mirror (side=+1): car body is at y = +0.84, camera is at y = +0.96 -> dy = -0.12 (negative!) -> LEFT of screen!
      // Road/curb is at y > +0.96 -> dy > 0 -> RIGHT of screen!
      // So +screenX ALWAYS aligns with +Y_local (rotated by yaw)!
      const rX = sinY;
      const rY = cosY;
      const rZ = 0;

      // Apply pitch around right axis
      const fX = fX0 * cosP;
      const fY = fY0 * cosP;
      const fZ = sinP; // negative when pitched down

      const uX = -fX0 * sinP;
      const uY = -fY0 * sinP;
      const uZ = cosP;

      const focal = w * 1.18;
      const cxScreen = w * 0.5;
      const cyScreen = h * 0.46;

      function projectLocal(lx, ly, lz) {
        const dx = lx - camX;
        const dy = ly - camY;
        const dz = lz - camZ;
        const depth = dx * fX + dy * fY + dz * fZ;
        if (depth <= 0.12) return null;
        const rx = dx * rX + dy * rY + dz * rZ;
        const uy = dx * uX + dy * uY + dz * uZ;
        return {
          x: cxScreen + (rx / depth) * focal,
          y: cyScreen - (uy / depth) * focal,
          depth
        };
      }

      function projectWorld(wx, wy, wz = 0) {
        const loc = worldToLocal(car, wx, wy);
        return projectLocal(loc.x, loc.y, wz);
      }

      // Compute horizon Y on screen
      const horizonY = cyScreen - (-sinP / cosP) * focal;

      // 1. SKY & HORIZON
      const skyGrad = ctx.createLinearGradient(0, 0, 0, Math.max(10, horizonY));
      skyGrad.addColorStop(0, '#c8dff2');
      skyGrad.addColorStop(1, '#e8f1f8');
      ctx.fillStyle = skyGrad;
      ctx.fillRect(0, 0, w, Math.max(0, horizonY + 2));

      // Subtle distant buildings/trees strip on horizon
      if (horizonY > 0 && horizonY < h) {
        ctx.fillStyle = '#9aa8b8';
        ctx.fillRect(0, horizonY - 8, w, 9);
      }

      // 2. DAYLIGHT TEXTURED ASPHALT
      const pat = ctx.createPattern(asphaltPatternCanvas, 'repeat');
      ctx.fillStyle = pat || '#b8b0a2';
      ctx.fillRect(0, Math.max(0, horizonY), w, h - Math.max(0, horizonY));

      // Helper to draw a world-space ground quad clipped cleanly against near plane
      function drawGroundQuad(ptsWorld, fillStyle) {
        // Clip polygon in camera space (depth >= 0.20)
        const camPts = ptsWorld.map(p => {
          const loc = worldToLocal(car, p.x, p.y);
          const dx = loc.x - camX, dy = loc.y - camY, dz = 0 - camZ;
          return {
            rx: dx * rX + dy * rY + dz * rZ,
            uy: dx * uX + dy * uY + dz * uZ,
            depth: dx * fX + dy * fY + dz * fZ
          };
        });
        const clipped = clipNearPlane(camPts, 0.22);
        if (clipped.length < 3) return;
        ctx.fillStyle = fillStyle;
        ctx.beginPath();
        clipped.forEach((p, i) => {
          const sx = cxScreen + (p.rx / p.depth) * focal;
          const sy = cyScreen - (p.uy / p.depth) * focal;
          if (i === 0) ctx.moveTo(sx, sy);
          else ctx.lineTo(sx, sy);
        });
        ctx.closePath();
        ctx.fill();
      }

      // 3. CONCRETE CURB & SIDEWALK (y = 2.95 to 5.5)
      drawGroundQuad([
        { x: -18, y: BAY.curbY },
        { x: 24, y: BAY.curbY },
        { x: 24, y: 5.5 },
        { x: -18, y: 5.5 }
      ], '#cfd3d6');

      // Curb darker bevel edge
      drawGroundQuad([
        { x: -18, y: BAY.curbY },
        { x: 24, y: BAY.curbY },
        { x: 24, y: BAY.curbY + 0.14 },
        { x: -18, y: BAY.curbY + 0.14 }
      ], '#8c9298');

      // 4. 100% SOLID FILLED BRIGHT YELLOW STRIP (#f5c418) from y = 2.35 to 2.95
      drawGroundQuad([
        { x: BAY.rearX - 0.3, y: BAY.yellowY1 },
        { x: BAY.frontX + 0.3, y: BAY.yellowY1 },
        { x: BAY.frontX + 0.3, y: BAY.yellowY2 },
        { x: BAY.rearX - 0.3, y: BAY.yellowY2 }
      ], '#f5c418');

      // 5. WHITE BOUNDARY LINE (y = -0.07 to +0.07, 14cm wide, off-white #f2efe8)
      drawGroundQuad([
        { x: -12, y: BAY.whiteY - 0.07 },
        { x: 20, y: BAY.whiteY - 0.07 },
        { x: 20, y: BAY.whiteY + 0.07 },
        { x: -12, y: BAY.whiteY + 0.07 }
      ], '#f2efe8');

      // Bay front/rear dashed transverse lines
      drawGroundQuad([
        { x: BAY.rearX - 0.04, y: 0 },
        { x: BAY.rearX + 0.04, y: 0 },
        { x: BAY.rearX + 0.04, y: BAY.curbY },
        { x: BAY.rearX - 0.04, y: BAY.curbY }
      ], 'rgba(242, 239, 232, 0.55)');

      // 6. TRAFFIC CONES (Sorted far to near)
      const coneList = CONES.map(c => {
        const base = projectWorld(c.x, c.y, 0);
        const top = projectWorld(c.x, c.y, 0.72);
        return { c, base, top };
      }).filter(item => item.base && item.top).sort((a, b) => b.base.depth - a.base.depth);

      for (const { base, top } of coneList) {
        const ch = Math.max(4, base.y - top.y);
        const cw = ch * 0.44;
        // Dark square base
        ctx.fillStyle = '#1e293b';
        ctx.fillRect(base.x - cw * 0.62, base.y - ch * 0.08, cw * 1.24, ch * 0.14);
        // Orange cone body
        ctx.fillStyle = '#f97316';
        ctx.beginPath();
        ctx.moveTo(top.x, top.y);
        ctx.lineTo(base.x - cw * 0.5, base.y);
        ctx.lineTo(base.x + cw * 0.5, base.y);
        ctx.closePath();
        ctx.fill();
        // White reflective band
        ctx.fillStyle = '#f8fafc';
        ctx.beginPath();
        ctx.moveTo(top.x - cw * 0.18, top.y + ch * 0.35);
        ctx.lineTo(top.x + cw * 0.18, top.y + ch * 0.35);
        ctx.lineTo(top.x + cw * 0.30, top.y + ch * 0.60);
        ctx.lineTo(top.x - cw * 0.30, top.y + ch * 0.60);
        ctx.closePath();
        ctx.fill();
      }

      // 7. CAR CAST SHADOW ON ASPHALT (soft ground shadow right beside car body)
      const shRearOut = projectLocal(-0.65, side * 1.05, 0);
      const shFrontOut = projectLocal(1.40, side * 1.05, 0);
      const shFrontIn = projectLocal(1.40, side * 0.60, 0);
      const shRearIn = projectLocal(-0.65, side * 0.60, 0);
      if (shRearOut && shFrontOut && shFrontIn && shRearIn) {
        ctx.fillStyle = 'rgba(20, 18, 16, 0.22)';
        ctx.beginPath();
        ctx.moveTo(shRearOut.x, shRearOut.y);
        ctx.lineTo(shFrontOut.x, shFrontOut.y);
        ctx.lineTo(shFrontIn.x, shFrontIn.y);
        ctx.lineTo(shRearIn.x, shRearIn.y);
        ctx.closePath();
        ctx.fill();
      }

      // 8. UNIFIED 3D REAR TIRE & WHEEL ARCH (Anchored directly to car body!)
      // Project exact rear tire points in car-local coordinates:
      // Outer tire sidewall is at y = side * 0.82 (flush with car body at y = side * 0.84)
      const tireBot = projectLocal(0.0, side * 0.78, 0.00);
      const tireTop = projectLocal(0.0, side * 0.78, 0.58);
      const tireFront = projectLocal(0.28, side * 0.80, 0.28);
      const tireRear = projectLocal(-0.28, side * 0.80, 0.28);

      if (tireBot && tireTop) {
        const tireH = Math.max(18, tireBot.y - tireTop.y);
        const tireW = Math.max(10, tireH * 0.28); // Foreshortened narrow 3D edge-on profile!

        // Realistic soft contact shadow directly on asphalt under tire bottom
        ctx.fillStyle = 'rgba(15, 15, 15, 0.45)';
        ctx.beginPath();
        ctx.ellipse(tireBot.x - side * tireW * 0.15, tireBot.y + 1, tireW * 0.85, Math.max(3, tireH * 0.08), 0, 0, Math.PI * 2);
        ctx.fill();

        // Dark wheel-well recess behind tire
        ctx.fillStyle = '#181a1d';
        ctx.beginPath();
        ctx.ellipse(tireBot.x - side * tireW * 0.2, (tireBot.y + tireTop.y) * 0.5, tireW * 0.75, tireH * 0.54, 0, 0, Math.PI * 2);
        ctx.fill();

        // Tire rubber body (tall, narrow, tucked right into wheel arch)
        const tx = tireBot.x;
        const ty = (tireBot.y + tireTop.y) * 0.5;
        ctx.fillStyle = '#232629';
        ctx.beginPath();
        ctx.ellipse(tx, ty, tireW * 0.56, tireH * 0.50, 0, 0, Math.PI * 2);
        ctx.fill();

        // Subtle tread highlight on outer edge
        ctx.strokeStyle = '#3a3f45';
        ctx.lineWidth = 1.5;
        ctx.stroke();

        // Curved metallic silver alloy rim crescent on outer face
        ctx.fillStyle = '#aeb5bd';
        ctx.beginPath();
        ctx.ellipse(tx + side * tireW * 0.12, ty, tireW * 0.24, tireH * 0.30, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = '#525860';
        ctx.beginPath();
        ctx.ellipse(tx + side * tireW * 0.14, ty, tireW * 0.10, tireH * 0.13, 0, 0, Math.PI * 2);
        ctx.fill();
      }

      // 9. UNIFIED 3D WHITE CAR SIDE BODY (Projected through the EXACT SAME camera!)
      // Car side panel at y = side * 0.84, from x = 1.65 (near mirror) back to x = -0.68 (rear bumper)
      const bodyTopFront = projectLocal(1.65, side * 0.84, 1.15);
      const bodyTopRear = projectLocal(-0.68, side * 0.84, 1.05);
      const bodyBotRear = projectLocal(-0.68, side * 0.84, 0.26);
      const archRear = projectLocal(-0.30, side * 0.84, 0.24);
      const archTop = projectLocal(0.00, side * 0.84, 0.62);
      const archFront = projectLocal(0.32, side * 0.84, 0.22);
      const bodyBotFront = projectLocal(1.65, side * 0.84, 0.20);

      if (bodyTopFront && bodyTopRear && bodyBotRear && bodyBotFront && archRear && archTop && archFront) {
        const bodyGrad = ctx.createLinearGradient(
          side === -1 ? bodyTopRear.x : bodyTopFront.x, 0,
          side === -1 ? w : 0, 0
        );
        bodyGrad.addColorStop(0, '#cfd6de');
        bodyGrad.addColorStop(0.28, '#e8ecf0');
        bodyGrad.addColorStop(1, '#dce2e8');

        ctx.fillStyle = bodyGrad;
        ctx.beginPath();
        // Outer edge of car body (right side for Left Mirror, left side for Right Mirror)
        const edgeX = side === -1 ? w + 10 : -10;
        ctx.moveTo(edgeX, -10);
        ctx.lineTo(bodyTopFront.x, -10);
        ctx.lineTo(bodyTopRear.x, bodyTopRear.y);
        ctx.lineTo(bodyBotRear.x, bodyBotRear.y);
        ctx.lineTo(archRear.x, archRear.y);
        // Smooth wheel arch curve over the rear tire!
        ctx.quadraticCurveTo(archTop.x, archTop.y - 4, archFront.x, archFront.y);
        ctx.lineTo(bodyBotFront.x, h + 10);
        ctx.lineTo(edgeX, h + 10);
        ctx.closePath();
        ctx.fill();

        // Subtle crisp fender edge line
        ctx.strokeStyle = 'rgba(100, 116, 139, 0.45)';
        ctx.lineWidth = 1.5;
        ctx.stroke();

        // Vertical rear door seam
        const seamTop = projectLocal(0.45, side * 0.84, 1.05);
        const seamBot = projectLocal(0.45, side * 0.84, 0.22);
        if (seamTop && seamBot) {
          ctx.strokeStyle = 'rgba(71, 85, 105, 0.45)';
          ctx.lineWidth = 1.2;
          ctx.beginPath();
          ctx.moveTo(seamTop.x, seamTop.y);
          ctx.lineTo(seamBot.x, seamBot.y);
          ctx.stroke();
        }

        // Sculpted white rear door handle right beside wheel arch
        const handleP = projectLocal(0.32, side * 0.85, 0.78);
        if (handleP) {
          ctx.save();
          ctx.fillStyle = 'rgba(30, 41, 59, 0.28)';
          ctx.beginPath();
          ctx.roundRect(handleP.x - side * 5 - 3, handleP.y - 11, 10, 24, 5);
          ctx.fill();

          ctx.fillStyle = '#f8fafc';
          ctx.strokeStyle = '#cbd5e1';
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.roundRect(handleP.x - side * 5 - 4, handleP.y - 12, 9, 22, 4);
          ctx.fill();
          ctx.stroke();
          ctx.restore();
        }

        // Subtle vertical "SÜRÜCÜ KURSU" lettering on lower door panel
        const txtP = projectLocal(0.95, side * 0.84, 0.50);
        if (txtP) {
          ctx.save();
          ctx.translate(txtP.x - side * 14, txtP.y);
          ctx.rotate(side === -1 ? Math.PI / 2 - 0.12 : -Math.PI / 2 + 0.12);
          ctx.fillStyle = 'rgba(51, 65, 85, 0.65)';
          ctx.font = `800 ${Math.max(8, Math.round(w * 0.048))}px Inter, sans-serif`;
          ctx.textAlign = 'center';
          ctx.fillText('SÜRÜCÜ KURSU', 0, 0);
          ctx.restore();
        }
      }

      // 10. BLIND-SPOT CURVED DOTTED BLACK LINE (Outer ~22% of mirror glass)
      ctx.save();
      const bsX = side === -1 ? w * 0.22 : w * 0.78;
      ctx.strokeStyle = 'rgba(15, 23, 42, 0.72)';
      ctx.lineWidth = 2;
      ctx.setLineDash([2.5, 6.5]);
      ctx.beginPath();
      ctx.moveTo(bsX + side * 6, pad + 4);
      ctx.quadraticCurveTo(bsX - side * 8, h * 0.5, bsX + side * 5, h - pad - 4);
      ctx.stroke();
      ctx.restore();

      // Subtle mirror glass reflection sheen
      const sheen = ctx.createLinearGradient(0, 0, w, h);
      sheen.addColorStop(0, 'rgba(255,255,255,0.12)');
      sheen.addColorStop(0.35, 'rgba(255,255,255,0.0)');
      sheen.addColorStop(1, 'rgba(0,0,0,0.08)');
      ctx.fillStyle = sheen;
      ctx.fillRect(0, 0, w, h);

      ctx.restore();

      // Specular bezel rim
      ctx.strokeStyle = '#334155';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.roundRect(pad, pad, w - pad * 2, h - pad * 2, rad);
      ctx.stroke();
    }

    // Near-plane polygon clipper for 3D ground quads (Sutherland-Hodgman)
    function clipNearPlane(pts, nearZ) {
      const out = [];
      for (let i = 0; i < pts.length; i++) {
        const a = pts[i];
        const b = pts[(i + 1) % pts.length];
        const aIn = a.depth >= nearZ;
        const bIn = b.depth >= nearZ;
        if (aIn) out.push(a);
        if (aIn !== bIn) {
          const t = (nearZ - a.depth) / (b.depth - a.depth);
          out.push({
            rx: a.rx + (b.rx - a.rx) * t,
            uy: a.uy + (b.uy - a.uy) * t,
            depth: nearZ
          });
        }
      }
      return out;
    }

    // =========================================================================
    // 9. RIGHT REAR QUARTER WINDOW RENDERER (SAĞ ARKA KELEBEK CAM)
    // =========================================================================
    function drawQuarterWindow(car) {
      const canvas = el.canvasQuarter;
      const { w, h } = resizeCanvas(canvas);
      const ctx = canvas.getContext('2d');

      // Dark interior / C-pillar surround
      ctx.fillStyle = '#090d16';
      ctx.fillRect(0, 0, w, h);

      // Quarter-window trapezoid: TOP edge LONG, BOTTOM edge SHORT (`\` sloped C-pillar)
      const topY = h * 0.10;
      const botY = h * 0.88;
      const topLeftX = w * 0.12;
      const botLeftX = w * 0.28;

      // Clip exterior view strictly inside the quarter-window trapezoid
      ctx.save();
      ctx.beginPath();
      ctx.moveTo(topLeftX, topY);
      ctx.lineTo(w, topY);
      ctx.lineTo(w, botY);
      ctx.lineTo(botLeftX, botY);
      ctx.closePath();
      ctx.clip();

      // Daylight sky, concrete curb, solid yellow strip & textured asphalt
      ctx.fillStyle = '#dbeafe';
      ctx.fillRect(0, 0, w, h * 0.38);

      ctx.fillStyle = '#d1d5db';
      ctx.fillRect(0, h * 0.38, w, h * 0.10);

      // 100% SOLID FILLED bright yellow strip (#f5c418)
      ctx.fillStyle = '#f5c418';
      ctx.fillRect(0, h * 0.48, w, h * 0.15);

      const pat = ctx.createPattern(asphaltPatternCanvas, 'repeat');
      ctx.fillStyle = pat || '#b8b0a2';
      ctx.fillRect(0, h * 0.63, w, h * 0.37);

      // Compute Cone #1 position correlated directly with IDEAL_STOP_X
      const loc = worldToLocal(car, 6.40, 0.00);
      const idealLocX = 6.40 - IDEAL_STOP_X; // -0.15 m at ideal stop
      const delta = idealLocX - loc.x;       // <0 approaching, 0 ideal, >0 passed

      const coneY = h * 0.80;
      const ch = h * 0.44;
      const cw = ch * 0.48;

      // C-pillar X coordinate at cone's mid-height
      const midFrac = ((coneY - ch * 0.45) - topY) / (botY - topY);
      const pillarEdgeX = topLeftX + (botLeftX - topLeftX) * midFrac;

      // At delta === 0, cone is half behind the `\` C-pillar ("kaybolmaya ramak kala")
      const pxPerMeter = w * 0.34;
      const coneX = pillarEdgeX + cw * 0.08 - delta * pxPerMeter;

      if (loc.y > 0 && coneX > -cw && coneX < w + cw) {
        // Cone base
        ctx.fillStyle = '#1e293b';
        ctx.fillRect(coneX - cw * 0.62, coneY - ch * 0.08, cw * 1.24, ch * 0.12);

        // Orange cone body
        ctx.fillStyle = '#f97316';
        ctx.beginPath();
        ctx.moveTo(coneX, coneY - ch);
        ctx.lineTo(coneX - cw * 0.5, coneY);
        ctx.lineTo(coneX + cw * 0.5, coneY);
        ctx.closePath();
        ctx.fill();

        // White reflective band
        ctx.fillStyle = '#ffffff';
        ctx.fillRect(coneX - cw * 0.28, coneY - ch * 0.54, cw * 0.56, ch * 0.17);

        // "1" number label
        ctx.fillStyle = '#0f172a';
        ctx.font = `900 ${Math.max(10, Math.round(h * 0.12))}px Inter, sans-serif`;
        ctx.textAlign = 'center';
        ctx.fillText('1', coneX, coneY - ch * 0.41);
      }

      ctx.restore();

      // Dashed amber reference line along the `\` sloped C-pillar edge
      ctx.strokeStyle = 'rgba(245, 158, 11, 0.85)';
      ctx.lineWidth = 2;
      ctx.setLineDash([4, 3]);
      ctx.beginPath();
      ctx.moveTo(topLeftX, topY);
      ctx.lineTo(botLeftX, botY);
      ctx.stroke();
      ctx.setLineDash([]);
    }

    // =========================================================================
    // 10. MAIN VIEW RENDERER: 3D COCKPIT (SÜRÜCÜ GÖZÜ) & TOP-DOWN (KUŞBAKIŞI)
    // =========================================================================
    function drawCockpit(car) {
      const canvas = el.canvasMain;
      const { w, h } = resizeCanvas(canvas);
      const ctx = canvas.getContext('2d');

      // Forward-looking 3D camera from driver's eye
      const camX = 1.25;
      const camY = -0.35;
      const camZ = 1.26;
      const pitch = -6 * Math.PI / 180;
      const cosP = Math.cos(pitch), sinP = Math.sin(pitch);
      const focal = w * 0.68;
      const cxS = w * 0.5;
      const cyS = h * 0.40;

      // Forward (+X), Right (+Y), Up (+Z)
      const fX = cosP, fZ = sinP;
      const uX = -sinP, uZ = cosP;

      function projWorld(wx, wy, wz = 0) {
        const loc = worldToLocal(car, wx, wy);
        const dx = loc.x - camX;
        const dy = loc.y - camY;
        const dz = wz - camZ;
        const depth = dx * fX + dz * fZ;
        if (depth <= 0.15) return null;
        const rx = dy;
        const uy = dx * uX + dz * uZ;
        return {
          x: cxS + (rx / depth) * focal,
          y: cyS - (uy / depth) * focal,
          depth
        };
      }

      function drawGroundQuad(ptsWorld, fillStyle) {
        const camPts = ptsWorld.map(p => {
          const loc = worldToLocal(car, p.x, p.y);
          const dx = loc.x - camX, dy = loc.y - camY, dz = -camZ;
          return {
            rx: dy,
            uy: dx * uX + dz * uZ,
            depth: dx * fX + dz * fZ
          };
        });
        const clipped = clipNearPlane(camPts, 0.25);
        if (clipped.length < 3) return;
        ctx.fillStyle = fillStyle;
        ctx.beginPath();
        clipped.forEach((p, i) => {
          const sx = cxS + (p.rx / p.depth) * focal;
          const sy = cyS - (p.uy / p.depth) * focal;
          if (i === 0) ctx.moveTo(sx, sy);
          else ctx.lineTo(sx, sy);
        });
        ctx.closePath();
        ctx.fill();
      }

      const horizonY = cyS - (-sinP / cosP) * focal;

      // Sky
      const sky = ctx.createLinearGradient(0, 0, 0, Math.max(10, horizonY));
      sky.addColorStop(0, '#93c5fd');
      sky.addColorStop(1, '#e0f2fe');
      ctx.fillStyle = sky;
      ctx.fillRect(0, 0, w, Math.max(0, horizonY + 2));

      // Asphalt
      const pat = ctx.createPattern(asphaltPatternCanvas, 'repeat');
      ctx.fillStyle = pat || '#b8b0a2';
      ctx.fillRect(0, Math.max(0, horizonY), w, h - Math.max(0, horizonY));

      // Curb
      drawGroundQuad([
        { x: -10, y: BAY.curbY },
        { x: 40, y: BAY.curbY },
        { x: 40, y: 7.0 },
        { x: -10, y: 7.0 }
      ], '#cfd3d6');
      drawGroundQuad([
        { x: -10, y: BAY.curbY },
        { x: 40, y: BAY.curbY },
        { x: 40, y: BAY.curbY + 0.14 },
        { x: -10, y: BAY.curbY + 0.14 }
      ], '#8c9298');

      // 100% SOLID FILLED BRIGHT YELLOW STRIP
      drawGroundQuad([
        { x: BAY.rearX - 0.3, y: BAY.yellowY1 },
        { x: BAY.frontX + 0.3, y: BAY.yellowY1 },
        { x: BAY.frontX + 0.3, y: BAY.yellowY2 },
        { x: BAY.rearX - 0.3, y: BAY.yellowY2 }
      ], '#f5c418');

      // White line
      drawGroundQuad([
        { x: -10, y: BAY.whiteY - 0.07 },
        { x: 40, y: BAY.whiteY - 0.07 },
        { x: 40, y: BAY.whiteY + 0.07 },
        { x: -10, y: BAY.whiteY + 0.07 }
      ], '#f2efe8');

      // Cones
      const conesProj = CONES.map(c => ({
        c,
        base: projWorld(c.x, c.y, 0),
        top: projWorld(c.x, c.y, 0.72)
      })).filter(i => i.base && i.top).sort((a, b) => b.base.depth - a.base.depth);

      for (const { c, base, top } of conesProj) {
        const ch = Math.max(5, base.y - top.y);
        const cw = ch * 0.46;
        ctx.fillStyle = '#1e293b';
        ctx.fillRect(base.x - cw * 0.6, base.y - ch * 0.08, cw * 1.2, ch * 0.14);
        ctx.fillStyle = '#f97316';
        ctx.beginPath();
        ctx.moveTo(top.x, top.y);
        ctx.lineTo(base.x - cw * 0.5, base.y);
        ctx.lineTo(base.x + cw * 0.5, base.y);
        ctx.closePath();
        ctx.fill();
        ctx.fillStyle = '#ffffff';
        ctx.fillRect(top.x - cw * 0.22, top.y + ch * 0.38, cw * 0.44, ch * 0.18);
        if (c.label) {
          ctx.fillStyle = '#0f172a';
          ctx.font = `900 ${Math.max(9, Math.round(ch * 0.24))}px Inter, sans-serif`;
          ctx.textAlign = 'center';
          ctx.fillText(c.label, top.x, top.y + ch * 0.53);
        }
      }

      // Car White Hood
      ctx.fillStyle = '#e2e8f0';
      ctx.beginPath();
      ctx.moveTo(w * 0.10, h * 0.78);
      ctx.quadraticCurveTo(w * 0.5, h * 0.68, w * 0.90, h * 0.78);
      ctx.lineTo(w, h);
      ctx.lineTo(0, h);
      ctx.closePath();
      ctx.fill();

      // Dashboard
      ctx.fillStyle = '#0f172a';
      ctx.beginPath();
      ctx.moveTo(0, h * 0.79);
      ctx.quadraticCurveTo(w * 0.30, h * 0.70, w * 0.52, h * 0.78);
      ctx.lineTo(w, h * 0.80);
      ctx.lineTo(w, h);
      ctx.lineTo(0, h);
      ctx.closePath();
      ctx.fill();

      // Rotating Cockpit Steering Wheel (Left side)
      ctx.save();
      const swX = w * 0.28;
      const swY = h * 0.91;
      const swR = Math.min(w, h) * 0.20;
      ctx.translate(swX, swY);
      ctx.rotate(car.steer * 540 * Math.PI / 180);
      ctx.strokeStyle = '#1e293b';
      ctx.lineWidth = swR * 0.22;
      ctx.beginPath();
      ctx.arc(0, 0, swR, 0, Math.PI * 2);
      ctx.stroke();
      ctx.strokeStyle = '#475569';
      ctx.lineWidth = 2;
      ctx.stroke();
      // Top yellow marker
      ctx.fillStyle = '#f5c418';
      ctx.fillRect(-swR * 0.09, -swR * 1.11, swR * 0.18, swR * 0.22);
      // Spokes
      ctx.strokeStyle = '#334155';
      ctx.lineWidth = swR * 0.16;
      ctx.beginPath();
      ctx.moveTo(-swR * 0.88, 0);
      ctx.lineTo(swR * 0.88, 0);
      ctx.moveTo(0, 0);
      ctx.lineTo(0, swR * 0.88);
      ctx.stroke();
      ctx.fillStyle = '#0f172a';
      ctx.beginPath();
      ctx.arc(0, 0, swR * 0.28, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    function drawTopDown(car) {
      const canvas = el.canvasMain;
      const { w, h } = resizeCanvas(canvas);
      const ctx = canvas.getContext('2d');

      // World bounds: x in [-2.0, 11.0] (13m), y in [-3.2, 4.2] (7.4m)
      const minX = -2.0, maxX = 11.0;
      const minY = -3.2, maxY = 4.2;
      const scale = Math.min(w / (maxX - minX), h / (maxY - minY));
      const ox = (w - (maxX - minX) * scale) / 2 - minX * scale;
      const oy = (h - (maxY - minY) * scale) / 2 - minY * scale;

      ctx.save();
      ctx.fillStyle = '#b8b0a2';
      ctx.fillRect(0, 0, w, h);
      ctx.translate(ox, oy);
      ctx.scale(scale, scale);

      // Asphalt grain
      const pat = ctx.createPattern(asphaltPatternCanvas, 'repeat');
      if (pat) {
        ctx.save();
        ctx.scale(1 / scale, 1 / scale);
        ctx.fillStyle = pat;
        ctx.fillRect(minX * scale, minY * scale, (maxX - minX) * scale, (maxY - minY) * scale);
        ctx.restore();
      }

      // Concrete curb
      ctx.fillStyle = '#cfd3d6';
      ctx.fillRect(minX, BAY.curbY, maxX - minX, 2.0);
      ctx.fillStyle = '#8c9298';
      ctx.fillRect(minX, BAY.curbY, maxX - minX, 0.12);

      // 100% SOLID FILLED BRIGHT YELLOW STRIP (#f5c418)
      ctx.fillStyle = '#f5c418';
      ctx.fillRect(BAY.rearX, BAY.yellowY1, BAY.frontX - BAY.rearX, BAY.yellowY2 - BAY.yellowY1);

      // White boundary line
      ctx.fillStyle = '#f2efe8';
      ctx.fillRect(minX, BAY.whiteY - 0.06, maxX - minX, 0.12);

      // Bay side dashed lines
      ctx.strokeStyle = 'rgba(255,255,255,0.6)';
      ctx.lineWidth = 0.05;
      ctx.setLineDash([0.18, 0.18]);
      ctx.beginPath();
      ctx.moveTo(BAY.rearX, 0); ctx.lineTo(BAY.rearX, BAY.curbY);
      ctx.moveTo(BAY.frontX, 0); ctx.lineTo(BAY.frontX, BAY.curbY);
      ctx.stroke();
      ctx.setLineDash([]);

      // Trail
      if (state.trail.length > 1) {
        ctx.strokeStyle = 'rgba(37, 99, 235, 0.5)';
        ctx.lineWidth = 0.08;
        ctx.beginPath();
        state.trail.forEach((p, i) => i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y));
        ctx.stroke();
      }

      // Cones
      for (const c of CONES) {
        ctx.fillStyle = '#1e293b';
        ctx.fillRect(c.x - 0.13, c.y - 0.13, 0.26, 0.26);
        ctx.fillStyle = '#f97316';
        ctx.beginPath();
        ctx.arc(c.x, c.y, 0.11, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = '#fff';
        ctx.beginPath();
        ctx.arc(c.x, c.y, 0.055, 0, Math.PI * 2);
        ctx.fill();
        if (c.label) {
          ctx.fillStyle = '#0f172a';
          ctx.font = 'bold 0.28px Inter, sans-serif';
          ctx.textAlign = 'center';
          ctx.fillText(c.label, c.x, c.y - 0.20);
        }
      }

      // Draw Car
      ctx.save();
      ctx.translate(car.x, car.y);
      ctx.rotate(car.theta);

      // Wheels
      const wheelAng = car.steer * CAR_SPEC.deltaMax;
      const drawW = (wx, wy, ang) => {
        ctx.save();
        ctx.translate(wx, wy);
        ctx.rotate(ang);
        ctx.fillStyle = '#111827';
        ctx.fillRect(-0.32, -0.11, 0.64, 0.22);
        ctx.restore();
      };
      drawW(0, -CAR_SPEC.wheelY, 0);
      drawW(0, CAR_SPEC.wheelY, 0);
      drawW(CAR_SPEC.wheelbase, -CAR_SPEC.wheelY, wheelAng);
      drawW(CAR_SPEC.wheelbase, CAR_SPEC.wheelY, wheelAng);

      // White Car Body
      ctx.fillStyle = '#f1f5f9';
      ctx.strokeStyle = '#64748b';
      ctx.lineWidth = 0.06;
      ctx.beginPath();
      ctx.roundRect(CAR_SPEC.rearBumper, -CAR_SPEC.halfW, CAR_SPEC.length, CAR_SPEC.width, 0.32);
      ctx.fill();
      ctx.stroke();

      // Windshield & Roof
      ctx.fillStyle = '#1e293b';
      ctx.beginPath();
      ctx.roundRect(0.15, -CAR_SPEC.halfW + 0.14, 1.95, CAR_SPEC.width - 0.28, 0.22);
      ctx.fill();
      ctx.fillStyle = '#e2e8f0';
      ctx.beginPath();
      ctx.roundRect(0.35, -CAR_SPEC.halfW + 0.20, 1.15, CAR_SPEC.width - 0.40, 0.14);
      ctx.fill();

      // Side Mirrors
      ctx.fillStyle = '#f59e0b';
      ctx.fillRect(1.95, -CAR_SPEC.halfW - 0.14, 0.16, 0.14);
      ctx.fillRect(1.95, CAR_SPEC.halfW, 0.16, 0.14);

      ctx.restore();
      ctx.restore();
    }

    // =========================================================================
    // 11. UI UPDATES, TOASTS, SENSORS & EVALUATION
    // =========================================================================
    function showToast(msg, type = 'info', duration = 2600) {
      el.canvasToast.textContent = msg;
      el.canvasToast.className = `canvas-toast show ${type}`;
      clearTimeout(state.toastTimer);
      state.toastTimer = setTimeout(() => {
        el.canvasToast.classList.remove('show');
      }, duration);
    }

    function updateDriveButtonsUI() {
      const dir = state.car.driveDir;
      if (dir === 1) {
        el.btnForward.textContent = '🛑 DUR';
        el.btnForward.className = 'drive-btn fwd stop-active';
        el.btnReverse.textContent = '⬇️ GERİ GEL';
        el.btnReverse.className = 'drive-btn rev';
      } else if (dir === -1) {
        el.btnReverse.textContent = '🛑 DUR';
        el.btnReverse.className = 'drive-btn rev stop-active';
        el.btnForward.textContent = '⬆️ İLERİ GİT';
        el.btnForward.className = 'drive-btn fwd';
      } else {
        el.btnForward.textContent = '⬆️ İLERİ GİT';
        el.btnForward.className = 'drive-btn fwd';
        el.btnReverse.textContent = '⬇️ GERİ GEL';
        el.btnReverse.className = 'drive-btn rev';
      }
    }

    function updateSteerUI() {
      const s = state.car.steer;
      const deg = Math.round(s * 540);
      el.wheelSvg.style.transform = `rotate(${deg}deg)`;
      if (s > 0.85) el.steerReadout.textContent = `Tam Sağ (+${deg}°)`;
      else if (s < -0.85) el.steerReadout.textContent = `Tam Sol (${deg}°)`;
      else if (Math.abs(s) < 0.08) el.steerReadout.textContent = 'Düz (0°)';
      else el.steerReadout.textContent = `${deg > 0 ? '+' : ''}${deg}°`;

      el.btnSteerLeft.classList.toggle('active', state.car.targetSteer <= -0.95);
      el.btnSteerStraight.classList.toggle('active', Math.abs(state.car.targetSteer) < 0.08);
      el.btnSteerRight.classList.toggle('active', state.car.targetSteer >= 0.95);
    }

    function updateMirrorBadges() {
      const down = state.car.mirrorsDown;
      el.btnMirrors.textContent = down ? '🪞 Aynaları Kaldır' : '🪞 Aynaları İndir';
      el.btnMirrors.classList.toggle('on', down);
      el.badgeLeftMirror.textContent = down ? '⬇ Aşağı İndirildi' : 'Normal Açı';
      el.badgeRightMirror.textContent = down ? '⬇ Aşağı İndirildi' : 'Normal Açı';
      el.badgeLeftMirror.className = down ? 'badge emerald' : 'badge';
      el.badgeRightMirror.className = down ? 'badge emerald' : 'badge';
    }

    function updateSensorsAndGuide() {
      if (state.mode !== 'sim') return;
      el.guideContainer.style.display = state.guideOn ? 'flex' : 'none';
      if (!state.guideOn) return;

      const car = state.car;
      const lrw = localToWorld(car, 0, -CAR_SPEC.wheelY);
      const rrw = localToWorld(car, 0, CAR_SPEC.wheelY);
      const rfw = localToWorld(car, CAR_SPEC.wheelbase, CAR_SPEC.wheelY);
      const deg = (car.theta * 180 / Math.PI);

      // 1. Quarter window
      const inQuarter = Math.abs(car.x - IDEAL_STOP_X) <= 0.25 && Math.abs(deg) < 8;
      el.sensQuarter.className = inQuarter ? 'sensor-pill ok' : 'sensor-pill';
      el.sensQuarter.querySelector('.st').textContent = inQuarter ? '✓ Tam Hizada!' : (car.x < IDEAL_STOP_X - 0.25 ? 'İlerle...' : 'Geçtin');

      // 2. Left Rear Tire vs White Line
      const lrwCrossed = lrw.y >= 0.00 && lrw.y <= 0.22 && deg < -35;
      el.sensLeftRear.className = lrwCrossed ? 'sensor-pill ok' : (lrw.y > 0.22 ? 'sensor-pill warn' : 'sensor-pill');
      el.sensLeftRear.querySelector('.st').textContent = lrw.y < 0 ? 'Çizgi dışında' : (lrwCrossed ? '✓ Çizgiyi Geçti!' : 'İçeride');

      // 3. Right Rear Tire vs Yellow Strip
      const rrOnYellow = rrw.y >= BAY.yellowY1 && rrw.y <= BAY.yellowY2;
      el.sensRightRear.className = rrOnYellow ? 'sensor-pill ok' : 'sensor-pill';
      el.sensRightRear.querySelector('.st').textContent = rrOnYellow ? '✓ Sarı Şeritte' : 'Sarı şerit dışı';

      // 4. Right Front Tire & Parallelism
      const rfOnYellow = rfw.y >= BAY.yellowY1 && rfw.y <= BAY.yellowY2;
      const parallel = Math.abs(deg) <= 4.5;
      el.sensRightFront.className = (rfOnYellow && parallel) ? 'sensor-pill ok' : 'sensor-pill';
      el.sensRightFront.querySelector('.st').textContent = `${rfOnYellow ? '✓ Sarı' : 'Dış'} | ${deg.toFixed(1)}°`;

      // Dynamic step guidance
      let txt = '';
      if (car.y < -0.5 && car.x < 6.30) {
        txt = 'Adım 1: Sağ arka kelebek camda 1 numaralı duba kaybolmak üzereyken DUR.';
      } else if (car.y < -0.5 && !car.mirrorsDown) {
        txt = 'Adım 2: Harika! Şimdi Aynaları İndir, direksiyonu TAM SAĞA kır ve GERİ GEL.';
      } else if (lrw.y < 0.01 && car.steer > 0.5) {
        txt = 'Adım 3: Sol aynana bak! Sol arka teker beyaz çizgiyi geçer geçmez DUR.';
      } else if (lrw.y >= 0.01 && car.steer >= -0.5 && Math.abs(deg) > 10) {
        txt = 'Adım 4: Sol arka teker beyaz çizgiyi geçti! Direksiyonu TAM SOLA kır ve GERİ GEL.';
      } else if (rrOnYellow && rfOnYellow && parallel) {
        txt = '✅ Mükemmel! İki sağ teker sarı şeritte ve araç paralel. "Parkı Bitir" tuşuna bas!';
      } else {
        txt = 'Adım 4: Tam sol ile geri gelerek sağ iki tekeri sarı şeride oturt ve paralel olunca DUR.';
      }
      el.guideText.textContent = txt;
    }

    function evaluateParking() {
      const car = state.car;
      car.driveDir = 0;
      updateDriveButtonsUI();

      const rrw = localToWorld(car, 0, CAR_SPEC.wheelY);
      const rfw = localToWorld(car, CAR_SPEC.wheelbase, CAR_SPEC.wheelY);
      const lrw = localToWorld(car, 0, -CAR_SPEC.wheelY);
      const lfw = localToWorld(car, CAR_SPEC.wheelbase, -CAR_SPEC.wheelY);
      const deg = Math.abs(car.theta * 180 / Math.PI);

      const rrOk = rrw.y >= BAY.yellowY1 - 0.05 && rrw.y <= BAY.yellowY2 + 0.05;
      const rfOk = rfw.y >= BAY.yellowY1 - 0.05 && rfw.y <= BAY.yellowY2 + 0.05;
      const insideWhite = lrw.y >= -0.05 && lfw.y >= -0.05;
      const parallelOk = deg <= 5.5;
      const noCrash = !state.crashed;

      const passed = rrOk && rfOk && insideWhite && parallelOk && noCrash;

      el.modalTitle.textContent = passed ? '🎉 Park Başarılı! (Geçtin)' : '⚠️ Park Tamamlanamadı';
      el.modalBody.innerHTML = `
        <div class="score-item"><span>Sağ Arka Teker Sarı Şeritte</span><b style="color:${rrOk ? '#34d399' : '#f87171'}">${rrOk ? '✓ Evet' : '✗ Hayır'}</b></div>
        <div class="score-item"><span>Sağ Ön Teker Sarı Şeritte</span><b style="color:${rfOk ? '#34d399' : '#f87171'}">${rfOk ? '✓ Evet' : '✗ Hayır'}</b></div>
        <div class="score-item"><span>Araç Beyaz Çizgi İçinde</span><b style="color:${insideWhite ? '#34d399' : '#f87171'}">${insideWhite ? '✓ Evet' : '✗ Hayır'}</b></div>
        <div class="score-item"><span>Kaldırıma Paralellik (${deg.toFixed(1)}°)</span><b style="color:${parallelOk ? '#34d399' : '#f87171'}">${parallelOk ? '✓ Paralel' : '✗ Eğik'}</b></div>
        <div class="score-item"><span>Duba / Kaldırım Teması</span><b style="color:${noCrash ? '#34d399' : '#f87171'}">${noCrash ? '✓ Temas Yok' : '✗ Temas Var'}</b></div>
      `;
      el.resultModal.classList.remove('hidden');
    }

    // =========================================================================
    // 12. QUIZ MODE UI & LOGIC
    // =========================================================================
    function setMirrorHighlight(focus) {
      el.cardLeftMirror.classList.toggle('highlight', focus === 'left');
      el.cardRightMirror.classList.toggle('highlight', focus === 'right');
      el.cardQuarter.classList.toggle('highlight', focus === 'quarter');
    }

    function renderQuizPanel() {
      if (state.mode !== 'quiz') return;

      if (state.quizDone) {
        setMirrorHighlight(null);
        el.quizBody.innerHTML = `
          <div class="quiz-q" style="border-color:#34d399; background:rgba(16,185,129,0.12); text-align:center;">
            <div style="font-size:26px;">🎉</div>
            <div style="font-size:15px; font-weight:800; color:#6ee7b7; margin-top:4px;">İnteraktif Test Tamamlandı!</div>
            <div style="font-size:12px; color:#cbd5e1; margin-top:4px;">Toplam Hata: <b>${state.quizErrors}</b> — Şimdi Sürüş Simülasyonu modunda kendin deneyebilirsin!</div>
            <div style="display:flex; gap:8px; margin-top:10px; justify-content:center;">
              <button id="btnQAgain" class="action-btn">↺ Testi Tekrarla</button>
              <button id="btnQToSim" class="action-btn finish">🎮 Sürüşe Geç</button>
            </div>
          </div>
        `;
        document.getElementById('btnQAgain').onclick = resetQuiz;
        document.getElementById('btnQToSim').onclick = () => switchMode('sim');
        return;
      }

      if (state.quizIdx === -1) {
        const nextIdx = QUIZ_DATA.findIndex(q => q.stopT >= state.quizT - 0.001);
        const focus = nextIdx >= 0 ? QUIZ_DATA[nextIdx].focus : null;
        setMirrorHighlight(focus);
        el.quizBody.innerHTML = `
          <div class="guide-banner">
            <span>🚗</span>
            <span>Araç kritik noktaya ilerliyor... Parlayan aynayı/camı dikkatle takip et!</span>
          </div>
        `;
        return;
      }

      const item = QUIZ_DATA[state.quizIdx];
      setMirrorHighlight(item.focus);

      el.quizBody.innerHTML = `
        <div class="quiz-q">
          <div class="quiz-q-title">${item.title} (${state.quizIdx + 1}/${QUIZ_DATA.length})</div>
          <div class="quiz-q-text">${item.q}</div>
        </div>
        <div class="quiz-opts">
          ${item.opts.map((o, i) => `<button class="quiz-opt" data-i="${i}">${String.fromCharCode(65 + i)}) ${o.text}</button>`).join('')}
        </div>
        <div id="quizFb" class="quiz-fb hidden"></div>
      `;

      const fb = document.getElementById('quizFb');
      const btns = el.quizBody.querySelectorAll('.quiz-opt');
      btns.forEach(btn => {
        btn.addEventListener('click', () => {
          const i = parseInt(btn.dataset.i, 10);
          const opt = item.opts[i];
          if (opt.ok) {
            btn.classList.add('correct');
            btns.forEach(b => b.disabled = true);
            fb.className = 'quiz-fb ok';
            fb.textContent = '✅ ' + opt.fb;
            setTimeout(() => {
              const next = state.quizIdx + 1;
              if (next >= QUIZ_DATA.length) {
                state.quizDone = true;
                state.quizIdx = -1;
                state.quizMoving = false;
              } else {
                state.quizIdx = -1;
                state.quizTargetT = QUIZ_DATA[next].stopT;
                state.quizMoving = true;
              }
              renderQuizPanel();
            }, 1100);
          } else {
            state.quizErrors++;
            btn.classList.add('wrong');
            fb.className = 'quiz-fb err';
            fb.textContent = '❌ ' + opt.fb;
          }
        });
      });
    }

    function resetQuiz() {
      state.quizT = 0;
      state.quizTargetT = QUIZ_DATA[0].stopT;
      state.quizIdx = -1;
      state.quizMoving = true;
      state.quizErrors = 0;
      state.quizDone = false;
      state.trail = [];
      renderQuizPanel();
    }

    // =========================================================================
    // 13. MODE SWITCHING & RESET
    // =========================================================================
    function resetSim() {
      state.car.x = START_POSE.x;
      state.car.y = START_POSE.y;
      state.car.theta = START_POSE.theta;
      state.car.steer = 0;
      state.car.targetSteer = 0;
      state.car.driveDir = 0;
      state.car.mirrorsDown = false;
      state.car.mirrorAnim = 0;
      state.crashed = false;
      state.crashMsg = '';
      state.trail = [];
      setMirrorHighlight(null);
      updateDriveButtonsUI();
      updateSteerUI();
      updateMirrorBadges();
      updateSensorsAndGuide();
    }

    function switchMode(mode) {
      state.mode = mode;
      el.tabSim.classList.toggle('active', mode === 'sim');
      el.tabQuiz.classList.toggle('active', mode === 'quiz');
      el.tabWatch.classList.toggle('active', mode === 'watch');

      el.panelSim.classList.toggle('hidden', mode !== 'sim');
      el.panelQuiz.classList.toggle('hidden', mode !== 'quiz');
      el.panelWatch.classList.toggle('hidden', mode !== 'watch');

      setMirrorHighlight(null);
      if (mode === 'sim') {
        resetSim();
      } else if (mode === 'quiz') {
        resetQuiz();
      } else if (mode === 'watch') {
        state.watchT = 0;
        state.watchPlaying = true;
        state.trail = [];
        el.btnWatchPlay.textContent = '⏸ Duraklat';
      }
    }

    // =========================================================================
    // 14. MAIN SIMULATION LOOP
    // =========================================================================
    function tick(ts) {
      if (!state.lastTime) state.lastTime = ts;
      const dt = Math.min(0.05, (ts - state.lastTime) / 1000);
      state.lastTime = ts;

      if (state.mode === 'sim') {
        // Smooth steering & mirror animation
        const steerDiff = state.car.targetSteer - state.car.steer;
        state.car.steer += steerDiff * Math.min(1, dt * 10);
        const mTarget = state.car.mirrorsDown ? 1 : 0;
        state.car.mirrorAnim += (mTarget - state.car.mirrorAnim) * Math.min(1, dt * 6);

        if (state.car.driveDir !== 0 && !state.crashed) {
          const speed = state.slowSpeed ? 0.75 : 1.25;
          const v = state.car.driveDir * speed;
          const delta = state.car.steer * CAR_SPEC.deltaMax;

          const nextX = state.car.x + v * Math.cos(state.car.theta) * dt;
          const nextY = state.car.y + v * Math.sin(state.car.theta) * dt;
          const nextTheta = state.car.theta + (v / CAR_SPEC.wheelbase) * Math.tan(delta) * dt;

          // Keep within road bounds
          if (nextX > -1.5 && nextX < 10.5 && nextY > -2.8) {
            state.car.x = nextX;
            state.car.y = nextY;
            state.car.theta = nextTheta;
          }

          const col = checkCollisions(state.car);
          if (col.hit) {
            state.crashed = true;
            state.car.driveDir = 0;
            updateDriveButtonsUI();
            showToast('💥 ' + col.msg + ' Sıfırla tuşuna basıp tekrar dene.', 'danger', 4500);
          }

          if (state.trail.length === 0 || Math.hypot(state.car.x - state.trail[state.trail.length - 1].x, state.car.y - state.trail[state.trail.length - 1].y) > 0.12) {
            state.trail.push({ x: state.car.x, y: state.car.y });
            if (state.trail.length > 260) state.trail.shift();
          }
        }
        updateSteerUI();
        updateSensorsAndGuide();
      } else if (state.mode === 'quiz') {
        if (state.quizMoving && state.quizIdx === -1 && !state.quizDone) {
          state.quizT += dt * 0.065 * state.quizSpeed;
          if (state.quizT >= state.quizTargetT) {
            state.quizT = state.quizTargetT;
            state.quizMoving = false;
            state.quizIdx = QUIZ_DATA.findIndex(q => Math.abs(q.stopT - state.quizTargetT) < 0.002);
            renderQuizPanel();
          }
        }
        const p = AUTO_PATH.sample(state.quizT);
        Object.assign(state.car, p);
        updateMirrorBadges();
      } else if (state.mode === 'watch') {
        if (state.watchPlaying) {
          state.watchT += dt * 0.06 * state.watchSpeed;
          if (state.watchT >= 1) {
            state.watchT = 1;
            state.watchPlaying = false;
            el.btnWatchPlay.textContent = '↺ Tekrar İzle';
          }
        }
        const p = AUTO_PATH.sample(state.watchT);
        Object.assign(state.car, p);
        el.watchSlider.value = Math.round(state.watchT * 1000);
        el.watchPct.textContent = Math.round(state.watchT * 100) + '%';
        el.watchStepText.textContent = WATCH_STEPS[p.step] || WATCH_STEPS[0];
        updateMirrorBadges();
      }

      // Render all 4 canvases
      if (state.view === 'cockpit') drawCockpit(state.car);
      else drawTopDown(state.car);

      drawSideMirror(el.canvasLeftMirror, state.car, -1);
      drawSideMirror(el.canvasRightMirror, state.car, +1);
      drawQuarterWindow(state.car);

      requestAnimationFrame(tick);
    }

    // =========================================================================
    // 15. EVENT LISTENERS
    // =========================================================================
    el.tabSim.onclick = () => switchMode('sim');
    el.tabQuiz.onclick = () => switchMode('quiz');
    el.tabWatch.onclick = () => switchMode('watch');

    el.btnViewCockpit.onclick = () => {
      state.view = 'cockpit';
      el.btnViewCockpit.classList.add('active');
      el.btnViewTop.classList.remove('active');
    };
    el.btnViewTop.onclick = () => {
      state.view = 'top';
      el.btnViewTop.classList.add('active');
      el.btnViewCockpit.classList.remove('active');
    };

    el.btnFullscreen.onclick = () => {
      state.fullscreen = !state.fullscreen;
      document.body.classList.toggle('fullscreen-cockpit', state.fullscreen);
      el.btnFullscreen.textContent = state.fullscreen ? '✕ Tam Ekrandan Çık' : '⛶ Tam Ekran Kokpit';
    };

    // Combined Drive / STOP buttons
    el.btnForward.onclick = () => {
      if (state.crashed) { showToast('Önce Sıfırla tuşuna bas!', 'warning'); return; }
      state.car.driveDir = state.car.driveDir === 1 ? 0 : 1;
      updateDriveButtonsUI();
    };

    el.btnReverse.onclick = () => {
      if (state.crashed) { showToast('Önce Sıfırla tuşuna bas!', 'warning'); return; }
      if (state.car.driveDir === -1) {
        state.car.driveDir = 0;
        updateDriveButtonsUI();
        return;
      }
      // Quarter-window alignment exception:
      // If car is straight in the driving lane (|theta| <= 6°, y < -0.50m, steering near straight), allow reversing with NO mirror warning!
      const deg = Math.abs(state.car.theta * 180 / Math.PI);
      const isLaneAlign = deg <= 6 && state.car.y < -0.50 && Math.abs(state.car.steer) < 0.15;
      if (!state.car.mirrorsDown && !isLaneAlign && state.car.steer > 0.25) {
        showToast('⚠️ Aynaları indirmedin! Sol arka tekeri görmek için "Aynaları İndir" tuşuna bas.', 'warning', 3200);
      }
      state.car.driveDir = -1;
      updateDriveButtonsUI();
    };

    // Spacebar = Emergency Stop, ESC = exit fullscreen
    window.addEventListener('keydown', (e) => {
      if (e.code === 'Space' && state.mode === 'sim') {
        e.preventDefault();
        state.car.driveDir = 0;
        updateDriveButtonsUI();
      } else if (e.code === 'Escape' && state.fullscreen) {
        state.fullscreen = false;
        document.body.classList.remove('fullscreen-cockpit');
        el.btnFullscreen.textContent = '⛶ Tam Ekran Kokpit';
      }
    });

    // Steering buttons
    el.btnSteerLeft.onclick = () => { state.car.targetSteer = -1; updateSteerUI(); };
    el.btnSteerStraight.onclick = () => { state.car.targetSteer = 0; updateSteerUI(); };
    el.btnSteerRight.onclick = () => { state.car.targetSteer = 1; updateSteerUI(); };

    // Draggable steering wheel widget
    let draggingWheel = false, dragStartX = 0, dragStartSteer = 0;
    const onWheelDown = (clientX) => {
      draggingWheel = true;
      dragStartX = clientX;
      dragStartSteer = state.car.targetSteer;
    };
    const onWheelMove = (clientX) => {
      if (!draggingWheel) return;
      const dx = clientX - dragStartX;
      state.car.targetSteer = Math.max(-1, Math.min(1, dragStartSteer + dx / 60));
      updateSteerUI();
    };
    el.wheelWidget.addEventListener('mousedown', e => onWheelDown(e.clientX));
    window.addEventListener('mousemove', e => onWheelMove(e.clientX));
    window.addEventListener('mouseup', () => draggingWheel = false);
    el.wheelWidget.addEventListener('touchstart', e => onWheelDown(e.touches[0].clientX), { passive: true });
    window.addEventListener('touchmove', e => { if (draggingWheel) onWheelMove(e.touches[0].clientX); }, { passive: true });
    window.addEventListener('touchend', () => draggingWheel = false);

    // Mirror, Speed, Guide, Finish, Reset
    el.btnMirrors.onclick = () => {
      state.car.mirrorsDown = !state.car.mirrorsDown;
      updateMirrorBadges();
    };
    el.btnSpeed.onclick = () => {
      state.slowSpeed = !state.slowSpeed;
      el.btnSpeed.textContent = state.slowSpeed ? '🐢 Yavaş / Hassas' : '🐇 Normal Hız';
      el.btnSpeed.classList.toggle('on', state.slowSpeed);
    };
    el.btnGuideToggle.onclick = () => {
      state.guideOn = !state.guideOn;
      el.btnGuideToggle.textContent = state.guideOn ? '👁️ Rehber Açık' : '🎓 Sınav Modu';
      el.btnGuideToggle.classList.toggle('on', state.guideOn);
      updateSensorsAndGuide();
    };
    el.btnFinish.onclick = evaluateParking;
    el.btnResetSim.onclick = resetSim;

    // Modal
    el.btnCloseModal.onclick = () => el.resultModal.classList.add('hidden');
    el.btnModalKeep.onclick = () => el.resultModal.classList.add('hidden');
    el.btnModalRetry.onclick = () => { el.resultModal.classList.add('hidden'); resetSim(); };

    // Quiz speed & reset
    el.btnQuizReset.onclick = resetQuiz;
    el.qspeedBtns.forEach(b => b.onclick = () => {
      state.quizSpeed = parseFloat(b.dataset.qspeed);
      el.qspeedBtns.forEach(x => x.classList.toggle('active', x === b));
    });

    // Watch controls
    el.btnWatchPlay.onclick = () => {
      if (state.watchT >= 0.999) state.watchT = 0;
      state.watchPlaying = !state.watchPlaying;
      el.btnWatchPlay.textContent = state.watchPlaying ? '⏸ Duraklat' : '▶ Oynat';
    };
    el.btnWatchReset.onclick = () => {
      state.watchT = 0;
      state.watchPlaying = false;
      el.btnWatchPlay.textContent = '▶ Oynat';
    };
    el.watchSlider.oninput = (e) => {
      state.watchPlaying = false;
      el.btnWatchPlay.textContent = '▶ Oynat';
      state.watchT = parseInt(e.target.value, 10) / 1000;
    };
    el.wspeedBtns.forEach(b => b.onclick = () => {
      state.watchSpeed = parseFloat(b.dataset.wspeed);
      el.wspeedBtns.forEach(x => x.classList.toggle('active', x === b));
    });

    // Boot
    window.onload = () => {
      resetSim();
      requestAnimationFrame(tick);
    };
  </script>
</body>
</html>'''

MYSTERY_BOX_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<style>
  @import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,600;1,600&family=Manrope:wght@400;500;600;700&family=Space+Mono:wght@400;700&display=swap');

  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    background: transparent;
    color: #E8D9F5;
    font-family: 'Manrope', sans-serif;
    overflow: hidden;
    width: 100%;
  }

  .mystery-stage {
    position: relative;
    width: 100%;
    min-height: 246px;
    padding: 12px 14px 12px;
    border-radius: 14px;
    background:
      radial-gradient(ellipse at 50% 34%, rgba(78, 42, 107, 0.52) 0%, rgba(28, 18, 37, 0.94) 74%);
    border: 1px solid rgba(230, 199, 139, 0.22);
    box-shadow: inset 0 0 36px rgba(17, 9, 25, 0.72);
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    overflow: hidden;
  }

  /* Hafif, düşük opaklıklı yavaş düşen kar taneleri */
  .snow-layer {
    position: absolute;
    inset: 0;
    pointer-events: none;
    overflow: hidden;
    z-index: 1;
  }
  .flake {
    position: absolute;
    top: -10px;
    border-radius: 50%;
    background: rgba(232, 217, 245, 0.36);
    animation: snowDrift linear infinite;
  }
  .flake.gold {
    background: rgba(230, 199, 139, 0.34);
  }
  @keyframes snowDrift {
    0%   { transform: translate3d(0, -10px, 0); opacity: 0; }
    12%  { opacity: 1; }
    88%  { opacity: 0.85; }
    100% { transform: translate3d(var(--dx, 14px), 270px, 0); opacity: 0; }
  }

  /* Hediye kutusu sahnesi */
  .gift-arena {
    position: relative;
    z-index: 3;
    display: flex;
    align-items: center;
    justify-content: center;
    width: 122px;
    height: 102px;
    margin-bottom: 2px;
  }
  .gift-aura {
    position: absolute;
    width: 104px;
    height: 104px;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(230, 199, 139, 0.24) 0%, rgba(201, 166, 224, 0.16) 44%, transparent 72%);
    animation: breathGlow 4.2s ease-in-out infinite;
    pointer-events: none;
  }
  @keyframes breathGlow {
    0%, 100% { transform: scale(0.95); opacity: 0.72; }
    50%      { transform: scale(1.09); opacity: 1; }
  }

  .gift-trigger {
    position: relative;
    background: transparent;
    border: none;
    padding: 0;
    cursor: pointer;
    outline: none;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    transition: transform 0.22s ease;
    -webkit-tap-highlight-color: transparent;
  }
  .gift-trigger:hover {
    transform: translateY(-2px) scale(1.03);
  }
  .gift-trigger:focus-visible {
    filter: drop-shadow(0 0 8px rgba(230, 199, 139, 0.7));
  }
  .gift-svg {
    width: 96px;
    height: 96px;
    display: block;
    filter: drop-shadow(0 10px 14px rgba(0, 0, 0, 0.55));
    transform-origin: 50% 82%;
  }
  .gift-trigger.shaking .gift-svg {
    animation: giftWobble 0.58s cubic-bezier(0.36, 0.07, 0.19, 0.97) both;
  }
  @keyframes giftWobble {
    0%   { transform: rotate(0deg) scale(1); }
    14%  { transform: rotate(-10deg) translateY(-4px) scale(1.04); }
    30%  { transform: rotate(9deg) translateY(-3px) scale(1.04); }
    46%  { transform: rotate(-7deg) translateY(-2px) scale(1.02); }
    62%  { transform: rotate(5deg) translateY(-1px) scale(1.01); }
    78%  { transform: rotate(-2.5deg) scale(1); }
    100% { transform: rotate(0deg) scale(1); }
  }

  .twinkle {
    animation: twinkleStar 3.2s ease-in-out infinite;
    transform-origin: center;
  }
  .twinkle.d2 { animation-delay: 1.1s; }
  .twinkle.d3 { animation-delay: 2.1s; }
  @keyframes twinkleStar {
    0%, 100% { opacity: 0.35; }
    50%      { opacity: 0.95; }
  }

  /* Tıklama parıltı katmanı */
  .sparkle-layer {
    position: absolute;
    inset: 0;
    pointer-events: none;
    overflow: visible;
    z-index: 5;
  }
  .sparkle {
    position: absolute;
    left: 50%;
    top: 48%;
    font-size: 12px;
    line-height: 1;
    pointer-events: none;
    animation: sparkleBurst 0.72s cubic-bezier(0.16, 1, 0.3, 1) forwards;
  }
  @keyframes sparkleBurst {
    0%   { opacity: 0; transform: translate(-50%, -50%) scale(0.4) rotate(0deg); }
    18%  { opacity: 1; }
    100% { opacity: 0; transform: translate(calc(-50% + var(--tx)), calc(-50% + var(--ty))) scale(1.1) rotate(var(--rot)); }
  }

  /* Tepki mesajı alanı */
  .tease-slot {
    position: relative;
    z-index: 3;
    min-height: 36px;
    width: 100%;
    max-width: 390px;
    display: flex;
    align-items: center;
    justify-content: center;
    margin: 2px 0 8px;
    padding: 0 6px;
  }
  .tease-text {
    font-size: 13px;
    font-weight: 500;
    line-height: 1.4;
    color: rgba(232, 217, 245, 0.66);
    transition: opacity 0.22s ease, transform 0.22s ease;
  }
  .tease-text.active {
    color: #F3E8FF;
  }
  .tease-text.fade-out {
    opacity: 0;
    transform: translateY(5px);
  }

  /* Kutuyu Salla butonu */
  .shake-btn {
    position: relative;
    z-index: 3;
    background: linear-gradient(135deg, #4E2A6B, #1C1225);
    border: 1px solid rgba(230, 199, 139, 0.45);
    color: #F3E8FF;
    border-radius: 999px;
    padding: 6px 18px;
    font-family: 'Manrope', sans-serif;
    font-size: 12.5px;
    font-weight: 600;
    letter-spacing: 0.2px;
    cursor: pointer;
    transition: all 0.2s ease;
    box-shadow: 0 8px 18px -10px rgba(0, 0, 0, 0.7);
    -webkit-tap-highlight-color: transparent;
  }
  .shake-btn:hover {
    background: linear-gradient(135deg, #C9A6E0, #E6C78B);
    border-color: #E6C78B;
    color: #1C1225;
  }
  .shake-btn:active {
    transform: scale(0.97);
  }

  /* Zamansız durum rozeti */
  .status-pill {
    position: relative;
    z-index: 3;
    margin-top: 9px;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 12px;
    border-radius: 999px;
    background: rgba(28, 18, 37, 0.72);
    border: 1px solid rgba(230, 199, 139, 0.34);
    font-family: 'Space Mono', monospace;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 1.5px;
    color: #E6C78B;
    text-transform: uppercase;
  }

  @media (max-width: 440px) {
    .mystery-stage {
      min-height: 242px;
      padding: 11px 10px 11px;
    }
    .gift-arena {
      width: 112px;
      height: 94px;
    }
    .gift-svg {
      width: 88px;
      height: 88px;
    }
    .tease-text {
      font-size: 12.3px;
    }
    .shake-btn {
      padding: 6px 15px;
      font-size: 12px;
    }
    .status-pill {
      font-size: 9.2px;
      letter-spacing: 1.2px;
      padding: 4px 10px;
    }
  }
</style>
</head>
<body>
  <div class="mystery-stage">
    <div class="snow-layer" aria-hidden="true">
      <span class="flake" style="left:6%;  width:3px; height:3px; --dx:12px;  animation-duration:10s;  animation-delay:-2s;"></span>
      <span class="flake gold" style="left:14%; width:2.5px; height:2.5px; --dx:-10px; animation-duration:13s;  animation-delay:-7s;"></span>
      <span class="flake" style="left:23%; width:4px; height:4px; --dx:18px;  animation-duration:9.5s; animation-delay:-4s;"></span>
      <span class="flake" style="left:33%; width:2.5px; height:2.5px; --dx:-14px; animation-duration:12s;  animation-delay:-9s;"></span>
      <span class="flake gold" style="left:42%; width:3px; height:3px; --dx:10px;  animation-duration:11s;  animation-delay:-1s;"></span>
      <span class="flake" style="left:51%; width:3.5px; height:3.5px; --dx:-16px; animation-duration:10.5s; animation-delay:-6s;"></span>
      <span class="flake" style="left:60%; width:2.5px; height:2.5px; --dx:14px;  animation-duration:13.5s; animation-delay:-3s;"></span>
      <span class="flake gold" style="left:69%; width:3px; height:3px; --dx:-12px; animation-duration:9.8s; animation-delay:-8s;"></span>
      <span class="flake" style="left:77%; width:4px; height:4px; --dx:15px;  animation-duration:11.5s; animation-delay:-5s;"></span>
      <span class="flake" style="left:85%; width:2.5px; height:2.5px; --dx:-10px; animation-duration:12.5s; animation-delay:-10s;"></span>
      <span class="flake gold" style="left:93%; width:3px; height:3px; --dx:-14px; animation-duration:10.2s; animation-delay:-2.5s;"></span>
      <span class="flake" style="left:28%; width:2px; height:2px; --dx:9px;   animation-duration:14s;  animation-delay:-11s;"></span>
      <span class="flake" style="left:72%; width:2px; height:2px; --dx:-8px;  animation-duration:13.8s; animation-delay:-4.5s;"></span>
    </div>

    <div class="gift-arena">
      <div class="gift-aura"></div>
      <div class="sparkle-layer" id="sparkle-layer"></div>
      <button type="button" class="gift-trigger" id="gift-trigger" aria-label="Hediye kutusunu salla">
        <svg class="gift-svg" viewBox="0 0 140 140" xmlns="http://www.w3.org/2000/svg">
          <defs>
            <linearGradient id="boxBody" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="#4E2A6B"/>
              <stop offset="100%" stop-color="#261336"/>
            </linearGradient>
            <linearGradient id="boxLid" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="#5E3580"/>
              <stop offset="100%" stop-color="#361B4D"/>
            </linearGradient>
            <linearGradient id="ribbonRed" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="#CC5562"/>
              <stop offset="55%" stop-color="#B23A48"/>
              <stop offset="100%" stop-color="#872432"/>
            </linearGradient>
            <linearGradient id="goldSheen" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="#F6E3B4"/>
              <stop offset="50%" stop-color="#E6C78B"/>
              <stop offset="100%" stop-color="#B99252"/>
            </linearGradient>
          </defs>

          <!-- Zemin gölgesi -->
          <ellipse cx="70" cy="125" rx="44" ry="7" fill="rgba(0,0,0,0.45)"/>

          <!-- Etrafındaki ince yıldız parıltıları -->
          <path class="twinkle" d="M22 40 L24 45 L29 47 L24 49 L22 54 L20 49 L15 47 L20 45 Z" fill="#E6C78B"/>
          <path class="twinkle d2" d="M118 34 L119.5 38 L123.5 39.5 L119.5 41 L118 45 L116.5 41 L112.5 39.5 L116.5 38 Z" fill="#C9A6E0"/>
          <circle class="twinkle d3" cx="116" cy="96" r="2.2" fill="#E6C78B"/>

          <!-- Kutu gövdesi -->
          <rect x="28" y="62" width="84" height="60" rx="8" fill="url(#boxBody)" stroke="rgba(201,166,224,0.34)" stroke-width="1.3"/>

          <!-- Dikey kurdele -->
          <rect x="61" y="62" width="18" height="60" fill="url(#ribbonRed)"/>
          <line x1="62.5" y1="62" x2="62.5" y2="122" stroke="#E6C78B" stroke-width="0.9" opacity="0.72"/>
          <line x1="77.5" y1="62" x2="77.5" y2="122" stroke="#E6C78B" stroke-width="0.9" opacity="0.72"/>

          <!-- Yatay ince altın/kırmızı bant -->
          <rect x="28" y="87" width="84" height="11" fill="url(#ribbonRed)" opacity="0.95"/>
          <line x1="28" y1="88" x2="112" y2="88" stroke="#E6C78B" stroke-width="0.8" opacity="0.65"/>
          <line x1="28" y1="97" x2="112" y2="97" stroke="#E6C78B" stroke-width="0.8" opacity="0.65"/>

          <!-- Kutu kapağı -->
          <rect x="22" y="45" width="96" height="21" rx="6" fill="url(#boxLid)" stroke="rgba(230,199,139,0.42)" stroke-width="1.2"/>
          <rect x="61" y="45" width="18" height="21" fill="url(#ribbonRed)"/>
          <line x1="62.5" y1="45" x2="62.5" y2="66" stroke="#E6C78B" stroke-width="0.9" opacity="0.75"/>
          <line x1="77.5" y1="45" x2="77.5" y2="66" stroke="#E6C78B" stroke-width="0.9" opacity="0.75"/>

          <!-- Kurdele fiyonk -->
          <path d="M68 45 C56 26, 36 27, 40 40 C43 47, 56 47, 66 45 Z" fill="url(#ribbonRed)" stroke="#E6C78B" stroke-width="1"/>
          <path d="M72 45 C84 26, 104 27, 100 40 C97 47, 84 47, 74 45 Z" fill="url(#ribbonRed)" stroke="#E6C78B" stroke-width="1"/>
          <circle cx="70" cy="44" r="6.5" fill="url(#ribbonRed)" stroke="#E6C78B" stroke-width="1.2"/>

          <!-- Balmumu / altın kilit mührü -->
          <circle cx="70" cy="92.5" r="12.5" fill="#9E2D3B" stroke="url(#goldSheen)" stroke-width="2"/>
          <circle cx="70" cy="92.5" r="9.2" fill="none" stroke="rgba(246,227,180,0.45)" stroke-width="0.8" stroke-dasharray="2 2"/>
          <!-- Mühür içindeki zarif altın kilit ikonu -->
          <path d="M66.8 91.2 V89.3 C66.8 87.5 68.2 86.2 70 86.2 C71.8 86.2 73.2 87.5 73.2 89.3 V91.2" fill="none" stroke="#F6E3B4" stroke-width="1.5" stroke-linecap="round"/>
          <rect x="65.2" y="91" width="9.6" height="7.4" rx="1.8" fill="url(#goldSheen)"/>
          <circle cx="70" cy="94.5" r="1.15" fill="#4E1620"/>
        </svg>
      </button>
    </div>

    <div class="tease-slot">
      <div class="tease-text" id="tease-text">Merak ediyorsan kutuya dokun veya hafifçe salla...</div>
    </div>

    <button type="button" class="shake-btn" id="shake-btn">🎁 Kutuyu Salla</button>

    <div class="status-pill">🔒 MÜHÜRLÜ • ÇOK YAKINDA</div>
  </div>

  <script>
    const MESSAGES = __TEASE_MESSAGES_JSON__;
    const trigger = document.getElementById('gift-trigger');
    const shakeBtn = document.getElementById('shake-btn');
    const teaseEl = document.getElementById('tease-text');
    const sparkleLayer = document.getElementById('sparkle-layer');

    let bag = [];
    let lastMsg = null;
    let fadeTimer = null;

    function shuffle(arr) {
      const copy = arr.slice();
      for (let i = copy.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [copy[i], copy[j]] = [copy[j], copy[i]];
      }
      return copy;
    }

    function nextMessage() {
      if (!MESSAGES || MESSAGES.length === 0) return "";
      if (MESSAGES.length === 1) return MESSAGES[0];
      if (bag.length === 0) {
        bag = shuffle(MESSAGES);
        if (bag[bag.length - 1] === lastMsg) {
          const first = bag.pop();
          bag.unshift(first);
        }
      }
      const msg = bag.pop();
      lastMsg = msg;
      return msg;
    }

    function spawnSparkles() {
      const glyphs = ['✦', '✧', '•', '✦'];
      const colors = ['#E6C78B', '#F6E3B4', '#C9A6E0', '#E8D9F5'];
      for (let i = 0; i < 12; i++) {
        const sp = document.createElement('span');
        sp.className = 'sparkle';
        sp.textContent = glyphs[i % glyphs.length];
        sp.style.color = colors[i % colors.length];
        sp.style.fontSize = (9 + Math.random() * 7).toFixed(1) + 'px';

        const angle = (Math.PI * 2 * i) / 12 + (Math.random() * 0.45 - 0.22);
        const dist = 36 + Math.random() * 32;
        sp.style.setProperty('--tx', (Math.cos(angle) * dist).toFixed(1) + 'px');
        sp.style.setProperty('--ty', (Math.sin(angle) * dist - 6).toFixed(1) + 'px');
        sp.style.setProperty('--rot', (Math.random() * 140 - 70).toFixed(0) + 'deg');

        sparkleLayer.appendChild(sp);
        setTimeout(() => sp.remove(), 750);
      }
    }

    function shakeBox() {
      trigger.classList.remove('shaking');
      void trigger.offsetWidth;
      trigger.classList.add('shaking');

      spawnSparkles();

      const msg = nextMessage();
      clearTimeout(fadeTimer);
      teaseEl.classList.add('fade-out');
      fadeTimer = setTimeout(() => {
        teaseEl.textContent = msg;
        teaseEl.classList.add('active');
        teaseEl.classList.remove('fade-out');
      }, 150);
    }

    trigger.addEventListener('click', shakeBox);
    shakeBtn.addEventListener('click', shakeBox);
  </script>
</body>
</html>"""


def render_mystery_box() -> None:
    with st.container(key="mystery_card"):
        st.markdown("<div class='arsiv-eyebrow' style='margin-bottom:6px;'>✨ YAKINDA AÇILIYOR</div>", unsafe_allow_html=True)
        st.markdown("<h3 class='arsiv-h3' style='margin-bottom:8px;'>Burada Yakında Bir Sürpriz Var</h3>", unsafe_allow_html=True)
        html = MYSTERY_BOX_HTML_TEMPLATE.replace(
            "__TEASE_MESSAGES_JSON__",
            json.dumps(MYSTERY_TEASE_MESSAGES, ensure_ascii=False),
        )
        components.html(html, height=258, scrolling=False)


def render_park_sim() -> None:
    with st.container(key="park_card"):
        st.markdown("<div class='arsiv-eyebrow'>SÜRÜŞ PRATİĞİ</div>", unsafe_allow_html=True)
        st.markdown("<h3 class='arsiv-h3'>Paralel Park Simülatörü</h3>", unsafe_allow_html=True)
        components.html(PARK_SIM_HTML, height=PARK_HEIGHT, scrolling=True)


# ======================================================================
# ANA AKIŞ — 3 Sekmeli Yeni Mimari
# ======================================================================

render_header()
render_surprise_banner()

tab_labels = [
    "💜 Arşivimiz",
    "🚗 Park Simülatörü",
]
if SHOW_BUDGET_PLANNER:
    tab_labels.append("💰 Bütçe Planlayıcı")

tabs = st.tabs(tab_labels)
tab_arsiv, tab_park = tabs[0], tabs[1]

with tab_arsiv:
    with st.container(key="arsiv_top_grid"):
        col_sayac, col_liste = st.columns([1, 1.25])
        with col_sayac:
            render_counter()
            render_music_box()
            render_movie_box()
        with col_liste:
            render_todo()
            render_mystery_box()
    render_album()
    render_archive()

with tab_park:
    render_park_sim()

if SHOW_BUDGET_PLANNER:
    with tabs[2]:
        render_budget_planner(get_budget_sheet, SHEETS_READY)

render_note_sidebar()
