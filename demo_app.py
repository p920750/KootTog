"""KootTog Live Consumer Application (demo_app.py).

Demonstrates zero-restart dynamic feature flag consumption from '.env.koottog'.
Runs on port 5000 alongside KootTog (port 8080) and Flagsmith (port 8000).
"""

import html
import os
from pathlib import Path
from typing import Any, Dict

from dotenv import dotenv_values
from fastapi import FastAPI
from fastapi.responses import HTMLResponse

app = FastAPI(
    title="KootStore Live Flag Consumer",
    description="Live consumer demonstrating dynamic hot-reloading of .env.koottog without server restarts.",
    version="1.0.0",
)

# Default location of .env.koottog (project root), can be overridden via env var
DEFAULT_ENV_PATH = str(Path(__file__).resolve().parent / ".env.koottog")


def get_current_flags() -> Dict[str, str]:
    """Dynamically read and parse the latest flags from .env.koottog on every request."""
    env_file = os.getenv("KOOTTOG_ENV_PATH", DEFAULT_ENV_PATH)
    if not os.path.exists(env_file):
        return {}

    # dotenv_values parses the file fresh on every call
    raw_dict = dotenv_values(env_file)
    return {
        str(k): str(v)
        for k, v in raw_dict.items()
        if k and str(k).startswith("FLAG_") and v is not None
    }


def resolve_theme(flags: Dict[str, str]) -> Dict[str, str]:
    """Determine dynamic UI theme colors based on checkout or theme flags."""
    theme_val = "blue"
    for k, v in flags.items():
        if "THEME" in k or "COLOR" in k:
            theme_val = v.lower().strip().strip('"').strip("'")
            break

    color_schemes = {
        "blue": {
            "btn": "bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white shadow-lg shadow-blue-500/25",
            "banner": "bg-blue-950/20 border-blue-500/30 text-blue-300",
            "badge": "bg-blue-500/10 text-blue-400 border-blue-500/30",
            "border": "border-blue-500/40",
            "name": "Blue Ocean",
        },
        "green": {
            "btn": "bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white shadow-lg shadow-emerald-500/25",
            "banner": "bg-emerald-950/20 border-emerald-500/30 text-emerald-300",
            "badge": "bg-emerald-500/10 text-emerald-400 border-emerald-500/30",
            "border": "border-emerald-500/40",
            "name": "Emerald Growth",
        },
        "emerald": {
            "btn": "bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white shadow-lg shadow-emerald-500/25",
            "banner": "bg-emerald-950/20 border-emerald-500/30 text-emerald-300",
            "badge": "bg-emerald-500/10 text-emerald-400 border-emerald-500/30",
            "border": "border-emerald-500/40",
            "name": "Emerald Growth",
        },
        "purple": {
            "btn": "bg-gradient-to-r from-purple-600 to-violet-600 hover:from-purple-500 hover:to-violet-500 text-white shadow-lg shadow-purple-500/25",
            "banner": "bg-purple-950/20 border-purple-500/30 text-purple-300",
            "badge": "bg-purple-500/10 text-purple-400 border-purple-500/30",
            "border": "border-purple-500/40",
            "name": "Royal Purple",
        },
        "yellow": {
            "btn": "bg-gradient-to-r from-amber-500 to-yellow-500 hover:from-amber-400 hover:to-yellow-400 text-black shadow-lg shadow-amber-500/25",
            "banner": "bg-amber-950/20 border-amber-500/30 text-amber-300",
            "badge": "bg-amber-500/10 text-amber-400 border-amber-500/30",
            "border": "border-amber-500/40",
            "name": "Cyber Amber",
        },
        "amber": {
            "btn": "bg-gradient-to-r from-amber-500 to-yellow-500 hover:from-amber-400 hover:to-yellow-400 text-black shadow-lg shadow-amber-500/25",
            "banner": "bg-amber-950/20 border-amber-500/30 text-amber-300",
            "badge": "bg-amber-500/10 text-amber-400 border-amber-500/30",
            "border": "border-amber-500/40",
            "name": "Cyber Amber",
        },
        "rose": {
            "btn": "bg-gradient-to-r from-rose-600 to-pink-600 hover:from-rose-500 hover:to-pink-500 text-white shadow-lg shadow-rose-500/25",
            "banner": "bg-rose-950/20 border-rose-500/30 text-rose-300",
            "badge": "bg-rose-500/10 text-rose-400 border-rose-500/30",
            "border": "border-rose-500/40",
            "name": "Rose Red",
        },
        "red": {
            "btn": "bg-gradient-to-r from-rose-600 to-pink-600 hover:from-rose-500 hover:to-pink-500 text-white shadow-lg shadow-rose-500/25",
            "banner": "bg-rose-950/20 border-rose-500/30 text-rose-300",
            "badge": "bg-rose-500/10 text-rose-400 border-rose-500/30",
            "border": "border-rose-500/40",
            "name": "Rose Red",
        },
    }

    for key, scheme in color_schemes.items():
        if key in theme_val:
            return scheme

    return color_schemes["blue"]


