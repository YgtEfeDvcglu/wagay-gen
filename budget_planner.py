"""
Kişisel Nakit Akışı ve PPF Bütçe Modelleyici — Native Streamlit Modülü

Hesaplama motoru, ki_isel_nakit_ak_ve_ppf_b_t_e_modelleyici.html içindeki
solveModel(cfg) algoritmasının birebir Python karşılığıdır:
- Her ayın başında (1. ay dahil, PPF getirisi başlamadan önce) F_t, O_t, S_t düşülür.
- PPF getirisi yalnızca pozitif kalan matrah K_t = B_{t-1} - F_t - O_t - S_t
  üzerinden işler (K_t > 1e-9 ise K_t * r, değilse 0).
"""

from __future__ import annotations

import copy
import datetime
import html as html_lib
import json
import math
from typing import Any, Callable

try:
    import streamlit as st
    import streamlit.components.v1 as components
except ImportError:  # Yerel birim testlerinde streamlit olmadan çözücüyü test edebilmek için
    st = None  # type: ignore
    components = None  # type: ignore


MONTH_NAMES = [
    "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
    "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık",
]

TR_TZ = datetime.timezone(datetime.timedelta(hours=3))


def _to_float(val: Any, default: float = 0.0) -> float:
    try:
        if val is None or val == "":
            return default
        num = float(val)
        return default if (math.isnan(num) or math.isinf(num)) else num
    except (TypeError, ValueError):
        return default


def get_default_budget_state() -> dict[str, Any]:
    """Referans HTML'deki getDefaultState() varsayılanlarını döndürür."""
    return {
        "capital": 60000.0,
        "months": 8,
        "grossRate": 3.00,
        "taxRate": 0.0,
        "buffer": 0.0,
        "inflation": 0.0,
        "inflateFree": False,
        "compareLow": 3.00,
        "compareHigh": 3.25,
        "nextFixedId": 4,
        "nextOneTimeId": 5,
        "fixedExpenses": [
            {"id": 1, "name": "Ulaşım", "amount": 1000.0},
            {"id": 2, "name": "Eğitim / Video Platformu", "amount": 350.0},
            {"id": 3, "name": "iCloud (170 + 50 TL)", "amount": 220.0},
        ],
        "oneTimeExpenses": [
            {"id": 1, "month": 1, "name": "Sınav Ücreti", "amount": 4000.0},
            {"id": 2, "month": 1, "name": "İlaç", "amount": 750.0},
            {"id": 3, "month": 1, "name": "Kitap", "amount": 2000.0},
            {"id": 4, "month": 3, "name": "Kitap", "amount": 1500.0},
        ],
    }


def normalize_budget_state(raw: Any) -> dict[str, Any]:
    """Kayıtlı/harici JSON durumunu güvenli ve tutarlı şemaya normalize eder."""
    default = get_default_budget_state()
    if not isinstance(raw, dict):
        return default

    months = max(1, min(36, int(round(_to_float(raw.get("months"), default["months"])))))

    raw_fixed = raw.get("fixedExpenses")
    fixed_list: list[dict[str, Any]] = []
    max_fixed_id = 0
    if isinstance(raw_fixed, list):
        for idx, item in enumerate(raw_fixed, start=1):
            if not isinstance(item, dict):
                continue
            item_id = int(round(_to_float(item.get("id"), idx)))
            if item_id <= 0:
                item_id = idx
            max_fixed_id = max(max_fixed_id, item_id)
            fixed_list.append({
                "id": item_id,
                "name": str(item.get("name", "")),
                "amount": round(max(0.0, _to_float(item.get("amount"), 0.0)), 6),
            })
    else:
        fixed_list = copy.deepcopy(default["fixedExpenses"])
        max_fixed_id = 3

    raw_ot = raw.get("oneTimeExpenses")
    ot_list: list[dict[str, Any]] = []
    max_ot_id = 0
    if isinstance(raw_ot, list):
        for idx, item in enumerate(raw_ot, start=1):
            if not isinstance(item, dict):
                continue
            item_id = int(round(_to_float(item.get("id"), idx)))
            if item_id <= 0:
                item_id = idx
            max_ot_id = max(max_ot_id, item_id)
            m = max(1, min(36, int(round(_to_float(item.get("month"), 1)))))
            ot_list.append({
                "id": item_id,
                "month": m,
                "name": str(item.get("name", "")),
                "amount": round(max(0.0, _to_float(item.get("amount"), 0.0)), 6),
            })
    else:
        ot_list = copy.deepcopy(default["oneTimeExpenses"])
        max_ot_id = 4

    next_fixed_id = max(
        max_fixed_id + 1,
        int(round(_to_float(raw.get("nextFixedId"), max_fixed_id + 1))),
    )
    next_ot_id = max(
        max_ot_id + 1,
        int(round(_to_float(raw.get("nextOneTimeId"), max_ot_id + 1))),
    )

    return {
        "capital": round(max(0.0, _to_float(raw.get("capital"), default["capital"])), 6),
        "months": months,
        "grossRate": round(max(0.0, min(50.0, _to_float(raw.get("grossRate"), default["grossRate"]))), 6),
        "taxRate": round(max(0.0, min(50.0, _to_float(raw.get("taxRate"), default["taxRate"]))), 6),
        "buffer": round(max(0.0, _to_float(raw.get("buffer"), default["buffer"])), 6),
        "inflation": round(max(0.0, min(30.0, _to_float(raw.get("inflation"), default["inflation"]))), 6),
        "inflateFree": bool(raw.get("inflateFree", default["inflateFree"])),
        "compareLow": round(max(0.0, min(50.0, _to_float(raw.get("compareLow"), default["compareLow"]))), 6),
        "compareHigh": round(max(0.0, min(50.0, _to_float(raw.get("compareHigh"), default["compareHigh"]))), 6),
        "nextFixedId": next_fixed_id,
        "nextOneTimeId": next_ot_id,
        "fixedExpenses": fixed_list,
        "oneTimeExpenses": ot_list,
    }


def canonical_state_json(state: dict[str, Any]) -> str:
    """Değişiklik karşılaştırması ve Google Sheets kaydı için deterministik JSON."""
    return json.dumps(normalize_budget_state(state), ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def get_month_label(index_1_based: int) -> str:
    m_idx = (index_1_based - 1) % 12
    year_offset = (index_1_based - 1) // 12
    return MONTH_NAMES[m_idx] if year_offset == 0 else f"{MONTH_NAMES[m_idx]} ({year_offset + 1}. Yıl)"


def fmt_tr_number(val: float, decimals: int = 2) -> str:
    clean = 0.0 if abs(val) < (0.5 * (10 ** (-decimals))) else val
    formatted = f"{clean:,.{decimals}f}"
    return formatted.replace(",", "_").replace(".", ",").replace("_", ".")


def fmt_currency(val: float) -> str:
    clean = 0.0 if abs(val) < 0.005 else val
    return f"{fmt_tr_number(clean, 2)} TL"


def fmt_percent(val: float) -> str:
    return f"%{fmt_tr_number(val, 2)}"


def fmt_compact(val: float) -> str:
    if abs(val) >= 1000.0:
        scaled = val / 1000.0
        txt = f"{scaled:,.1f}".replace(",", "_").replace(".", ",").replace("_", ".")
        if txt.endswith(",0"):
            txt = txt[:-2]
        return f"{txt}B"
    return fmt_tr_number(round(val), 0)


def solve_budget_model(cfg: dict[str, Any]) -> dict[str, Any]:
    """
    Kesin Finansal Çözücü Motoru.
    Her ayın başında (1. ay dahil, PPF getirisi başlamadan önce) F_t, O_t ve S_t düşülür.
    PPF getirisi yalnızca pozitif kalan matrah K_t = B_{t-1} - F_t - O_t - S_t üzerinden işler.
    """
    N = max(1, min(36, int(round(_to_float(cfg.get("months"), 1.0)))))
    capital = max(0.0, _to_float(cfg.get("capital"), 0.0))
    gross_rate = max(0.0, _to_float(cfg.get("grossRate"), 0.0))
    tax_rate = max(0.0, min(100.0, _to_float(cfg.get("taxRate"), 0.0)))
    net_rate_pct = gross_rate * (1.0 - tax_rate / 100.0)
    r = net_rate_pct / 100.0
    q = 1.0 + r
    buffer = max(0.0, _to_float(cfg.get("buffer"), 0.0))
    infl = max(0.0, _to_float(cfg.get("inflation"), 0.0)) / 100.0
    inflate_free = bool(cfg.get("inflateFree", False))

    base_fixed = sum(
        max(0.0, _to_float(item.get("amount"), 0.0))
        for item in cfg.get("fixedExpenses", [])
    )

    one_time_by_month = [0.0] * (N + 1)
    for item in cfg.get("oneTimeExpenses", []):
        m = int(round(_to_float(item.get("month"), 1.0)))
        if 1 <= m <= N:
            one_time_by_month[m] += max(0.0, _to_float(item.get("amount"), 0.0))

    pv_non_free = 0.0
    pv_free_factor = 0.0
    fixed_arr: list[float] = []
    weight_arr: list[float] = []

    for t in range(1, N + 1):
        infl_factor = (1.0 + infl) ** (t - 1)
        f_t = base_fixed * infl_factor
        o_t = one_time_by_month[t]
        w_t = infl_factor if inflate_free else 1.0
        discount = q ** (t - 1)

        fixed_arr.append(f_t)
        weight_arr.append(w_t)
        pv_non_free += (f_t + o_t) / discount
        pv_free_factor += w_t / discount

    pv_buffer = buffer / (q ** N)
    free_base = (capital - pv_buffer - pv_non_free) / pv_free_factor

    # İleriye dönük ay ay nakit akışı simülasyonu
    balance = capital
    rows: list[dict[str, Any]] = []
    total_fixed = 0.0
    total_one_time = 0.0
    total_free = 0.0
    total_ppf = 0.0
    min_remaining = math.inf

    for t in range(1, N + 1):
        start_bal = balance
        f_t = fixed_arr[t - 1]
        o_t = one_time_by_month[t]
        s_t = free_base * weight_arr[t - 1]
        remaining = start_bal - f_t - o_t - s_t  # PPF Matrahı (K_t)
        if remaining < min_remaining:
            min_remaining = remaining

        ppf = remaining * r if remaining > 1e-9 else 0.0
        end_bal = remaining + ppf
        if abs(end_bal) < 1e-6:
            end_bal = 0.0

        rows.append({
            "month": t,
            "label": get_month_label(t),
            "startBal": start_bal,
            "fixed": f_t,
            "oneTime": o_t,
            "free": s_t,
            "remaining": 0.0 if abs(remaining) < 1e-6 else remaining,
            "ppf": ppf,
            "endBal": end_bal,
        })

        total_fixed += f_t
        total_one_time += o_t
        total_free += s_t
        total_ppf += ppf
        balance = end_bal

    return {
        "N": N,
        "capital": capital,
        "buffer": buffer,
        "netRatePct": net_rate_pct,
        "inflateFree": inflate_free,
        "freeBase": free_base,
        "freeLast": free_base * weight_arr[N - 1],
        "rows": rows,
        "totals": {
            "fixed": total_fixed,
            "oneTime": total_one_time,
            "free": total_free,
            "ppf": total_ppf,
            "allOutflows": total_fixed + total_one_time + total_free,
            "endBal": rows[-1]["endBal"],
        },
        "isDeficit": free_base < -0.005 or min_remaining < -0.05,
    }


def build_csv_bytes(result: dict[str, Any]) -> bytes:
    """UTF-8 BOM'lu, noktalı virgül ayraçlı, Türkçe ondalık virgüllü CSV üretir."""
    header = [
        "Ay", "Dönem Başı Bakiye", "Sabit Gider",
        "Tek Seferlik Gider", "Serbest Harcama", "PPF Matrahı (Kalan)",
        "PPF Getirisi", "Dönem Sonu Bakiye",
    ]
    lines = [";".join(header)]
    for r in result["rows"]:
        lines.append(";".join([
            f"{r['month']}. {r['label']}",
            f"{r['startBal']:.2f}".replace(".", ","),
            f"{r['fixed']:.2f}".replace(".", ","),
            f"{r['oneTime']:.2f}".replace(".", ","),
            f"{r['free']:.2f}".replace(".", ","),
            f"{r['remaining']:.2f}".replace(".", ","),
            f"{r['ppf']:.2f}".replace(".", ","),
            f"{r['endBal']:.2f}".replace(".", ","),
        ]))
    content = "\ufeff" + "\n".join(lines)
    return content.encode("utf-8")


def build_svg_chart_html(result: dict[str, Any]) -> str:
    """Sıfır ek bağımlılıkla koyu lila temalı, hover + dokunmatik tooltip'li çift eksenli SVG grafik."""
    rows = result["rows"]
    W = 820
    H = 290
    pad_top, pad_right, pad_bottom, pad_left = 22, 62, 38, 62
    plot_w = W - pad_left - pad_right
    plot_h = H - pad_top - pad_bottom

    max_bal = max([result["capital"], 1000.0] + [max(r["startBal"], r["endBal"]) for r in rows])
    max_ppf = max([100.0] + [r["ppf"] for r in rows])
    y_bal_max = math.ceil((max_bal * 1.08) / 1000.0) * 1000.0
    y_ppf_max = math.ceil((max_ppf * 1.18) / 100.0) * 100.0

    n = len(rows)
    slot_w = plot_w / n
    bar_w = min(36.0, max(6.0, slot_w * 0.34))
    gap = min(6.0, slot_w * 0.08)

    svg_parts: list[str] = [
        """<defs>
          <linearGradient id="balBarGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#D7B8EE" stop-opacity="0.95"/>
            <stop offset="100%" stop-color="#8A56B8" stop-opacity="0.82"/>
          </linearGradient>
          <linearGradient id="ppfBarGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#6EE7B7" stop-opacity="0.95"/>
            <stop offset="100%" stop-color="#10B981" stop-opacity="0.82"/>
          </linearGradient>
        </defs>"""
    ]

    ticks = 4
    for i in range(ticks + 1):
        frac = i / ticks
        y = pad_top + plot_h - frac * plot_h
        bal_val = y_bal_max * frac
        ppf_val = y_ppf_max * frac
        dash = "" if i == 0 else 'stroke-dasharray="3 3"'
        stroke_col = "rgba(201,166,224,0.28)" if i == 0 else "rgba(201,166,224,0.14)"
        svg_parts.append(
            f'<line x1="{pad_left}" y1="{y:.2f}" x2="{W - pad_right}" y2="{y:.2f}" '
            f'stroke="{stroke_col}" {dash} />'
        )
        svg_parts.append(
            f'<text x="{pad_left - 10}" y="{y + 4:.2f}" text-anchor="end" '
            f'font-size="11" fill="#C9A6E0" font-family="Space Mono, monospace">'
            f'{html_lib.escape(fmt_compact(bal_val))}</text>'
        )
        svg_parts.append(
            f'<text x="{W - pad_right + 10}" y="{y + 4:.2f}" text-anchor="start" '
            f'font-size="11" fill="#6EE7B7" font-family="Space Mono, monospace">'
            f'{html_lib.escape(fmt_compact(ppf_val))}</text>'
        )

    line_points: list[str] = []
    tooltip_payload: list[dict[str, str]] = []

    for i, r in enumerate(rows):
        cx = pad_left + slot_w * i + slot_w / 2.0
        bal_h = (max(0.0, r["endBal"]) / y_bal_max) * plot_h
        ppf_h = (max(0.0, r["ppf"]) / y_ppf_max) * plot_h

        bal_x = cx - bar_w - gap / 2.0
        ppf_x = cx + gap / 2.0
        bal_y = pad_top + plot_h - bal_h
        ppf_y = pad_top + plot_h - ppf_h

        line_points.append(f"{cx:.2f},{bal_y:.2f}")

        short_label = f"{r['month']}.Ay" if n > 14 else r["label"].split(" ")[0][:6]
        font_sz = 9.5 if n > 12 else 11.5

        svg_parts.append(
            f'<rect x="{bal_x:.2f}" y="{bal_y:.2f}" width="{bar_w:.2f}" '
            f'height="{max(1.5, bal_h):.2f}" rx="4" fill="url(#balBarGrad)" />'
        )
        svg_parts.append(
            f'<rect x="{ppf_x:.2f}" y="{ppf_y:.2f}" width="{bar_w:.2f}" '
            f'height="{max(1.5, ppf_h):.2f}" rx="4" fill="url(#ppfBarGrad)" />'
        )
        svg_parts.append(
            f'<text x="{cx:.2f}" y="{H - 12}" text-anchor="middle" '
            f'font-size="{font_sz}" font-weight="600" fill="#E8D9F5" '
            f'font-family="Manrope, sans-serif">{html_lib.escape(short_label)}</text>'
        )

        tooltip_payload.append({
            "title": f"{r['month']}. Ay — {r['label']}",
            "startBal": fmt_currency(r["startBal"]),
            "outflows": "-" + fmt_currency(r["fixed"] + r["oneTime"] + r["free"]),
            "remaining": fmt_currency(r["remaining"]),
            "ppf": "+" + fmt_currency(r["ppf"]),
            "endBal": fmt_currency(r["endBal"]),
        })

    if n > 1:
        svg_parts.append(
            f'<polyline fill="none" stroke="#F3E8FF" stroke-width="2.2" '
            f'points="{" ".join(line_points)}" opacity="0.88" />'
        )
        for i, r in enumerate(rows):
            cx = pad_left + slot_w * i + slot_w / 2.0
            bal_y = pad_top + plot_h - (max(0.0, r["endBal"]) / y_bal_max) * plot_h
            svg_parts.append(
                f'<circle cx="{cx:.2f}" cy="{bal_y:.2f}" r="3.6" '
                f'fill="#1C1225" stroke="#F3E8FF" stroke-width="2" />'
            )

    for i in range(n):
        x = pad_left + slot_w * i
        svg_parts.append(
            f'<rect class="chart-hit" data-idx="{i}" x="{x:.2f}" y="{pad_top}" '
            f'width="{slot_w:.2f}" height="{plot_h}" fill="transparent" style="cursor:pointer;" />'
        )

    svg_inner = "\n".join(svg_parts)
    payload_json = json.dumps(tooltip_payload, ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<style>
  @import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;600;700&family=Space+Mono:wght@400;700&display=swap');
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    background: transparent;
    color: #E8D9F5;
    font-family: 'Manrope', sans-serif;
    overflow: hidden;
  }}
  .chart-shell {{
    position: relative;
    width: 100%;
    padding: 4px 2px 6px 2px;
  }}
  .legend {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    margin-bottom: 8px;
    font-size: 12px;
    color: rgba(232,217,245,0.78);
  }}
  .legend-items {{
    display: flex;
    flex-wrap: wrap;
    gap: 14px;
  }}
  .legend-item {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
  }}
  .dot {{
    width: 10px;
    height: 10px;
    border-radius: 3px;
    display: inline-block;
  }}
  .hint {{
    font-size: 11px;
    color: rgba(201,166,224,0.65);
  }}
  .svg-box {{
    position: relative;
    width: 100%;
  }}
  svg {{
    width: 100%;
    height: auto;
    max-height: 295px;
    display: block;
    overflow: visible;
  }}
  .chart-hit:hover {{
    fill: rgba(201,166,224,0.08);
  }}
  .tooltip {{
    position: absolute;
    pointer-events: none;
    background: rgba(20, 11, 29, 0.96);
    border: 1px solid rgba(201,166,224,0.48);
    color: #F4EBFA;
    padding: 10px 12px;
    border-radius: 10px;
    font-size: 12px;
    line-height: 1.55;
    box-shadow: 0 12px 28px rgba(0,0,0,0.55);
    opacity: 0;
    transition: opacity 0.12s ease;
    z-index: 30;
    min-width: 220px;
    max-width: calc(100% - 16px);
    font-variant-numeric: tabular-nums;
  }}
  .tooltip.visible {{ opacity: 1; }}
  .tt-title {{
    font-weight: 700;
    font-size: 12.5px;
    color: #E8D9F5;
    border-bottom: 1px solid rgba(201,166,224,0.2);
    padding-bottom: 4px;
    margin-bottom: 5px;
  }}
  .tt-row {{
    display: flex;
    justify-content: space-between;
    gap: 12px;
  }}
  @media (max-width: 520px) {{
    .legend {{ font-size: 11px; gap: 6px; }}
    .tooltip {{ font-size: 11px; min-width: 195px; padding: 8px 10px; }}
  }}