def calculate_dynamic_pricing(flags: Dict[str, str], theme_scheme: Dict[str, str]) -> Dict[str, Any]:
    """Calculate dynamic product pricing formula driven by active feature flags."""
    # Dynamically read base price from SQLite flag, fallback to 50.00
    raw_base = flags.get("FLAG_PRODUCT_BASE_PRICE", "50.00").strip().strip('"').strip("'")
    try:
        base_price = float(raw_base)
    except ValueError:
        base_price = 50.00

    theme_name = theme_scheme.get("name", "Blue Ocean").lower()
    discount_pct = 0
    tier_label = "Standard Control"

    if "purple" in theme_name:
        discount_pct = 20
        tier_label = "VIP Promo Tier"
    elif "amber" in theme_name or "yellow" in theme_name:
        discount_pct = 15
        tier_label = "Cyber Special Tier"
    elif "emerald" in theme_name or "green" in theme_name:
        discount_pct = 10
        tier_label = "Growth Promo Tier"
    elif "rose" in theme_name or "red" in theme_name:
        discount_pct = 25
        tier_label = "Flash Sale Tier"
    else:
        discount_pct = 0
        tier_label = "Standard Baseline"

    # Check if a custom discount flag exists (e.g. FLAG_DISCOUNT_PERCENT, FLAG_PROMO_DISCOUNT)
    for k, v in flags.items():
        if "DISCOUNT" in k or "PROMO" in k:
            try:
                custom_d = float(v.strip().strip('"').strip("'"))
                discount_pct = custom_d
                tier_label = f"Promo Flag ({k})"
                break
            except ValueError:
                pass

    discount_amount = base_price * (discount_pct / 100.0)

    has_free_shipping = False
    shipping_val = "active"
    for k, v in flags.items():
        if "SHIPPING" in k:
            clean_v = v.strip().strip('"').strip("'").lower()
            if clean_v not in ["false", "0", "off", ""]:
                has_free_shipping = True
                shipping_val = v.strip().strip('"').strip("'")
                break

    shipping_fee = 0.00 if has_free_shipping else 9.99
    final_price = max(0.0, base_price - discount_amount + shipping_fee)

    return {
        "base_price": base_price,
        "discount_pct": discount_pct,
        "discount_amount": discount_amount,
        "tier_label": tier_label,
        "has_free_shipping": has_free_shipping,
        "shipping_val": shipping_val,
        "shipping_fee": shipping_fee,
        "final_price": final_price,
    }


@app.get("/api/flags")
async def get_flags_json():
    """Return currently loaded environment flags as JSON."""
    return {"flags": get_current_flags()}