</style>
</head>
<body>
  <div class="chart-shell">
    <div class="legend">
      <div class="legend-items">
        <span class="legend-item"><span class="dot" style="background:#C9A6E0;"></span>Dönem Sonu Bakiye (Sol Eksen)</span>
        <span class="legend-item"><span class="dot" style="background:#34D399;"></span>Aylık PPF Getirisi (Sağ Eksen)</span>
      </div>
      <span class="hint">Detay için ayın üzerine gel / dokun</span>
    </div>
    <div class="svg-box" id="wrap">
      <svg viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid meet">
        {svg_inner}
      </svg>
      <div id="tt" class="tooltip"></div>
    </div>
  </div>
  <script>
    const DATA = {payload_json};
    const wrap = document.getElementById('wrap');
    const tt = document.getElementById('tt');

    function esc(s) {{
      return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
    }}

    function showTooltip(idx, clientX, clientY) {{
      const d = DATA[idx];
      if (!d) return;
      const rect = wrap.getBoundingClientRect();
      const relX = clientX - rect.left;
      const relY = clientY - rect.top;

      tt.innerHTML =
        '<div class="tt-title">' + esc(d.title) + '</div>' +
        '<div class="tt-row"><span>Dönem Başı:</span><strong>' + esc(d.startBal) + '</strong></div>' +
        '<div class="tt-row"><span>Toplam Giderler:</span><span style="color:#FDA4AF;">' + esc(d.outflows) + '</span></div>' +
        '<div class="tt-row"><span>PPF Matrahı (Kalan):</span><strong style="color:#E8D9F5;">' + esc(d.remaining) + '</strong></div>' +
        '<div class="tt-row"><span>PPF Getirisi:</span><strong style="color:#6EE7B7;">' + esc(d.ppf) + '</strong></div>' +
        '<div class="tt-row"><span>Dönem Sonu:</span><strong style="color:#C9A6E0;">' + esc(d.endBal) + '</strong></div>';

      const ttW = Math.min(235, rect.width - 12);
      const left = (relX + 14 + ttW > rect.width) ? Math.max(6, relX - ttW - 14) : Math.max(6, relX + 14);
      const top = Math.max(4, Math.min(rect.height - 135, relY - 36));
      tt.style.left = left + 'px';
      tt.style.top = top + 'px';
      tt.classList.add('visible');
    }}

    document.querySelectorAll('.chart-hit').forEach((el) => {{
      const idx = Number(el.dataset.idx);
      el.addEventListener('mousemove', (e) => showTooltip(idx, e.clientX, e.clientY));
      el.addEventListener('click', (e) => showTooltip(idx, e.clientX, e.clientY));
      el.addEventListener('touchstart', (e) => {{
        if (e.touches && e.touches[0]) {{
          showTooltip(idx, e.touches[0].clientX, e.touches[0].clientY);
        }}
      }}, {{ passive: true }});
      el.addEventListener('mouseleave', () => tt.classList.remove('visible'));
    }});

    document.addEventListener('click', (e) => {{
      if (!e.target.classList || !e.target.classList.contains('chart-hit')) {{
        tt.classList.remove('visible');
      }}
    }});
  </script>