@app.get("/", response_class=HTMLResponse)
async def serve_demo():
    """Dynamically render demo UI reflecting live flag state."""
    flags = get_current_flags()
    theme = resolve_theme(flags)
    pricing = calculate_dynamic_pricing(flags, theme)

    # Detect boolean and experimental features
    has_beta_feature = False
    beta_reasons = []

    has_search_v2 = False
    search_v2_val = ""

    has_shipping_promo = False
    shipping_val = ""

    for k, v in flags.items():
        clean_v = v.strip().strip('"').strip("'").lower()
        if clean_v in ["true", "1", "yes", "on"]:
            has_beta_feature = True
            beta_reasons.append(f"{k} is enabled")

        if "SEARCH_V2" in k and clean_v not in ["false", "0", "off", ""]:
            has_search_v2 = True
            search_v2_val = v.strip().strip('"').strip("'")
            has_beta_feature = True
            beta_reasons.append(f"{k}='{search_v2_val}'")

        if "SHIPPING" in k and clean_v not in ["false", "0", "off", ""]:
            has_shipping_promo = True
            shipping_val = v.strip().strip('"').strip("'")
            has_beta_feature = True
            beta_reasons.append(f"{k}='{shipping_val}'")

    # Build flags table rows
    flags_rows_html = ""
    if flags:
        for k, v in sorted(flags.items()):
            clean_v = v.strip().strip('"').strip("'")
            is_truthy = clean_v.lower() in ["true", "1", "yes", "on"] or (
                clean_v.lower() not in ["false", "0", "off", ""] and len(clean_v) > 0
            )

            status_pill = (
                '<span class="bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 text-[11px] font-mono font-semibold px-2 py-0.5 rounded-full inline-flex items-center gap-1"><span class="w-1.5 h-1.5 rounded-full bg-emerald-400"></span>ACTIVE</span>'
                if is_truthy
                else '<span class="bg-zinc-800 text-zinc-400 border border-zinc-700/60 text-[11px] font-mono font-medium px-2 py-0.5 rounded-full inline-flex items-center gap-1"><span class="w-1.5 h-1.5 rounded-full bg-zinc-500"></span>INACTIVE</span>'
            )

            flags_rows_html += f"""
            <tr class="hover:bg-zinc-800/30 transition-colors">
              <td class="py-2.5 px-3 font-mono font-bold text-xs text-zinc-200">{html.escape(k)}</td>
              <td class="py-2.5 px-3 font-mono text-xs text-violet-300 font-semibold">{html.escape(v)}</td>
              <td class="py-2.5 px-3">{status_pill}</td>
            </tr>
            """
    else:
        flags_rows_html = """
        <tr>
          <td colspan="3" class="py-8 text-center text-zinc-500 font-medium text-xs">
            No <code>FLAG_*</code> variables found in <code>.env.koottog</code> yet.<br>
            Use KootTog at <a href="http://localhost:8080" target="_blank" class="text-violet-400 underline font-semibold">http://localhost:8080</a> to sync or create flags!
          </td>
        </tr>
        """

    # Beta banner HTML
    beta_banner_html = ""
    if has_beta_feature:
        reasons_text = ", ".join(beta_reasons)
        beta_banner_html = f"""
        <div class="mb-6 bg-violet-950/20 border border-violet-500/30 rounded-2xl shadow-xl shadow-black/40 p-4 flex items-center justify-between flex-wrap gap-3 backdrop-blur-sm">
          <div class="flex items-center gap-3">
            <span class="text-2xl">🚀</span>
            <div>
              <span class="bg-violet-500/10 text-violet-300 border border-violet-500/30 text-[10px] font-mono font-semibold px-2 py-0.5 rounded-full uppercase tracking-wider">Beta Feature Active</span>
              <p class="text-xs text-zinc-300 font-medium mt-1">Live experiment enabled by flag: <span class="font-mono text-violet-300 bg-zinc-950/60 px-1.5 py-0.5 rounded border border-violet-500/20">{html.escape(reasons_text)}</span></p>
            </div>
          </div>
          <span class="text-xs font-mono text-zinc-400 bg-zinc-900 border border-zinc-800 px-2.5 py-1 rounded-lg">Zero-Restart Hot Reload</span>
        </div>
        """

    # Search V2 widget HTML
    search_widget_html = ""
    if has_search_v2:
        search_widget_html = f"""
        <div class="mb-5 sm:mb-6 p-3.5 sm:p-4 rounded-2xl border border-zinc-800/80 bg-zinc-900/90 shadow-xl shadow-black/40 backdrop-blur-sm">
          <div class="flex items-center justify-between mb-2.5 flex-wrap gap-2">
            <div class="flex items-center gap-2">
              <span class="text-xs sm:text-sm font-bold text-zinc-200 uppercase tracking-wide">⚡ Instant AI Search V2</span>
              <span class="bg-emerald-500/10 text-emerald-400 text-[10px] font-mono font-medium px-2 py-0.5 rounded-full border border-emerald-500/30">Active ({html.escape(search_v2_val)})</span>
            </div>
            <span class="text-[11px] text-zinc-500 font-mono">FLAG_SEARCH_V2</span>
          </div>
          <div class="flex flex-col sm:flex-row gap-2">
            <input type="text" id="demoSearchInput" onkeydown="if(event.key==='Enter') simulateSearch()" placeholder="Search catalog with semantic vector matching…" class="w-full bg-zinc-950 border border-zinc-800 rounded-xl px-3.5 sm:px-4 py-2 text-xs sm:text-sm text-zinc-100 placeholder-zinc-600 focus:outline-none focus:border-violet-500">
            <button onclick="simulateSearch()" class="w-full sm:w-auto bg-gradient-to-r from-violet-600 to-indigo-600 text-white px-5 py-2 font-semibold text-xs rounded-xl shadow-md shadow-violet-600/20 hover:from-violet-500 hover:to-indigo-500 transition-all cursor-pointer whitespace-nowrap justify-center flex items-center">Search</button>
          </div>
          <div id="searchToast" class="hidden mt-2.5 p-2.5 rounded-xl bg-violet-500/10 border border-violet-500/30 text-violet-300 text-xs font-medium flex items-center justify-between flex-wrap gap-2">
            <span id="searchResultText">⚡ Found 3 matching products using Instant AI Search.</span>
            <span class="font-mono text-[10px] bg-violet-950/60 px-2 py-0.5 rounded border border-violet-500/30 text-violet-300">0.2ms</span>
          </div>
        </div>
        """

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>KootStore — Live Flag Preview</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
  <script>
    tailwind.config = {{
      theme: {{
        extend: {{
          fontFamily: {{
            sans: ['Inter', 'system-ui', 'sans-serif'],
            mono: ['JetBrains Mono', 'monospace']
          }}
        }}
      }}
    }}
  </script>
</head>
<body class="bg-zinc-950 text-zinc-100 min-h-screen font-sans selection:bg-violet-500/30 selection:text-violet-200 antialiased">

  <!-- Top Bar -->
  <header class="bg-zinc-900/80 backdrop-blur-md border-b border-zinc-800/80 sticky top-0 z-50">
    <div class="max-w-5xl mx-auto px-4 sm:px-6 py-2.5 sm:py-3 flex items-center justify-between flex-wrap gap-2">
      <div class="flex items-center gap-2.5 sm:gap-3">
        <span class="bg-gradient-to-r from-violet-600 to-indigo-600 text-white font-bold text-xs px-2.5 py-1 rounded-lg shadow-sm shadow-violet-500/30 uppercase tracking-wider">KootStore</span>
        <div class="flex items-center gap-2">
          <span class="text-xs text-zinc-300 font-semibold hidden sm:inline">Live Flag Preview</span>
          <span class="text-[11px] font-mono text-zinc-500 hidden md:inline">Demo Consumer App</span>
        </div>
      </div>
      <div class="flex items-center gap-1.5 sm:gap-2 flex-wrap">
        <a href="/" class="px-3 sm:px-3.5 py-1.5 text-xs font-semibold rounded-xl bg-violet-600/15 text-violet-300 border border-violet-500/30 shadow-sm shadow-violet-500/10 hover:bg-violet-600/25 transition-all">
          Open Control Plane ↗
        </a>
        <button onclick="window.location.reload()" class="px-3 sm:px-3.5 py-1.5 text-xs font-medium rounded-xl bg-zinc-800/80 border border-zinc-700/60 text-zinc-300 hover:bg-zinc-700/80 transition-all">
          ↻ Refresh Flag State
        </button>
      </div>
    </div>
  </header>

  <!-- Main Container -->
  <main class="max-w-5xl mx-auto px-3 sm:px-6 py-5 sm:py-8">

    <!-- Instructions Banner -->
    <div class="bg-zinc-900/90 border border-zinc-800/80 rounded-2xl shadow-xl shadow-black/40 p-4 sm:p-5 mb-5 sm:mb-6 backdrop-blur-sm">
      <div class="flex items-start justify-between flex-wrap gap-3">
        <div>
          <h1 class="text-lg sm:text-xl font-black text-white tracking-tight">Live Feature Flag Adaptation Showcase</h1>
          <p class="text-xs text-zinc-400 font-medium mt-1">
            This app reloads <code class="font-mono bg-zinc-950 px-1.5 py-0.5 rounded border border-zinc-800 text-violet-300">.env.koottog</code> dynamically on <strong>every HTTP request</strong>.
            Toggle flags in <a href="/" class="text-violet-400 font-semibold underline">KootTog</a>, hit Refresh here, and observe instant UI changes with <strong>zero server restarts</strong>.
          </p>
        </div>
        <div class="text-left sm:text-right">
          <span class="text-[10px] font-semibold text-zinc-500 block uppercase tracking-wider">Active Color Palette</span>
          <span class="inline-block text-xs font-mono font-bold px-2.5 py-0.5 border rounded-full {theme['badge']} mt-1">{theme['name']}</span>
        </div>
      </div>
    </div>

    {beta_banner_html}
    {search_widget_html}

    <div class="grid grid-cols-1 lg:grid-cols-12 gap-4 sm:gap-6">

      <!-- Left Column: Dynamic Storefront UI Component (7 cols) -->
      <div class="lg:col-span-7 bg-zinc-900/90 border border-zinc-800/80 rounded-2xl shadow-xl shadow-black/40 overflow-hidden backdrop-blur-sm">
        <div class="px-4 sm:px-6 py-3.5 sm:py-4 border-b border-zinc-800/80 flex items-center justify-between">
          <span class="text-xs sm:text-sm font-bold text-zinc-200 uppercase tracking-wider">A/B Storefront Component</span>
          <span class="text-[11px] sm:text-xs font-mono bg-zinc-800 border border-zinc-700 text-zinc-400 px-2 py-0.5 rounded-full font-medium">Reactive UI</span>
        </div>
        <div class="p-4 sm:p-6">

          <!-- Product Card -->
          <div class="rounded-xl border border-zinc-800 p-3.5 sm:p-4 bg-zinc-950/60 mb-4">
            <div class="flex justify-between items-start flex-wrap gap-2">
              <div>
                <span class="text-[10px] font-mono font-semibold uppercase text-violet-400 tracking-wider">Dynamic Flag-Driven Pricing</span>
                <h2 class="text-base sm:text-lg font-black text-white mt-0.5">KootTog Flag Engine Pro</h2>
                <p class="text-xs text-zinc-400 mt-1">Real-time formula calculation: <code class="text-zinc-300 font-mono">Base - Theme Discount + Shipping</code></p>
              </div>
              <div class="text-right">
                <span class="text-xl sm:text-2xl font-mono font-black text-emerald-400">${pricing['final_price']:.2f}</span>
                {f'<span class="block line-through text-xs text-zinc-500 font-mono">${pricing["base_price"]:.2f}</span>' if pricing["discount_pct"] > 0 else ''}
              </div>
            </div>

            <!-- Dynamic Pricing Formula Breakdown -->
            <div class="mt-3 pt-3 border-t border-zinc-800/80 grid grid-cols-1 sm:grid-cols-3 gap-2 text-center text-xs">
              <div class="p-2 rounded-lg bg-zinc-900 border border-zinc-800">
                <span class="text-[10px] text-zinc-500 block uppercase tracking-wider">Base Price</span>
                <span class="font-mono font-bold text-zinc-200 text-xs">${pricing['base_price']:.2f}</span>
              </div>
              <div class="p-2 rounded-lg bg-zinc-900 border border-zinc-800">
                <span class="text-[10px] text-zinc-500 block uppercase tracking-wider">Theme Discount</span>
                <span class="font-mono font-bold text-xs {'text-emerald-400' if pricing['discount_pct'] > 0 else 'text-zinc-500'}">
                  -{pricing['discount_pct']}% (-${pricing['discount_amount']:.2f})
                </span>
              </div>
              <div class="p-2 rounded-lg bg-zinc-900 border border-zinc-800">
                <span class="text-[10px] text-zinc-500 block uppercase tracking-wider">Shipping</span>
                <span class="font-mono font-bold text-xs {'text-emerald-400' if pricing['has_free_shipping'] else 'text-amber-400'}">
                  {'$0.00 (Free)' if pricing['has_free_shipping'] else f'+${pricing["shipping_fee"]:.2f}'}
                </span>
              </div>
            </div>
          </div>

          <!-- Themed Call to Action -->
          <div class="p-3.5 sm:p-4 rounded-xl border {theme['banner']} mb-4">
            <div class="flex justify-between items-center mb-2.5">
              <span class="text-xs font-semibold uppercase tracking-wide">Themed Checkout Trigger</span>
              <span class="text-[10px] font-mono font-bold bg-zinc-950/60 px-2 py-0.5 rounded border border-zinc-700/60">FLAG_CHECKOUT_THEME</span>
            </div>
            <p class="text-xs mb-3 text-zinc-300 font-medium">Button theme and discount tier dynamically adapt to the active experiment winner.</p>
            <button onclick="simulateOrder()" class="w-full font-semibold py-2.5 sm:py-3 px-4 rounded-xl text-xs sm:text-sm uppercase tracking-wider active:scale-[0.98] transition-all cursor-pointer {theme['btn']}">
              Complete Order (${pricing['final_price']:.2f}) with {theme['name']} Theme →
            </button>
            <div id="orderToast" class="hidden mt-3 p-3 rounded-xl bg-emerald-500/20 border border-emerald-500/40 text-emerald-300 text-xs font-semibold flex items-center justify-between flex-wrap gap-2">
              <span>🎉 Order Simulated! Total: ${pricing['final_price']:.2f} (Base $50 - {pricing['discount_pct']}% + ${pricing['shipping_fee']:.2f} shipping) in 0.4ms.</span>
              <span class="font-mono text-[10px] bg-emerald-950/60 px-2 py-0.5 rounded border border-emerald-500/30">0.4ms</span>
            </div>
          </div>

          <div class="text-[11px] text-zinc-500 font-medium">
            💡 <strong>Interactive Flow:</strong> In KootTog, open the <a href="/simulator" class="text-violet-400 underline font-semibold">A/B Simulator</a>, run a simulation on <code class="font-mono text-zinc-300">checkout_theme</code>, click <strong>"Ship Winner"</strong>, then refresh this page to see the new theme applied instantly!
          </div>

        </div>
      </div>

      <!-- Right Column: Loaded Environment Flags Table (5 cols) -->
      <div class="lg:col-span-5 bg-zinc-900/90 border border-zinc-800/80 rounded-2xl shadow-xl shadow-black/40 overflow-hidden backdrop-blur-sm">
        <div class="px-4 sm:px-6 py-3.5 sm:py-4 border-b border-zinc-800/80 flex items-center justify-between">
          <span class="text-xs sm:text-sm font-bold text-zinc-200 uppercase tracking-wider">Loaded Environment Flags</span>
          <span class="text-[11px] sm:text-xs font-mono bg-zinc-800 border border-zinc-700 text-zinc-300 px-2 sm:px-2.5 py-0.5 rounded-full font-semibold">{len(flags)} Loaded</span>
        </div>
        <div class="p-3 sm:p-4">
          <div class="overflow-x-auto -webkit-overflow-scrolling-touch">
            <table class="w-full text-left">
              <thead>
                <tr class="border-b border-zinc-800 text-[10px] font-semibold uppercase tracking-wider text-zinc-400">
                  <th class="pb-2.5 px-2 sm:px-3 whitespace-nowrap">Flag Variable</th>
                  <th class="pb-2.5 px-2 sm:px-3 whitespace-nowrap">Value</th>
                  <th class="pb-2.5 px-2 sm:px-3 whitespace-nowrap">State</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-zinc-800/60">
                {flags_rows_html}
              </tbody>
            </table>
          </div>
          <div class="mt-4 pt-3 border-t border-zinc-800/80 flex justify-between items-center text-xs">
            <span class="text-zinc-500 text-[11px]">Reloaded on every request</span>
            <button onclick="window.location.reload()" class="font-semibold text-violet-400 hover:text-violet-300 text-xs transition-colors">
              ↻ Force Reload
            </button>
          </div>
        </div>
      </div>

    </div>

  </main>

  <script>
    function simulateOrder() {{
      const toast = document.getElementById('orderToast');
      if (!toast) return;
      toast.classList.remove('hidden');
      setTimeout(() => {{
        toast.classList.add('hidden');
      }}, 4000);
    }}

    function simulateSearch() {{
      const inp = document.getElementById('demoSearchInput');
      const toast = document.getElementById('searchToast');
      const resText = document.getElementById('searchResultText');
      if (!toast) return;
      const q = (inp && inp.value.trim()) ? inp.value.trim() : 'smart accessories';
      resText.textContent = `⚡ Instant vector search match for "${{q}}": 3 items ranked by relevance.`;
      toast.classList.remove('hidden');
      setTimeout(() => {{
        toast.classList.add('hidden');
      }}, 5000);
    }}
  </script>

</body>
</html>
"""
    return HTMLResponse(content=html_content)


if __name__ == "__main__":
    import uvicorn

    print("=" * 60)
    print("Starting KootStore Live Flag Consumer on http://127.0.0.1:5000")
    print("Point your browser to http://localhost:5000")
    print("=" * 60)
    uvicorn.run("demo_app:app", host="127.0.0.1", port=5000, reload=True)