</body>
</html>"""


def _format_saved_timestamp(iso_str: str) -> str:
    if not iso_str:
        return ""
    try:
        dt = datetime.datetime.fromisoformat(iso_str)
        return dt.strftime("%d.%m.%Y %H:%M")
    except ValueError:
        return iso_str


def _load_budget_from_sheets(
    get_sheet_fn: Callable[[], Any] | None,
    sheets_ready: bool,
) -> tuple[dict[str, Any], str, str | None]:
    """Google Sheets 'ButcePlanlayici' sekmesinden son kaydedilen bütçeyi okur."""
    default = get_default_budget_state()
    if not sheets_ready or get_sheet_fn is None:
        return default, "", None

    try:
        ws = get_sheet_fn()
        if ws is None:
            return default, "", None
        values = ws.get("A2:B2")
        if values and len(values) > 0 and len(values[0]) >= 2 and values[0][1].strip():
            parsed = json.loads(values[0][1])
            return normalize_budget_state(parsed), str(values[0][0]).strip(), None
        return default, "", None
    except Exception as exc:
        return default, "", f"Kayıtlı bütçe okunurken hata oluştu ({exc}); varsayılan veriler yüklendi."


def _save_budget_to_sheets(
    state: dict[str, Any],
    get_sheet_fn: Callable[[], Any] | None,
    sheets_ready: bool,
) -> tuple[bool, str, str]:
    """Güncel bütçe durumunu tek seferde A2:B2 hücrelerine yazar."""
    if not sheets_ready or get_sheet_fn is None:
        return False, "", "Google Sheets bağlantısı aktif değil; değişiklikler yalnızca bu oturumda tutuluyor."

    try:
        ws = get_sheet_fn()
        if ws is None:
            return False, "", "ButcePlanlayici sekmesine ulaşılamadı."
        now_str = datetime.datetime.now(TR_TZ).isoformat(timespec="seconds")
        payload = canonical_state_json(state)
        ws.update([[now_str, payload]], "A2:B2")
        return True, now_str, "Bütçe planı Google Sheets'e kaydedildi."
    except Exception as exc:
        return False, "", f"Kaydetme sırasında hata oluştu: {exc}"


def _init_session_state(
    get_sheet_fn: Callable[[], Any] | None,
    sheets_ready: bool,
) -> None:
    if "budget_initialized" not in st.session_state:
        loaded, saved_at, err = _load_budget_from_sheets(get_sheet_fn, sheets_ready)
        st.session_state.budget_state = copy.deepcopy(loaded)
        st.session_state.budget_saved_state = copy.deepcopy(loaded)
        st.session_state.budget_last_saved_at = saved_at
        st.session_state.budget_load_error = err
        st.session_state.budget_flash = None
        st.session_state.budget_rev = 0
        st.session_state.budget_initialized = True


def _bump_rev() -> None:
    st.session_state.budget_rev = int(st.session_state.get("budget_rev", 0)) + 1


def _render_kpi_cards(res: dict[str, Any], inflation: float) -> None:
    free_label = (
        "1. Ay Serbest Harcama Limiti"
        if res["inflateFree"] and inflation > 0
        else "Aylık Serbest Harcama Limiti"
    )
    free_sub = (
        f"Son ay ({res['N']}. ay): {fmt_currency(res['freeLast'])}"
        if res["inflateFree"] and inflation > 0
        else f"Günlük ortalama: {fmt_currency(res['freeBase'] / 30.0)}"
    )
    ppf_share = (res["totals"]["ppf"] / res["capital"] * 100.0) if res["capital"] > 0 else 0.0
    outflow_breakdown = (
        f"Sabit: {fmt_compact(res['totals']['fixed'])} • "
        f"Tek: {fmt_compact(res['totals']['oneTime'])} • "
        f"Serbest: {fmt_compact(res['totals']['free'])}"
    )
    end_bal_cls = "bp-val-neg" if res["totals"]["endBal"] < -0.01 else ""

    kpi_html = f"""
    <div class="bp-kpi-grid">
      <div class="bp-kpi-card bp-kpi-highlight">
        <div class="bp-kpi-label">{html_lib.escape(free_label)}</div>
        <div class="bp-kpi-value">{html_lib.escape(fmt_currency(res['freeBase']))}</div>
        <div class="bp-kpi-sub">{html_lib.escape(free_sub)}</div>
      </div>
      <div class="bp-kpi-card">
        <div class="bp-kpi-label">Toplam PPF Getirisi</div>
        <div class="bp-kpi-value bp-val-pos">{html_lib.escape(fmt_currency(res['totals']['ppf']))}</div>
        <div class="bp-kpi-sub">Başlangıç sermayesine katkı: {html_lib.escape(fmt_percent(ppf_share))}</div>
      </div>
      <div class="bp-kpi-card">
        <div class="bp-kpi-label">Toplam Gider (Tüm Kalemler)</div>
        <div class="bp-kpi-value">{html_lib.escape(fmt_currency(res['totals']['allOutflows']))}</div>
        <div class="bp-kpi-sub">{html_lib.escape(outflow_breakdown)}</div>
      </div>
      <div class="bp-kpi-card">
        <div class="bp-kpi-label">Dönem Sonu Bakiye</div>
        <div class="bp-kpi-value {end_bal_cls}">{html_lib.escape(fmt_currency(res['totals']['endBal']))}</div>
        <div class="bp-kpi-sub">Hedef tampon: {html_lib.escape(fmt_currency(res['buffer']))}</div>
      </div>
    </div>
    """
    st.markdown(kpi_html, unsafe_allow_html=True)


def _diff_badge_html(diff_val: float) -> str:
    if abs(diff_val) < 0.01:
        return '<span class="bp-diff-tag bp-diff-neutral">Aktif planla aynı</span>'
    cls = "bp-diff-pos" if diff_val >= 0 else "bp-diff-neg"
    sign = "+" if diff_val >= 0 else ""
    return f'<span class="bp-diff-tag {cls}">{sign}{html_lib.escape(fmt_currency(diff_val))}/ay</span>'


def _render_cashflow_table(res: dict[str, Any]) -> None:
    body_rows: list[str] = []
    for r in res["rows"]:
        ot_cls = "bp-val-muted" if r["oneTime"] == 0 else ""
        free_cls = "bp-val-neg" if r["free"] < 0 else "bp-val-accent"
        end_cls = "bp-val-neg" if r["endBal"] < -0.01 else ""
        body_rows.append(
            "<tr>"
            f"<td><strong>{r['month']}. {html_lib.escape(r['label'])}</strong></td>"
            f"<td>{html_lib.escape(fmt_currency(r['startBal']))}</td>"
            f"<td>{html_lib.escape(fmt_currency(r['fixed']))}</td>"
            f'<td class="{ot_cls}">{html_lib.escape(fmt_currency(r["oneTime"]))}</td>'
            f'<td class="{free_cls}">{html_lib.escape(fmt_currency(r["free"]))}</td>'
            f'<td class="bp-val-matrah">{html_lib.escape(fmt_currency(r["remaining"]))}</td>'
            f'<td class="bp-val-pos">{html_lib.escape(fmt_currency(r["ppf"]))}</td>'
            f'<td class="{end_cls}"><strong>{html_lib.escape(fmt_currency(r["endBal"]))}</strong></td>'
            "</tr>"
        )

    tot = res["totals"]
    tot_free_cls = "bp-val-neg" if tot["free"] < 0 else "bp-val-accent"
    tot_end_cls = "bp-val-neg" if tot["endBal"] < -0.01 else ""

    table_html = f"""
    <div class="bp-card-head">
      <div class="bp-card-title">Ay Ay Detaylı Nakit Akışı Tablosu</div>
      <span class="bp-badge">{res['N']} Aylık Projeksiyon • {html_lib.escape(fmt_percent(res['netRatePct']))} Net</span>
    </div>
    <div class="bp-mobile-scroll-hint">↔ Tüm sütunları görmek için tabloyu yatay kaydırabilirsin</div>
    <div class="bp-table-wrap">
      <table class="bp-table">
        <thead>
          <tr>
            <th>Ay</th>
            <th>Dönem Başı Bakiye</th>
            <th>Sabit Gider</th>
            <th>Tek Seferlik Gider</th>
            <th>Serbest Harcama</th>
            <th>PPF Matrahı (Kalan)</th>
            <th>PPF Getirisi</th>
            <th>Dönem Sonu Bakiye</th>
          </tr>
        </thead>
        <tbody>
          {"".join(body_rows)}
        </tbody>
        <tfoot>
          <tr>
            <td>TOPLAM</td>
            <td class="bp-val-muted">—</td>
            <td>{html_lib.escape(fmt_currency(tot['fixed']))}</td>
            <td>{html_lib.escape(fmt_currency(tot['oneTime']))}</td>
            <td class="{tot_free_cls}">{html_lib.escape(fmt_currency(tot['free']))}</td>
            <td class="bp-val-muted">—</td>
            <td class="bp-val-pos">{html_lib.escape(fmt_currency(tot['ppf']))}</td>
            <td class="{tot_end_cls}">{html_lib.escape(fmt_currency(tot['endBal']))}</td>
          </tr>
        </tfoot>
      </table>
    </div>
    """
    st.markdown(table_html, unsafe_allow_html=True)


def render_budget_planner(
    get_sheet_fn: Callable[[], Any] | None,
    sheets_ready: bool,
) -> None:
    """Native Streamlit Kişisel Nakit Akışı ve PPF Bütçe Modelleyici arayüzü."""
    if st is None or components is None:
        raise RuntimeError("Streamlit yüklü olmadan arayüz oluşturulamaz.")

    _init_session_state(get_sheet_fn, sheets_ready)

    state: dict[str, Any] = st.session_state.budget_state
    saved_state: dict[str, Any] = st.session_state.budget_saved_state
    rev: int = st.session_state.budget_rev

    res = solve_budget_model(state)
    has_unsaved = canonical_state_json(state) != canonical_state_json(saved_state)

    # --- Callbacks (bir sonraki render'da ilk satırdan itibaren güncel veri garantisi) ---
    def cb_update_field(field: str, widget_key: str, cast_fn: Callable[[Any], Any]) -> None:
        val = st.session_state.get(widget_key)
        st.session_state.budget_state[field] = cast_fn(val)

    def cb_apply_preset(preset_name: str) -> None:
        cur = st.session_state.budget_state
        if preset_name == "temkinli":
            cur["grossRate"] = 3.00
            cur["taxRate"] = 0.0
        elif preset_name == "iyimser":
            cur["grossRate"] = 3.25
            cur["taxRate"] = 0.0
        elif preset_name == "stopajli":
            cur["grossRate"] = 3.53
            cur["taxRate"] = 15.0
        elif preset_name == "tampon":
            cur["buffer"] = 0.0 if abs(_to_float(cur.get("buffer"), 0.0) - 3000.0) < 1e-6 else 3000.0
        _bump_rev()

    def cb_update_fixed(item_id: int, field: str, widget_key: str) -> None:
        val = st.session_state.get(widget_key)
        for item in st.session_state.budget_state["fixedExpenses"]:
            if item["id"] == item_id:
                item[field] = str(val or "") if field == "name" else max(0.0, _to_float(val, 0.0))
                break

    def cb_add_fixed() -> None:
        cur = st.session_state.budget_state
        nid = int(cur.get("nextFixedId", 1))
        cur["fixedExpenses"].append({"id": nid, "name": "Yeni Sabit Gider", "amount": 0.0})
        cur["nextFixedId"] = nid + 1

    def cb_del_fixed(item_id: int) -> None:
        cur = st.session_state.budget_state
        cur["fixedExpenses"] = [x for x in cur["fixedExpenses"] if x["id"] != item_id]

    def cb_update_ot(item_id: int, field: str, widget_key: str) -> None:
        val = st.session_state.get(widget_key)
        for item in st.session_state.budget_state["oneTimeExpenses"]:
            if item["id"] == item_id:
                if field == "name":
                    item["name"] = str(val or "")
                elif field == "month":
                    item["month"] = max(1, min(36, int(val or 1)))
                else:
                    item["amount"] = max(0.0, _to_float(val, 0.0))
                break

    def cb_add_ot() -> None:
        cur = st.session_state.budget_state
        nid = int(cur.get("nextOneTimeId", 1))
        cur["oneTimeExpenses"].append({"id": nid, "month": 1, "name": "Yeni Gider", "amount": 0.0})
        cur["nextOneTimeId"] = nid + 1

    def cb_del_ot(item_id: int) -> None:
        cur = st.session_state.budget_state
        cur["oneTimeExpenses"] = [x for x in cur["oneTimeExpenses"] if x["id"] != item_id]

    def cb_save_to_cloud() -> None:
        ok, saved_at, msg = _save_budget_to_sheets(st.session_state.budget_state, get_sheet_fn, sheets_ready)
        if ok:
            st.session_state.budget_saved_state = copy.deepcopy(normalize_budget_state(st.session_state.budget_state))
            st.session_state.budget_last_saved_at = saved_at
            st.session_state.budget_flash = ("success", msg)
        else:
            st.session_state.budget_flash = ("warning", msg)

    def cb_revert_to_saved() -> None:
        st.session_state.budget_state = copy.deepcopy(st.session_state.budget_saved_state)
        st.session_state.budget_flash = ("info", "Son kaydedilen duruma geri dönüldü.")
        _bump_rev()

    def cb_reload_from_cloud() -> None:
        loaded, saved_at, err = _load_budget_from_sheets(get_sheet_fn, sheets_ready)
        st.session_state.budget_state = copy.deepcopy(loaded)
        st.session_state.budget_saved_state = copy.deepcopy(loaded)
        st.session_state.budget_last_saved_at = saved_at
        if err:
            st.session_state.budget_flash = ("warning", err)
        else:
            st.session_state.budget_flash = ("info", "Buluttaki en güncel bütçe yüklendi.")
        _bump_rev()

    def cb_reset_defaults() -> None:
        st.session_state.budget_state = get_default_budget_state()
        st.session_state.budget_flash = (
            "info",
            "Varsayılan değerler yüklendi. Kalıcı olması için 'Değişiklikleri Kaydet' butonuna basabilirsin.",
        )
        _bump_rev()

    # ==================================================================
    # ÜST BAŞLIK + KAYDETME DURUMU VE AKSİYON ÇUBUĞU
    # ==================================================================
    with st.container(key="budget_header_card"):
        last_saved_label = _format_saved_timestamp(st.session_state.get("budget_last_saved_at", ""))
        saved_meta = f"Son kayıt: {last_saved_label}" if last_saved_label else "Henüz bulut kaydı yok (varsayılan plan)"
        st.markdown(
            "<div class='bp-top-head'>"
            "<div>"
            "<div class='arsiv-eyebrow' style='margin-bottom:4px;'>NAKIT AKIŞI &amp; PPF ÇÖZÜCÜSÜ</div>"
            "<h3 class='arsiv-h3' style='margin-bottom:4px;'>Kişisel Nakit Akışı ve PPF Bütçe Modelleyici</h3>"
            "<div class='arsiv-caption' style='margin:0;'>Ay başı gider düşümü sonrası kalan matrah üzerinden bileşik getiri çözücüsü</div>"
            "</div>"
            f"<div class='bp-sync-pill'>{html_lib.escape(saved_meta)}</div>"
            "</div>",
            unsafe_allow_html=True,
        )

        if not sheets_ready:
            st.markdown(
                "<div class='bp-banner bp-banner-warn'>"
                "⚠️ Google Sheets bağlantısı şu an kurulu değil. Bütçe planlayıcı oturum içi olarak çalışmaya devam eder; "
                "sayfa yenilendiğinde değişiklikler sıfırlanır."
                "</div>",
                unsafe_allow_html=True,
            )
        elif st.session_state.get("budget_load_error"):
            st.markdown(
                f"<div class='bp-banner bp-banner-warn'>⚠️ {html_lib.escape(st.session_state.budget_load_error)}</div>",
                unsafe_allow_html=True,
            )
            st.session_state.budget_load_error = None

        if has_unsaved:
            st.markdown(
                "<div class='bp-banner bp-banner-unsaved'>"
                "⚠️ <strong>Kaydedilmemiş değişiklikler var.</strong> "
                "Diğer cihazlardan ve sayfa yenilemelerinden sonra korunması için "
                "<strong>Değişiklikleri Kaydet</strong> butonuna bas."
                "</div>",
                unsafe_allow_html=True,
            )

        flash = st.session_state.get("budget_flash")
        if flash:
            kind, msg = flash
            if kind == "success":
                st.success(f"✅ {msg}")
            elif kind == "warning":
                st.warning(msg)
            else:
                st.info(msg)
            st.session_state.budget_flash = None

        act_c1, act_c2, act_c3, act_c4, act_c5 = st.columns([1.45, 1.1, 1.1, 1.0, 1.25])
        with act_c1:
            st.button(
                "💾 Değişiklikleri Kaydet",
                key="bp_btn_save",
                use_container_width=True,
                disabled=(not sheets_ready),
                on_click=cb_save_to_cloud,
            )
        with act_c2:
            st.button(
                "↩ Son Kayda Dön",
                key="bp_btn_revert",
                use_container_width=True,
                disabled=(not has_unsaved),
                on_click=cb_revert_to_saved,
            )
        with act_c3:
            st.button(
                "🔄 Buluttan Yenile",
                key="bp_btn_reload",
                use_container_width=True,
                disabled=(not sheets_ready),
                on_click=cb_reload_from_cloud,
            )
        with act_c4:
            st.download_button(
                "📥 CSV İndir",
                data=build_csv_bytes(res),
                file_name="nakit-akisi-plani.csv",
                mime="text/csv;charset=utf-8",
                key="bp_btn_csv",
                use_container_width=True,
            )
        with act_c5:
            st.button(
                "↺ Varsayılanlara Sıfırla",
                key="bp_btn_reset",
                use_container_width=True,
                on_click=cb_reset_defaults,
            )

    # ==================================================================
    # BÜTÇE AÇIĞI UYARI BANDI
    # ==================================================================
    if res["isDeficit"]:
        st.markdown(
            "<div class='bp-banner bp-banner-danger' role='alert'>"
            "🚨 <strong>Bütçe Açığı Uyarısı:</strong> Mevcut başlangıç sermayesi ve PPF getirisi, "
            "seçili sabit/tek seferlik giderler ile hedef tamponu karşılamaya yetmiyor. "
            "Giderleri azaltın, tamponu düşürün veya sermayeyi artırın."
            "</div>",
            unsafe_allow_html=True,
        )

    # ==================================================================
    # 4 ÖZET KPI KARTI
    # ==================================================================
    _render_kpi_cards(res, _to_float(state.get("inflation"), 0.0))

    # ==================================================================
    # TEMEL PARAMETRELER & DİNAMİK GİDERLER (2 FERAH SÜTUN)
    # ==================================================================
    col_params, col_expenses = st.columns([1.05, 1.0], gap="medium")

    with col_params:
        with st.container(key="budget_params_card"):
            st.markdown(
                "<div class='bp-card-head'>"
                "<div class='bp-card-title'>Temel Parametreler</div>"
                "<span class='bp-badge'>Canlı Çözücü</span>"
                "</div>",
                unsafe_allow_html=True,
            )

            p1, p2 = st.columns(2)
            with p1:
                k_cap = f"bp_capital_{rev}"
                st.number_input(
                    "Başlangıç Parası (TL)",
                    min_value=0.0,
                    step=500.0,
                    value=float(state["capital"]),
                    format="%.2f",
                    key=k_cap,
                    on_change=cb_update_field,
                    args=("capital", k_cap, lambda v: max(0.0, _to_float(v, 0.0))),
                )
            with p2:
                k_mon = f"bp_months_{rev}"
                st.number_input(
                    "Plan Süresi (1-36 Ay)",
                    min_value=1,
                    max_value=36,
                    step=1,
                    value=int(state["months"]),
                    key=k_mon,
                    on_change=cb_update_field,
                    args=("months", k_mon, lambda v: max(1, min(36, int(round(_to_float(v, 1.0)))))),
                )

            p3, p4 = st.columns(2)
            with p3:
                k_gross = f"bp_gross_{rev}"
                st.number_input(
                    "Aylık Brüt PPF (%)",
                    min_value=0.0,
                    max_value=50.0,
                    step=0.05,
                    value=float(state["grossRate"]),
                    format="%.2f",
                    key=k_gross,
                    on_change=cb_update_field,
                    args=("grossRate", k_gross, lambda v: max(0.0, min(50.0, _to_float(v, 0.0)))),
                )
            with p4:
                k_tax = f"bp_tax_{rev}"
                st.number_input(
                    "Stopaj Oranı (%)",
                    min_value=0.0,
                    max_value=50.0,
                    step=0.5,
                    value=float(state["taxRate"]),
                    format="%.2f",
                    key=k_tax,
                    on_change=cb_update_field,
                    args=("taxRate", k_tax, lambda v: max(0.0, min(50.0, _to_float(v, 0.0)))),
                )

            p5, p6 = st.columns(2)
            with p5:
                k_buf = f"bp_buffer_{rev}"
                st.number_input(
                    "Hedef Tampon (TL)",
                    min_value=0.0,
                    step=250.0,
                    value=float(state["buffer"]),
                    format="%.2f",
                    key=k_buf,
                    on_change=cb_update_field,
                    args=("buffer", k_buf, lambda v: max(0.0, _to_float(v, 0.0))),
                )
            with p6:
                k_inf = f"bp_inflation_{rev}"
                st.number_input(
                    "Aylık Gider Artışı (%)",
                    min_value=0.0,
                    max_value=30.0,
                    step=0.25,
                    value=float(state["inflation"]),
                    format="%.2f",
                    key=k_inf,
                    on_change=cb_update_field,
                    args=("inflation", k_inf, lambda v: max(0.0, min(30.0, _to_float(v, 0.0)))),
                )

            k_inffree = f"bp_inflate_free_{rev}"
            st.checkbox(
                "Serbest harcamayı da enflasyon oranında artır (reel sabit alım gücü)",
                value=bool(state["inflateFree"]),
                key=k_inffree,
                on_change=cb_update_field,
                args=("inflateFree", k_inffree, bool),
            )

            st.markdown(
                "<div class='bp-net-pill'>"
                "<span>Efektif Aylık Net PPF Getirisi:</span>"
                f"<strong>{html_lib.escape(fmt_percent(res['netRatePct']))}</strong>"
                "</div>",
                unsafe_allow_html=True,
            )

            st.markdown("<div class='bp-preset-label'>Hızlı Ön Ayarlar</div>", unsafe_allow_html=True)
            pr1, pr2 = st.columns(2)
            with pr1:
                st.button(
                    "Temkinli (%3,00 Net)",
                    key="bp_preset_temkinli",
                    use_container_width=True,
                    on_click=cb_apply_preset,
                    args=("temkinli",),
                )
            with pr2:
                st.button(
                    "İyimser (%3,25 Net)",
                    key="bp_preset_iyimser",
                    use_container_width=True,
                    on_click=cb_apply_preset,
                    args=("iyimser",),
                )

            pr3, pr4 = st.columns(2)
            with pr3:
                st.button(
                    "Stopajlı (%3,53 Brüt / %15 Stopaj)",
                    key="bp_preset_stopajli",
                    use_container_width=True,
                    on_click=cb_apply_preset,
                    args=("stopajli",),
                )
            with pr4:
                tampon_aktif = abs(_to_float(state.get("buffer"), 0.0) - 3000.0) < 1e-6
                st.button(
                    "✓ 3.000 TL Tampon (Aktif)" if tampon_aktif else "3.000 TL Tampon",
                    key="bp_preset_tampon",
                    use_container_width=True,
                    on_click=cb_apply_preset,
                    args=("tampon",),
                )

    with col_expenses:
        # ---- Aylık Sabit Giderler ----
        fixed_total = sum(max(0.0, _to_float(x.get("amount"), 0.0)) for x in state["fixedExpenses"])
        with st.container(key="budget_fixed_card"):
            st.markdown(
                "<div class='bp-card-head'>"
                "<div class='bp-card-title'>Aylık Sabit Giderler</div>"
                f"<span class='bp-badge'>{html_lib.escape(fmt_currency(fixed_total))}/ay</span>"
                "</div>",
                unsafe_allow_html=True,
            )

            if not state["fixedExpenses"]:
                st.markdown(
                    "<div class='arsiv-caption'>Henüz sabit gider eklenmemiş.</div>",
                    unsafe_allow_html=True,
                )
            else:
                for item in state["fixedExpenses"]:
                    iid = item["id"]
                    c_name, c_amt, c_del = st.columns([2.2, 1.25, 0.45])
                    with c_name:
                        k_fn = f"bp_fx_name_{iid}_{rev}"
                        st.text_input(
                            "Gider adı",
                            value=str(item.get("name", "")),
                            placeholder="Gider adı",
                            label_visibility="collapsed",
                            key=k_fn,
                            on_change=cb_update_fixed,
                            args=(iid, "name", k_fn),
                        )
                    with c_amt:
                        k_fa = f"bp_fx_amt_{iid}_{rev}"
                        st.number_input(
                            "Tutar (TL)",
                            min_value=0.0,
                            step=10.0,
                            value=float(item.get("amount", 0.0)),
                            format="%.2f",
                            label_visibility="collapsed",
                            key=k_fa,
                            on_change=cb_update_fixed,
                            args=(iid, "amount", k_fa),
                        )
                    with c_del:
                        st.button(
                            "✕",
                            key=f"bp_fx_del_{iid}_{rev}",
                            help="Sabit gideri sil",
                            use_container_width=True,
                            on_click=cb_del_fixed,
                            args=(iid,),
                        )

            st.button(
                "+ Sabit Gider Ekle",
                key="bp_btn_add_fixed",
                use_container_width=True,
                on_click=cb_add_fixed,
            )

        # ---- Tek Seferlik Giderler ----
        N = res["N"]
        ot_total = sum(
            max(0.0, _to_float(x.get("amount"), 0.0))
            for x in state["oneTimeExpenses"]
            if 1 <= int(round(_to_float(x.get("month"), 1))) <= N
        )
        with st.container(key="budget_onetime_card"):
            st.markdown(
                "<div class='bp-card-head'>"
                "<div class='bp-card-title'>Tek Seferlik Giderler</div>"
                f"<span class='bp-badge'>{html_lib.escape(fmt_currency(ot_total))}</span>"
                "</div>",
                unsafe_allow_html=True,
            )

            if not state["oneTimeExpenses"]:
                st.markdown(
                    "<div class='arsiv-caption'>Henüz tek seferlik gider eklenmemiş.</div>",
                    unsafe_allow_html=True,
                )
            else:
                for item in state["oneTimeExpenses"]:
                    iid = item["id"]
                    cur_month = max(1, min(36, int(round(_to_float(item.get("month"), 1)))))
                    month_options = list(range(1, N + 1))
                    if cur_month not in month_options:
                        month_options.append(cur_month)

                    c_m, c_n, c_a, c_d = st.columns([1.25, 1.75, 1.15, 0.45])
                    with c_m:
                        k_om = f"bp_ot_mon_{iid}_{rev}"
                        st.selectbox(
                            "Ay",
                            options=month_options,
                            index=month_options.index(cur_month),
                            format_func=lambda m, n_max=N: (
                                f"{m}. {get_month_label(m)}"
                                if m <= n_max
                                else f"{m}. {get_month_label(m)} (Dışı)"
                            ),
                            label_visibility="collapsed",
                            key=k_om,
                            on_change=cb_update_ot,
                            args=(iid, "month", k_om),
                        )
                    with c_n:
                        k_on = f"bp_ot_name_{iid}_{rev}"
                        st.text_input(
                            "Açıklama",
                            value=str(item.get("name", "")),
                            placeholder="Açıklama",
                            label_visibility="collapsed",
                            key=k_on,
                            on_change=cb_update_ot,
                            args=(iid, "name", k_on),
                        )
                    with c_a:
                        k_oa = f"bp_ot_amt_{iid}_{rev}"
                        st.number_input(
                            "Tutar (TL)",
                            min_value=0.0,
                            step=50.0,
                            value=float(item.get("amount", 0.0)),
                            format="%.2f",
                            label_visibility="collapsed",
                            key=k_oa,
                            on_change=cb_update_ot,
                            args=(iid, "amount", k_oa),
                        )
                    with c_d:
                        st.button(
                            "✕",
                            key=f"bp_ot_del_{iid}_{rev}",
                            help="Tek seferlik gideri sil",
                            use_container_width=True,
                            on_click=cb_del_ot,
                            args=(iid,),
                        )

            st.button(
                "+ Tek Seferlik Gider Ekle",
                key="bp_btn_add_ot",
                use_container_width=True,
                on_click=cb_add_ot,
            )

    # ==================================================================
    # SENARYO KARŞILAŞTIRMA PANELİ
    # ==================================================================
    low_cfg = {**state, "grossRate": state["compareLow"], "taxRate": 0.0}
    high_cfg = {**state, "grossRate": state["compareHigh"], "taxRate": 0.0}
    low_res = solve_budget_model(low_cfg)
    high_res = solve_budget_model(high_cfg)

    with st.container(key="budget_compare_card"):
        st.markdown(
            "<div class='bp-card-head'>"
            "<div class='bp-card-title'>Senaryo Karşılaştırma (Düşük vs Yüksek Net Getiri)</div>"
            "<span class='bp-badge bp-badge-emerald'>Mevcut Gider &amp; Tamponla</span>"
            "</div>",
            unsafe_allow_html=True,
        )

        sc1, sc2, sc3 = st.columns(3, gap="medium")

        with sc1:
            k_clow = f"bp_cmp_low_{rev}"
            st.number_input(
                "Düşük Net Getiri (%)",
                min_value=0.0,
                max_value=50.0,
                step=0.05,
                value=float(state["compareLow"]),
                format="%.2f",
                key=k_clow,
                on_change=cb_update_field,
                args=("compareLow", k_clow, lambda v: max(0.0, min(50.0, _to_float(v, 0.0)))),
            )
            diff_low = low_res["freeBase"] - res["freeBase"]
            st.markdown(
                "<div class='bp-scenario-box'>"
                f"<div class='bp-scenario-limit'>{html_lib.escape(fmt_currency(low_res['freeBase']))}</div>"
                f"<div class='bp-scenario-meta'>Toplam PPF: {html_lib.escape(fmt_currency(low_res['totals']['ppf']))}</div>"
                f"<div style='margin-top:6px;'>{_diff_badge_html(diff_low)}</div>"
                "</div>",
                unsafe_allow_html=True,
            )

        with sc2:
            st.markdown(
                "<div class='bp-scenario-box bp-scenario-active' style='height:100%;'>"
                "<div class='bp-scenario-head'>"
                "<span>Aktif Planın</span>"
                f"<span class='bp-badge'>{html_lib.escape(fmt_percent(res['netRatePct']))} Net</span>"
                "</div>"
                f"<div class='bp-scenario-limit'>{html_lib.escape(fmt_currency(res['freeBase']))}</div>"
                f"<div class='bp-scenario-meta'>Toplam PPF: {html_lib.escape(fmt_currency(res['totals']['ppf']))}</div>"
                "<div class='bp-scenario-meta' style='margin-top:6px;'>Seçili brüt oran &amp; stopaj sonucu</div>"
                "</div>",
                unsafe_allow_html=True,
            )

        with sc3:
            k_chigh = f"bp_cmp_high_{rev}"
            st.number_input(
                "Yüksek Net Getiri (%)",
                min_value=0.0,
                max_value=50.0,
                step=0.05,
                value=float(state["compareHigh"]),
                format="%.2f",
                key=k_chigh,
                on_change=cb_update_field,
                args=("compareHigh", k_chigh, lambda v: max(0.0, min(50.0, _to_float(v, 0.0)))),
            )
            diff_high = high_res["freeBase"] - res["freeBase"]
            st.markdown(
                "<div class='bp-scenario-box'>"
                f"<div class='bp-scenario-limit'>{html_lib.escape(fmt_currency(high_res['freeBase']))}</div>"
                f"<div class='bp-scenario-meta'>Toplam PPF: {html_lib.escape(fmt_currency(high_res['totals']['ppf']))}</div>"
                f"<div style='margin-top:6px;'>{_diff_badge_html(diff_high)}</div>"
                "</div>",
                unsafe_allow_html=True,
            )

    # ==================================================================
    # ÇİFT EKSENLİ İNTERAKTİF KOYU LİLA SVG GRAFİK
    # ==================================================================
    with st.container(key="budget_chart_card"):
        st.markdown(
            "<div class='bp-card-head'>"
            "<div class='bp-card-title'>Bakiye Erimesi ve Aylık PPF Getiri Katkısı</div>"
            "<span class='bp-badge'>Çift Eksenli İnteraktif Grafik</span>"
            "</div>",
            unsafe_allow_html=True,
        )
        components.html(build_svg_chart_html(res), height=355, scrolling=False)

    # ==================================================================
    # 8 SÜTUNLU AY AY DETAYLI NAKİT AKIŞI TABLOSU
    # ==================================================================
    with st.container(key="budget_table_card"):
        _render_cashflow_table(res)
