#!/usr/bin/env python3
"""Fitstack generator v2 — data-rich, AEO-optimized static pages."""
import csv, json, os, re, html

ROOT=os.path.dirname(os.path.abspath(__file__))
DATA=os.path.join(ROOT,"data","gym_software.json")
OUT=os.path.join(ROOT,"site")
BRAND="GymSoftwareHQ"; DOMAIN="gymsoftwarehq.com"
# Pinned: YEAR is part of every page URL. Reading the clock here would rename 60 pages
# on 1 January and turn the indexed URLs into 404s. Change it only together with redirects.
YEAR=2026
os.makedirs(OUT,exist_ok=True)

def esc(s): return html.escape(str(s)) if s is not None else ""
def slug(s): return re.sub(r"[^a-z0-9]+","-",s.lower()).strip("-")
D=json.load(open(DATA,encoding="utf-8"))
TOOLS=[t for t in D["tools"] if t.get("name")]
BY={t["slug"]:t for t in TOOLS}
SUB=D["sub_niches_for_best_for_pages"]

CSS=""":root{--bg:#0b1220;--card:#131c2e;--ink:#e8edf6;--muted:#9fb0c8;--accent:#3ba3ff;--good:#2ec26b;--warn:#ffb020;--line:#243247}
*{box-sizing:border-box}body{margin:0;font:16px/1.68 -apple-system,Segoe UI,Roboto,Arial,sans-serif;background:var(--bg);color:var(--ink)}
.wrap{max-width:820px;margin:0 auto;padding:26px 20px 80px}header.site{border-bottom:1px solid var(--line);background:#0a101c}
header.site .wrap{padding:14px 20px;display:flex;justify-content:space-between;align-items:center}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
h1{font-size:29px;line-height:1.25;margin:.2em 0 .3em}h2{font-size:21px;margin:1.7em 0 .5em;border-left:3px solid var(--accent);padding-left:10px}
h3{font-size:17px;margin:1.2em 0 .3em}.sub{color:var(--muted);font-size:18px;margin-bottom:8px}
p{margin:.7em 0}.disclosure{font-size:13px;color:var(--muted);background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px 12px;margin:14px 0}
table{width:100%;border-collapse:collapse;margin:16px 0;font-size:15px}th,td{border:1px solid var(--line);padding:9px 11px;text-align:left;vertical-align:top}
th{background:#0f1727;color:var(--accent)}tr:nth-child(even) td{background:#0e1524}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:15px 17px;margin:13px 0}
.badge{display:inline-block;font-size:12px;padding:2px 8px;border-radius:20px;border:1px solid var(--line);margin:2px 4px 2px 0;color:var(--muted)}

.cta{display:block;background:linear-gradient(90deg,#1b6fd6,#3ba3ff);color:#fff;font-weight:600;text-align:center;padding:12px;border-radius:10px;margin:10px 0}
.cta:hover{text-decoration:none;filter:brightness(1.08)}.complaint{color:#ffd7d7}.muted{color:var(--muted)}
ul{padding-left:20px}li{margin:4px 0}.method{font-size:14px;color:var(--muted);border-top:1px dashed var(--line);margin-top:26px;padding-top:12px}
.related{background:#0f1727;border:1px solid var(--line);border-radius:10px;padding:12px 16px;margin:18px 0}
footer{border-top:1px solid var(--line);margin-top:36px;color:var(--muted);font-size:13px}
.crumb{font-size:13px;color:var(--muted);margin:0 0 10px}[hidden]{display:none!important}
.kit label{display:block;font-size:14px;color:var(--muted)}.kit select,.kit input[type=file]{display:block;width:100%;margin-top:5px;background:var(--bg);color:var(--ink);border:1px solid var(--line);border-radius:6px;padding:10px;font-size:16px}
.kit small{display:block;min-height:1.6em;overflow-wrap:anywhere}.kit.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px 16px}.kit .check{align-self:center}
.kit button{background:#1b6fd6;color:#fff;border:0;border-radius:10px;padding:12px 18px;font:600 16px inherit;font-size:16px;font-weight:600;cursor:pointer;margin:12px 6px 0 0}.kit button.alt{background:none;border:1px solid var(--line);color:var(--accent)}
#k_drop{border-style:dashed}#k_drop.over{border-color:var(--accent)}#k_error{color:var(--warn)}.scroll{overflow-x:auto}.scroll td{overflow-wrap:anywhere;min-width:90px}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px}.stats div{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px}.stats b{display:block;font-size:26px}.stats span{color:var(--muted);font-size:13px}
@media(max-width:600px){header.site .wrap{flex-wrap:wrap;gap:6px 14px}main table{font-size:13px}main th,main td{padding:7px 6px;overflow-wrap:anywhere}}"""

DISC='<div class="disclosure">Disclosure: some links are affiliate links — if you sign up through them we may earn a commission at no cost to you. Rankings are based on features, real pricing, and aggregated owner feedback, never payout size.</div>'
def checked(t): return t.get("price_checked") or D["_meta"]["last_verified"]
def method(*ts):
    if ts and all(t.get("price_checked") for t in ts): when="Official pricing pages last checked on "+" and ".join(sorted({checked(t) for t in ts}))
    elif ts: when="Prices: "+"; ".join(f'{esc(t["name"])} '+("official pricing page checked "+checked(t) if t.get("price_checked") else "last reviewed "+checked(t)) for t in ts)
    else: when="Each tool's check date is on its pricing page"
    return f'<p class="method"><strong>How we research:</strong> {BRAND} compiles published pricing, feature sets, and recurring themes from public owner reviews and community discussions (Reddit, G2, Capterra). {when}. Pricing changes often, so confirm on the vendor site before buying.</p>'

def price(t):
    if t.get("price_min_month") is not None and t.get("price_max_month"):
        lo=t["price_min_month"]; p=(f"${lo}–${t['price_max_month']}/mo" if lo else f"free–${t['price_max_month']}/mo")
        return p+" (reported, not published)" if t.get("price_unpublished") else p
    return t.get("price_note","Quote-based")
def badge(t):
    # Only disclose a commercial relationship we actually have. A tool with an
    # affiliate *type* but no live affiliate_link is a program we have not joined
    # (or that is still pending approval) — badging it claims a relationship that
    # does not exist and invites the "rankings follow payouts" inference.
    if not t.get("affiliate_link"):
        return ""
    a=t.get("affiliate",{}).get("type")
    return '<span class="badge">affiliate link</span>' if a in ("recurring","bounty") else ""
def cta(t):
    aff=t.get("affiliate_link")
    if aff:
        return f'<a class="cta" href="{esc(aff)}" rel="sponsored nofollow">Check {esc(t["name"])} pricing &amp; book a free demo →</a>'
    web=t.get("website")
    if web:
        return f'<a class="cta" href="{esc(web)}" rel="nofollow" target="_blank">Visit {esc(t["name"])} &amp; check current pricing →</a>'
    return ''
def faq_ld(qas): return {"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in qas]}
def ld_tag(ld): return '<script type="application/ld+json">'+json.dumps(ld).replace("</","<\\/")+'</script>'
def shell(title,desc,body,ld=(),fn=None,head=""):
    """ld: list of JSON-LD objects. An FAQPage is also printed as visible text, because
    structured data must describe what a reader can see."""
    fn=fn or slug(title)+".html"; url=f"https://{DOMAIN}/"+("" if fn=="index.html" else fn)
    ld=[ld] if isinstance(ld,dict) else list(ld)
    faq="".join(f'<h3>{esc(q["name"])}</h3><p>{esc(q["acceptedAnswer"]["text"])}</p>' for x in ld if x["@type"]=="FAQPage" for q in x["mainEntity"])
    if faq: body+=f'<h2>Common questions</h2>{faq}'
    if fn!="index.html":
        body=f'<p class="crumb"><a href="index.html">Home</a> › {esc(title)}</p>'+body
        ld.append({"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[
            {"@type":"ListItem","position":1,"name":"Home","item":f"https://{DOMAIN}/"},{"@type":"ListItem","position":2,"name":title,"item":url}]})
    s="".join(ld_tag(x) for x in ld)+head
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><link rel="icon" href="data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCA2NCA2NCI+PHJlY3Qgd2lkdGg9IjY0IiBoZWlnaHQ9IjY0IiByeD0iMTUiIGZpbGw9IiMwZjE4MzAiLz48dGV4dCB4PSIzMiIgeT0iNDUiIGZvbnQtZmFtaWx5PSJEZWphVnUgU2FucyIgZm9udC1zaXplPSIzMyIgZm9udC13ZWlnaHQ9IjcwMCIgZmlsbD0iIzNiYTNmZiIgdGV4dC1hbmNob3I9Im1pZGRsZSI+SFE8L3RleHQ+PC9zdmc+"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{url}"><style>{CSS}</style>{s}</head><body>
<header class="site"><div class="wrap"><a href="index.html" style="font-weight:800;letter-spacing:2px;font-size:19px;color:#e8edf6;text-decoration:none">GYMSOFTWARE<span style="color:#3ba3ff">HQ</span></a><a href="finder.html" style="color:var(--accent);font-weight:600">&#128269; Find your software</a> <a href="real-cost-calculator.html" style="color:var(--accent);font-weight:600;margin-left:10px">&#128176; Real cost calculator</a> <a href="switch-kit.html" style="color:var(--accent);font-weight:600;margin-left:10px">Member CSV cleaner</a> <span class="muted">· {YEAR}</span></div></header>
<main class="wrap">{body}<footer>© {YEAR} {BRAND}. Independently run. Some links are affiliate links. · <a href="about.html">About</a> · <a href="contact.html">Contact</a> · <a href="affiliate-disclosure.html">Disclosure</a> · <a href="privacy-policy.html">Privacy</a></footer></main></body></html>'''

def cost_para(t):
    rn=t.get("real_spend_note")
    if t.get("price_min_month") is None and not rn: return f"{t['name']}: {price(t)}. Ask the vendor for an all-in quote."
    base=f"{t['name']} does not publish its prices; the figure we have seen reported is {price(t)}." if t.get("price_unpublished") else f"{t['name']}'s published pricing starts around {price(t)}."
    if rn and t.get("price_checked") and not t.get("price_unpublished"): return f"{t['name']}'s price range is {price(t)}. Before you budget: {rn}."
    if rn: base+=f" But the number that hits your bank account is usually higher: {rn}. Budget for that gap, not the sticker price."
    return base
def complaint_para(t):
    cs=t.get("common_complaints",[])
    if not cs: return f"{t['name']} has no common complaint listed here yet. That does not mean there are none, so ask current customers before you sign."
    return f"The recurring gripes owners raise about {t['name']}: " + ", ".join(cs) + ". Weigh these against your own priorities before committing to an annual contract."
def fit_line(t): return ", ".join(t.get("best_for",[])) or t.get("target_segment","—")

def cost_example(t):
    """Worked real-cost example (150 members, $100/mo fee) — same assumptions as
    real-cost-calculator.html, computed at build time so pricing/vs pages don't
    need to send the reader elsewhere just to see one concrete number."""
    lo=t.get("price_min_month"); hi=t.get("price_max_month")
    if t.get("example_150_text"): return f'<p><strong>Worked example</strong>: {esc(t["example_150_text"])}</p>'
    proc = 150*(100*0.029+0.30)  # = $480 — matches calculator's default inputs
    link = f'real-cost-calculator.html?t={esc(t["slug"])}'
    soft = price(t)
    if t.get("example_150"):  # member-tiered pricing: use the tier a 150-member gym lands in
        lo,hi=t["example_150"]; soft=f"${lo}/mo" if lo==hi else f"${lo}–${hi}/mo"
    total = f"${lo+proc:,.0f}/mo" if lo==hi and lo is not None else (f"${lo+proc:,.0f}–${hi+proc:,.0f}/mo" if lo is not None and hi else "")
    if lo is not None and hi:
        return (f'<p><strong>Worked example</strong> — a 150-member gym charging ~$100/mo per member would pay roughly '
                f'{esc(soft)} in software fees plus an estimated ~${proc:,.0f}/mo in typical card-processing (2.9% + $0.30/member, if using the built-in processor), '
                f'for a ballpark all-in total of <strong>{total}</strong>. '
                f'<a href="{link}">Plug in your own numbers on the real cost calculator →</a></p>')
    return (f'<p><strong>Worked example</strong> — {esc(t["name"])} is quote-based, so there is no published base to estimate from. '
            f'<a href="{link}">Use the real cost calculator</a> once you have a quote to see what card-processing typically adds on top.</p>')

# related best-for links for a tool
def related_for(t):
    links=[sn for sn in SUB if any(sn.split()[0].lower() in b.lower() for b in t.get("best_for",[]))][:3]
    if not links: return ""
    items="".join(f'<li><a href="{slug("Best gym software for "+sn+" ("+str(YEAR)+")")}.html">Best software for {esc(sn)}</a></li>' for sn in links)
    return f'<div class="related"><strong>Related guides:</strong><ul>{items}</ul></div>'

pages=[]
def add(title,desc,body,ld=(),fn=None): pages.append((title,shell(title,desc,body,ld,fn)))

# ---- VS ----
def vs(a,b,sn=None):
    ta,tb=BY[a],BY[b]; focus=f" for {sn}" if sn else ""
    title=f"{ta['name']} vs {tb['name']}{focus} ({YEAR})"
    desc=f"{ta['name']} vs {tb['name']}: real pricing, hidden costs, who each fits, and what owners complain about{focus}. Independent {YEAR} comparison."
    rows=[("Starting price",price(ta),price(tb)),("Real-world cost",ta.get("real_spend_note","—"),tb.get("real_spend_note","—")),
          ("Best for",fit_line(ta),fit_line(tb)),("Segment",ta.get("target_segment","—"),tb.get("target_segment","—"))]
    table="<table><tr><th>Criterion</th><th>%s</th><th>%s</th></tr>%s</table>"%(esc(ta['name']),esc(tb['name']),"".join(f"<tr><td>{esc(c)}</td><td>{esc(x)}</td><td>{esc(y)}</td></tr>" for c,x,y in rows))
    body=f'''<h1>{esc(title)}</h1><p class="sub">{esc(desc)}</p>{DISC}
<p>If you run {esc(sn or "a gym or studio")}, the choice between {esc(ta["name"])} and {esc(tb["name"])} usually comes down to price transparency and workflow fit. We put the two side by side on the factors that actually decide the monthly bill.</p>
{table}
<h2>Real cost, not sticker price</h2><p>{esc(cost_para(ta))}</p><p>{esc(cost_para(tb))}</p>{cost_example(ta)}{cost_example(tb)}
<h2>What owners actually complain about</h2><h3>{esc(ta["name"])}</h3><p class="complaint">{esc(complaint_para(ta))}</p><h3>{esc(tb["name"])}</h3><p class="complaint">{esc(complaint_para(tb))}</p>
<h2>Which should you choose{esc(focus)}?</h2>
<div class="card"><strong>Choose {esc(ta["name"])}</strong> {badge(ta)}<br>if you match: {esc(fit_line(ta))}. Starting {esc(price(ta))}.{cta(ta)}</div>
<div class="card"><strong>Choose {esc(tb["name"])}</strong> {badge(tb)}<br>if you match: {esc(fit_line(tb))}. Starting {esc(price(tb))}.{cta(tb)}</div>
{related_for(ta)}{method(ta,tb)}'''
    qas=[(f"Is {ta['name']} or {tb['name']} cheaper?",f"{ta['name']} starts at {price(ta)}; {tb['name']} at {price(tb)}. Real spend is often higher once payment processing and add-ons are included."),
         (f"Which is better for {sn or 'small gyms'}?",f"For {sn or 'small gyms'}: {ta['name']} suits {fit_line(ta)}; {tb['name']} suits {fit_line(tb)}."),
         (f"Do {ta['name']} and {tb['name']} lock you into a contract?",f"Check current terms on each vendor's site — annual contracts and setup fees are common in this category and are a frequent source of owner frustration.")]
    add(title,desc,body,faq_ld(qas))

# ---- BEST FOR ----
def best_for(sn):
    title=f"Best gym software for {sn} ({YEAR})"
    desc=f"The best gym/studio software for {sn} in {YEAR}, ranked by workflow fit, real pricing, and owner-reported issues. Independent comparison."
    picks=[t for t in TOOLS if any(sn.split()[0].lower() in b.lower() or sn.lower() in b.lower() for b in t.get("best_for",[]))]
    if len(picks)<3: picks=(picks+[t for t in TOOLS if t.get("role","").startswith("alternative") and t not in picks])[:4]
    rows="".join(f"<tr><td><strong>{esc(t['name'])}</strong> {badge(t)}</td><td>{esc(price(t))}</td><td>{esc(fit_line(t))}</td></tr>" for t in picks)
    cards="".join(f'<div class="card"><h3>{esc(t["name"])} {badge(t)}</h3><p class="muted">{esc(price(t))} · fits {esc(fit_line(t))}</p><p>{esc(complaint_para(t))}</p>{cta(t)}</div>' for t in picks)
    body=f'''<h1>{esc(title)}</h1><p class="sub">{esc(desc)}</p>{DISC}
<p>Running {esc(sn)} puts demands on scheduling, billing and member management that generic gym software often handles badly. We compared the platforms owners in this space actually use and ranked them on fit and real cost.</p>
<table><tr><th>Tool</th><th>Price</th><th>Best for</th></tr>{rows}</table>
<h2>Top picks for {esc(sn)}</h2>{cards}
<h2>How much should you budget?</h2><p>For {esc(sn)}, expect anywhere from around $20/mo for a lean solo tool to $400+/mo for a full class-based platform. The trap is the difference between the quoted base price and real spend — payment-processing markups, marketplace commissions and paid add-ons routinely push the true cost well above the headline figure.</p>
{method()}'''
    qas=[(f"What is the best software for {sn}?",f"For {sn}, the strongest fits are {', '.join(t['name'] for t in picks[:3])}, chosen on workflow fit and real pricing."),
         (f"How much does software for {sn} cost?","Roughly $20–$400+/month depending on size and features; watch for processing markups and add-ons on top of the base price."),
         (f"Is there free gym software for {sn}?","Some tools (e.g. WodGuru) are free below a small member count, then charge per member — viable for very small operations.")]
    add(title,desc,body,faq_ld(qas))

# ---- PRICING ----
def short_answer(t):
    src=t.get("price_source")
    if src:
        lead=f'{esc(t["name"])} does not publish its prices.' if t.get("price_unpublished") else f'{esc(t["name"])} pricing: {esc(price(t))}.'
        return f'{lead} {esc(t["price_note"])}. Checked on the <a href="{esc(src)}" rel="nofollow">official pricing page</a> on {t["price_checked"]}.'
    has=t.get("price_min_month") is not None and t.get("price_max_month")
    lead=f'Our record for {esc(t["name"])} is {esc(price(t))}.' if has or t.get("price_note") else f'{esc(t["name"])} has no price on record here, so ask the vendor for a quote.'
    return f'{lead} Last reviewed {checked(t)}. Confirm with the vendor before you budget.'
def pricing(t):
    title=f"{t['name']} pricing {YEAR} — real costs and fees"
    desc=f"{t['name']} pricing for {YEAR}: published tiers, the fees that inflate the real bill, who it fits, and cheaper alternatives."
    alts=[x for x in TOOLS if x["slug"]!=t["slug"] and x.get("role","").startswith("alternative")][:3]
    ar="".join(f"<tr><td>{esc(x['name'])}</td><td>{esc(price(x))}</td><td>{esc(fit_line(x))}</td></tr>" for x in alts)
    body=f'''<h1>{esc(title)}</h1><p class="sub">{esc(desc)}</p><p><strong>Short answer:</strong> {short_answer(t)}</p>{DISC}
<div class="card"><strong>Starting price:</strong> {esc(price(t))}<br><strong>Real-world cost:</strong> {esc(t.get("real_spend_note","varies by size and add-ons"))}<br><strong>Best for:</strong> {esc(fit_line(t))}</div>
<h2>What you'll actually pay</h2><p>{esc(cost_para(t))}</p>{cost_example(t)}
<h2>What owners complain about</h2><p class="complaint">{esc(complaint_para(t))}</p>
<h2>Cheaper alternatives to {esc(t['name'])}</h2><table><tr><th>Alternative</th><th>Price</th><th>Best for</th></tr>{ar}</table>
{cta(t)}<p>Leaving or joining {esc(t["name"])}? Our free <a href="switch-kit.html">member CSV cleaner</a> checks your exported member list for duplicates, bad emails and mixed dates, inside your browser.</p><p>Staying put? See <a href="who-to-call-first.html">which members to call first</a>, with a free call list made from your own exports.</p>{related_for(t)}{method(t)}'''
    qas=[(f"How much does {t['name']} cost?",f"{t['name']} starts at {price(t)}. {t.get('real_spend_note','')}".strip()),
         (f"Does {t['name']} have hidden fees?","Common extras in this category include payment-processing markups, setup/onboarding fees and paid add-ons — always ask for an all-in quote."),
         (f"What are the best {t['name']} alternatives?",f"Worth comparing: {', '.join(x['name'] for x in alts)}.")]
    add(title,desc,body,faq_ld(qas))

for a,b,sn in [("mindbody","pushpress","CrossFit boxes"),("mindbody","zen-planner",None),("pushpress","wodify","CrossFit boxes"),
               ("zen-planner","gymdesk","martial arts gyms"),("mindbody","glofox","boutique studios"),("glofox","mariana-tek","boutique studios"),
               ("mindbody","clubready","multi-location gyms"),("zen-planner","kicksite","martial arts gyms"),("wodify","wodguru","CrossFit boxes"),("teamup","gymcatch","small class studios")]:
    if a in BY and b in BY: vs(a,b,sn)
for sn in SUB: best_for(sn)
for t in TOOLS: pricing(t)

# index + privacy + disclosure pages
links="".join(f'<li><a href="{slug(tt)}.html">{esc(tt)}</a></li>' for tt,_ in pages)
TRENDING=[("mindbody-vs-zen-planner-2026.html","Mindbody vs Zen Planner"),
          ("trainerize-abc-trainerize-pricing-2026-real-costs-and-fees.html","Trainerize pricing"),
          ("gymdesk-pricing-2026-real-costs-and-fees.html","Gymdesk pricing"),
          ("best-gym-software-for-martial-arts-bjj-gym-2026.html","Best software for martial arts / BJJ gyms"),
          ("best-gym-software-for-crossfit-box-2026.html","Best software for CrossFit boxes"),
          ("mindbody-vs-glofox-abc-fitness-for-boutique-studios-2026.html","Mindbody vs Glofox"),
          ("best-gym-software-for-bootcamp-group-training-2026.html","Best software for bootcamp / group training")]
trending_html="".join(f'<li><a href="{href}">{esc(label)}</a></li>' for href,label in TRENDING)
add(f"{BRAND} — Independent gym software comparisons","Compare gym and studio management software on real pricing and owner feedback.",
    f"<h1>{BRAND}</h1><p class='sub'>Independent gym &amp; studio software comparisons — real pricing, real owner feedback, no vendor spin.</p><p>We help gym and studio owners cut through opaque pricing and marketing claims. Every guide is built from published pricing and aggregated owner reviews.</p><h2>🔎 Trending searches</h2><p class='muted'>The comparisons owners are actively searching for right now.</p><ul>{trending_html}</ul><h2>Free tools</h2><ul><li><a href='who-to-call-first.html'>Who to call first</a>: where your software shows members who stopped coming, and a free file that puts them in one call list.</li><li><a href='switch-kit.html'>Member CSV cleaner and switching checklist</a>: fix duplicates, bad emails and mixed dates before you import into new software. Runs in your browser.</li><li><a href='real-cost-calculator.html'>Real cost calculator</a></li><li><a href='finder.html'>Software finder</a></li></ul><h2>All guides ({len(pages)})</h2><ul>{links}</ul><h2>Download the data</h2><p>The price table behind these guides, with the check date and source for each tool: <a href='gym-software-data.json'>JSON</a> · <a href='gym-software-data.csv'>CSV</a>.</p><p class='muted'><a href='about.html'>About</a> · <a href='contact.html'>Contact</a> · <a href='affiliate-disclosure.html'>Affiliate disclosure</a> · <a href='privacy-policy.html'>Privacy policy</a></p>",
    [{"@context":"https://schema.org","@type":"Dataset","name":"Gym and studio management software price table","description":f"Monthly price range, price note, check date and source for {len(TOOLS)} gym and studio management platforms.",
      "url":f"https://{DOMAIN}/","dateModified":D["_meta"]["last_updated"],"creator":{"@type":"Organization","name":BRAND,"url":f"https://{DOMAIN}/"},
      "distribution":[{"@type":"DataDownload","encodingFormat":m,"contentUrl":f"https://{DOMAIN}/gym-software-data.{x}"} for m,x in (("application/json","json"),("text/csv","csv"))]}],"index.html")
add("Affiliate disclosure","How GymSoftwareHQ makes money and how that affects our rankings.",
    f"<h1>Affiliate disclosure</h1><p>{BRAND} is reader-supported. Some outbound links to software vendors are affiliate or referral links, meaning we may earn a commission or bounty if you sign up through them — at no additional cost to you.</p><p>This never changes our rankings. We rank tools on features, real pricing and aggregated owner feedback, not on how much a vendor pays. Where a tool has no affiliate program, we still include it if it's the right fit. In line with FTC guidance, affiliate links are marked and this disclosure appears on every guide.</p>")
add("Privacy policy",f"{BRAND} privacy policy.",
    f"<h1>Privacy policy</h1><p>{BRAND} does not collect personal information beyond standard, anonymised web analytics used to understand which guides are useful. If you use the contact form, we receive the name, email address and message you type, and use them only to reply. The member CSV cleaner runs entirely in your browser: your file is never uploaded or stored. The free Who to call first file also works only on your computer. Gumroad handles its download under its own privacy policy, and we can see the email address you enter there. We do not sell data. Outbound affiliate links may set cookies governed by the destination vendor's own privacy policy. Questions: contact us via the site.</p>")

about_body=("<h1>About GymSoftwareHQ</h1>"
"<p class='sub'>Independent gym &amp; studio software comparisons — real pricing, no vendor spin.</p>"
"<p>GymSoftwareHQ is an independent resource that helps gym, studio and boutique-fitness owners choose management software without the marketing fog. Pricing in this category is notoriously opaque — quoted rates balloon once payment processing, marketplace commissions and paid add-ons stack up. We exist to surface the real numbers.</p>"
"<h2>How we research</h2>"
"<p>Every guide is built from published vendor pricing, feature sets, and recurring themes in public owner reviews and community discussions (Reddit, G2, Capterra). We note when figures were last checked and always tell you to confirm on the vendor site before buying, because prices change often.</p>"
"<h2>How we stay independent</h2>"
"<p>Some outbound links are affiliate or referral links, meaning we may earn a commission or bounty if you sign up through them — at no extra cost to you. This never changes our rankings: we rank tools on features, real pricing and aggregated owner feedback, never on payout size. Tools with no affiliate program are still included when they fit. See our <a href='affiliate-disclosure.html'>affiliate disclosure</a>.</p>"
"<h2>Contact</h2>"
"<p>Questions, corrections, or a pricing update we missed? Use our <a href='contact.html'>contact form</a>.</p>")
add("About","About GymSoftwareHQ — who we are, how we research gym software, and how we stay independent.",about_body)

import base64 as _b64
contact_body=_b64.b64decode('PGgxPkNvbnRhY3Q8L2gxPjxwIGNsYXNzPSJzdWIiPlF1ZXN0aW9ucywgY29ycmVjdGlvbnMsIG9yIGEgcHJpY2luZyB1cGRhdGUgd2UgbWlzc2VkPyBTZW5kIHVzIGEgbm90ZS48L3A+CjxkaXYgY2xhc3M9ImNhcmQiPgo8ZGl2IHN0eWxlPSJtYXJnaW4tYm90dG9tOjE0cHgiPjxsYWJlbCBzdHlsZT0iZGlzcGxheTpibG9jaztjb2xvcjp2YXIoLS1tdXRlZCk7Zm9udC1zaXplOjE0cHg7bWFyZ2luLWJvdHRvbTo2cHgiPk5hbWU8L2xhYmVsPgo8aW5wdXQgaWQ9ImMtbmFtZSIgdHlwZT0idGV4dCIgcGxhY2Vob2xkZXI9IllvdXIgbmFtZSIgc3R5bGU9IndpZHRoOjEwMCU7Ym94LXNpemluZzpib3JkZXItYm94O2JhY2tncm91bmQ6dmFyKC0tYmcpO2JvcmRlcjoxcHggc29saWQgdmFyKC0tbGluZSk7Ym9yZGVyLXJhZGl1czo2cHg7cGFkZGluZzoxMHB4IDEycHg7Y29sb3I6dmFyKC0taW5rKTtmb250LXNpemU6MTVweCI+PC9kaXY+CjxkaXYgc3R5bGU9Im1hcmdpbi1ib3R0b206MTRweCI+PGxhYmVsIHN0eWxlPSJkaXNwbGF5OmJsb2NrO2NvbG9yOnZhcigtLW11dGVkKTtmb250LXNpemU6MTRweDttYXJnaW4tYm90dG9tOjZweCI+RW1haWw8L2xhYmVsPgo8aW5wdXQgaWQ9ImMtZW1haWwiIHR5cGU9ImVtYWlsIiBwbGFjZWhvbGRlcj0ieW91QGVtYWlsLmNvbSIgc3R5bGU9IndpZHRoOjEwMCU7Ym94LXNpemluZzpib3JkZXItYm94O2JhY2tncm91bmQ6dmFyKC0tYmcpO2JvcmRlcjoxcHggc29saWQgdmFyKC0tbGluZSk7Ym9yZGVyLXJhZGl1czo2cHg7cGFkZGluZzoxMHB4IDEycHg7Y29sb3I6dmFyKC0taW5rKTtmb250LXNpemU6MTVweCI+PC9kaXY+CjxkaXYgc3R5bGU9Im1hcmdpbi1ib3R0b206MTZweCI+PGxhYmVsIHN0eWxlPSJkaXNwbGF5OmJsb2NrO2NvbG9yOnZhcigtLW11dGVkKTtmb250LXNpemU6MTRweDttYXJnaW4tYm90dG9tOjZweCI+TWVzc2FnZTwvbGFiZWw+Cjx0ZXh0YXJlYSBpZD0iYy1tc2ciIHJvd3M9IjUiIHBsYWNlaG9sZGVyPSJZb3VyIG1lc3NhZ2UuLi4iIHN0eWxlPSJ3aWR0aDoxMDAlO2JveC1zaXppbmc6Ym9yZGVyLWJveDtiYWNrZ3JvdW5kOnZhcigtLWJnKTtib3JkZXI6MXB4IHNvbGlkIHZhcigtLWxpbmUpO2JvcmRlci1yYWRpdXM6NnB4O3BhZGRpbmc6MTBweCAxMnB4O2NvbG9yOnZhcigtLWluayk7Zm9udC1zaXplOjE1cHg7cmVzaXplOnZlcnRpY2FsIj48L3RleHRhcmVhPjwvZGl2Pgo8YSBjbGFzcz0iY3RhIiBocmVmPSIjIiBvbmNsaWNrPSJzdWJtaXRHeW0oKTtyZXR1cm4gZmFsc2U7Ij5TZW5kIG1lc3NhZ2UgJnJhcnI7PC9hPgo8cCBpZD0iYy1zdGF0dXMiIHN0eWxlPSJtYXJnaW4tdG9wOjEycHg7Zm9udC1zaXplOjE0cHg7ZGlzcGxheTpub25lIj48L3A+CjwvZGl2Pgo8cCBjbGFzcz0ibXV0ZWQiIHN0eWxlPSJmb250LXNpemU6MTNweDttYXJnaW4tdG9wOjE0cHgiPlByZWZlciBHaXRIdWI/IEZvciBhbnl0aGluZyBzaXRlLXJlbGF0ZWQgeW91IGNhbiBhbHNvIHJlYWNoIHVzIHRocm91Z2ggb3VyIDxhIGhyZWY9ImFib3V0Lmh0bWwiPkFib3V0PC9hPiBwYWdlLjwvcD4KPHNjcmlwdD4KZnVuY3Rpb24gc3VibWl0R3ltKCl7dmFyIG49ZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoJ2MtbmFtZScpLnZhbHVlLnRyaW0oKSxlPWRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCdjLWVtYWlsJykudmFsdWUudHJpbSgpLG09ZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoJ2MtbXNnJykudmFsdWUudHJpbSgpLHM9ZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoJ2Mtc3RhdHVzJyk7aWYoIW58fCFlfHwhbSl7cy5zdHlsZS5jb2xvcj0nI2ZmYjAyMCc7cy50ZXh0Q29udGVudD0nUGxlYXNlIGZpbGwgaW4gYWxsIGZpZWxkcy4nO3Muc3R5bGUuZGlzcGxheT0nYmxvY2snO3JldHVybjt9cy5zdHlsZS5jb2xvcj0nIzlmYjBjOCc7cy50ZXh0Q29udGVudD0nU2VuZGluZy4uLic7cy5zdHlsZS5kaXNwbGF5PSdibG9jayc7ZmV0Y2goJ2h0dHBzOi8vc2NyaXB0Lmdvb2dsZS5jb20vbWFjcm9zL3MvQUtmeWNid0s4UWpSR3ExZDBZMTJwZDVmb1loakFKVUFLTkJNc09BSFBVemhyQlpIeU84cS1veEpnY0F4emY0OG5oLWwwMU1ZOXcvZXhlYycse21ldGhvZDonUE9TVCcsYm9keTpKU09OLnN0cmluZ2lmeSh7bmFtZTpuLGVtYWlsOmUsbWVzc2FnZTptLGJsb2c6J0d5bVNvZnR3YXJlSFEnfSl9KS50aGVuKGZ1bmN0aW9uKHIpe3JldHVybiByLmpzb24oKTt9KS50aGVuKGZ1bmN0aW9uKGQpe2lmKGQucmVzdWx0PT09J29rJyl7cy5zdHlsZS5jb2xvcj0nIzJlYzI2Yic7cy50ZXh0Q29udGVudD0nTWVzc2FnZSBzZW50ISBXZSB3aWxsIGdldCBiYWNrIHRvIHlvdSBzb29uLic7ZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoJ2MtbmFtZScpLnZhbHVlPScnO2RvY3VtZW50LmdldEVsZW1lbnRCeUlkKCdjLWVtYWlsJykudmFsdWU9Jyc7ZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoJ2MtbXNnJykudmFsdWU9Jyc7fWVsc2V7cy5zdHlsZS5jb2xvcj0nI2ZmYjAyMCc7cy50ZXh0Q29udGVudD0nU29tZXRoaW5nIHdlbnQgd3JvbmcuIFBsZWFzZSB0cnkgYWdhaW4uJzt9fSkuY2F0Y2goZnVuY3Rpb24oKXtzLnN0eWxlLmNvbG9yPScjZmZiMDIwJztzLnRleHRDb250ZW50PSdOZXR3b3JrIGVycm9yLiBQbGVhc2UgdHJ5IGFnYWluLic7fSk7fQo8L3NjcmlwdD4K').decode()
add('Contact','Contact GymSoftwareHQ — questions, corrections, or pricing updates. No email exposed.',contact_body)
for title,h in pages:
    fn="index.html" if title.startswith(BRAND) else slug(title)+".html"
    open(os.path.join(OUT,fn),"w",encoding="utf-8").write(h)
print(f"Generated {len(pages)} pages")


# --- interactive software finder ---
def _fprice(t):
    lo=t.get("price_min_month"); hi=t.get("price_max_month")
    if lo is not None and hi:
        return ("free" if lo==0 else "$%d"%lo)+"-$%d/mo"%hi+(" (reported, not published)" if t.get("price_unpublished") else "")
    return t.get("price_note","Quote-based")
_fdata=[]
for t in TOOLS:
    link = t.get("affiliate_link") or (slug(t["name"]+" pricing "+str(YEAR)+" - real costs and fees")+".html")
    _fdata.append({"name":t["name"],"price":_fprice(t),"pmin":(t.get("price_min_month") if t.get("price_min_month") is not None else 200),
        "best_for":[b.lower() for b in t.get("best_for",[])],"seg":(t.get("target_segment") or "").lower(),
        "complaints":[c.lower() for c in t.get("common_complaints",[])],"note":t.get("real_spend_note",""),
        "aff":bool(t.get("affiliate_link")),"link":link})
_fjson=json.dumps(_fdata)
_ftitle="Gym software finder - find the right tool for your studio (%d)"%YEAR
_fdesc="Answer 3 questions and get matched to the best gym or studio software for your business type, size, and priorities. Free interactive tool."
_fbody=('<h1>Gym software finder</h1>'
 '<p class="sub">Answer 3 quick questions - we\'ll match you to the best-fit tools from our '+str(len(TOOLS))+'-platform database, with real pricing.</p>'+DISC+
 '<div class="card">'
 '<h3>1. What type of business?</h3><select id="q_type">'
 '<option value="crossfit">CrossFit box</option><option value="yoga">Yoga studio</option>'
 '<option value="pilates">Pilates studio</option><option value="martial">Martial arts / BJJ</option>'
 '<option value="boutique">Boutique fitness studio</option><option value="personal">Personal trainer / online coaching</option>'
 '<option value="multi-location">Multi-location / franchise</option><option value="class-based">General class-based studio</option></select>'
 '<h3>2. How big are you?</h3><select id="q_size">'
 '<option value="solo">Solo / just starting</option><option value="small">Small (under 100 members)</option>'
 '<option value="mid">Mid-size</option><option value="large">Large / multi-site</option></select>'
 '<h3>3. Top priority?</h3><select id="q_pri">'
 '<option value="budget">Lowest cost</option><option value="transparency">Transparent, predictable pricing</option>'
 '<option value="features">Most features / premium experience</option></select>'
 '<a class="cta" href="#" onclick="runFinder();return false;">Show my matches →</a></div>'
 '<div id="fresult"></div>'
 '<script>const TOOLS='+_fjson+';'
 'function runFinder(){'
 'var ty=document.getElementById("q_type").value,sz=document.getElementById("q_size").value,pr=document.getElementById("q_pri").value;'
 'var kw={crossfit:["crossfit"],yoga:["yoga"],pilates:["pilates"],martial:["martial","dojo","bjj","karate"],boutique:["boutique"],personal:["personal","online coaching","trainer"],"multi-location":["multi-location","franchise","chain","health club"],"class-based":["class-based","class ","bootcamp"]}[ty]||[ty];'
 'var scored=TOOLS.map(function(t){var s=0;var hay=t.best_for.join(" ")+" "+t.seg;'
 'kw.forEach(function(k){if(hay.indexOf(k)>-1)s+=5;});'
 'if(sz=="solo"||sz=="small"){if(t.pmin<=110)s+=2;if(t.pmin>=250)s-=2;}'
 'if(sz=="large"){if(hay.indexOf("multi-location")>-1||hay.indexOf("chain")>-1||hay.indexOf("franchise")>-1)s+=3;if(t.pmin>=150)s+=1;}'
 'var badprice=t.complaints.join(" ");'
 'if(pr=="budget"){s+= t.pmin<=90?3:(t.pmin<=150?1:-1);}'
 'if(pr=="transparency"){if(badprice.indexOf("transparent")>-1||badprice.indexOf("hidden")>-1||badprice.indexOf("escalation")>-1||badprice.indexOf("increase")>-1||t.price.indexOf("Quote")>-1)s-=3;else s+=2;}'
 'if(pr=="features"){if(t.pmin>=150)s+=2;}'
 'return {t:t,s:s};}).sort(function(a,b){return b.s-a.s;});'
 'var top=scored.filter(function(x){return x.s>0;}).slice(0,4);if(top.length==0)top=scored.slice(0,3);'
 'var h="<h2>Your top matches</h2>";top.forEach(function(x,i){var t=x.t;'
 'h+="<div class=card><h3>"+(i+1)+". "+t.name+"</h3><p class=muted>"+t.price+(t.note?" - "+t.note:"")+"</p>";'
 'h+="<a class=cta href=\\""+t.link+"\\""+(t.aff?" rel=\\"sponsored nofollow\\"":"")+">See "+t.name+" details →</a></div>";});'
 'h+="<p class=method>Matches are generated from published pricing and best-fit tags. Always confirm current pricing on the vendor site. Some links are affiliate links.</p>";'
 'document.getElementById("fresult").innerHTML=h;document.getElementById("fresult").scrollIntoView({behavior:"smooth"});}'
 '</script>')
_fqas=[("How do I choose gym software?","Match the tool to your business type (CrossFit, yoga, martial arts, etc.), your size, and your top priority - cost, pricing transparency, or features. Our finder does this automatically from real pricing data."),
 ("What is the cheapest gym software?","Budget options start free-to-low for very small operations (e.g. per-member pricing), while full class-based platforms run $100-400+/mo. Use the finder with 'lowest cost' selected."),
 ("Which gym software has transparent pricing?","Some vendors publish clear per-tier pricing while others are quote-only with add-ons; the finder down-ranks tools known for hidden fees or mid-contract increases when you pick 'transparent pricing'.")]
open(os.path.join(OUT,"finder.html"),"w",encoding="utf-8").write(shell(_ftitle,_fdesc,_fbody,faq_ld(_fqas),"finder.html"))
print("finder.html written")


# --- real cost calculator ---
_cdata=[]
for t in TOOLS:
    link = slug(t["name"]+" pricing "+str(YEAR)+" - real costs and fees")+".html"
    _cdata.append({"name":t["name"],"pmin":(t.get("price_min_month") if t.get("price_min_month") is not None else None),
        "pmax":(t.get("price_max_month") if t.get("price_max_month") is not None else None),
        "pricenote":t.get("price_note","Quote-based"),"note":t.get("real_spend_note",""),"link":link,"checked":checked(t)})
_cjson=json.dumps(_cdata)
_ctitle="Gym software real cost calculator - beyond the sticker price (%d)"%YEAR
_cdesc="Estimate the real monthly cost of gym or studio software once typical card-processing fees are added to the published price. Free calculator."
_cbody=('<h1>Real cost calculator</h1>'
 '<p class="sub">The quoted price is rarely the number that hits your bank account. Enter your numbers to see a realistic range.</p>'+DISC+
 '<div class="card">'
 '<h3>1. Pick a tool</h3><select id="c_tool">'+"".join(f'<option value="{i}">{esc(t["name"])}</option>' for i,t in enumerate(_cdata))+'</select>'
 '<h3>2. Active members</h3><input id="c_members" type="number" value="150" min="1" style="width:100%;box-sizing:border-box;background:var(--bg);border:1px solid var(--line);border-radius:6px;padding:10px 12px;color:var(--ink);font-size:15px">'
 '<h3>3. Average monthly membership fee you charge ($)</h3><input id="c_fee" type="number" value="100" min="1" style="width:100%;box-sizing:border-box;background:var(--bg);border:1px solid var(--line);border-radius:6px;padding:10px 12px;color:var(--ink);font-size:15px">'
 '<a class="cta" href="#" onclick="runCalc();return false;">Calculate real cost →</a></div>'
 '<div id="cresult"></div>'
 '<script>const CTOOLS='+_cjson+';'
 'function fmt(n){return "$"+n.toLocaleString(undefined,{maximumFractionDigits:0});}'
 'function runCalc(){'
 'var t=CTOOLS[document.getElementById("c_tool").value];'
 'var mem=parseFloat(document.getElementById("c_members").value)||0;'
 'var fee=parseFloat(document.getElementById("c_fee").value)||0;'
 'var procRate=0.029, procFlat=0.30;'
 'var proc=mem*(fee*procRate+procFlat);'
 'var baseLo=(t.pmin!=null)?t.pmin:null, baseHi=(t.pmax!=null)?t.pmax:null;'
 'var h="<h2>Estimated real monthly cost - "+t.name+"</h2>";'
 'h+="<table><tr><th>Item</th><th>Estimate</th></tr>";'
 'h+="<tr><td>Software price</td><td>"+(baseLo!=null?fmt(baseLo)+" - "+fmt(baseHi):t.pricenote)+"</td></tr>";'
 'h+="<tr><td>Card processing (typical 2.9% + $0.30/member/mo, if you use the built-in processor)</td><td>~"+fmt(proc)+"</td></tr>";'
 'if(baseLo!=null){h+="<tr><td><strong>Estimated total</strong></td><td><strong>"+fmt(baseLo+proc)+" - "+fmt(baseHi+proc)+"/mo</strong></td></tr>";}'
 'h+="</table>";'
 'if(t.note){h+="<p><strong>Also budget for:</strong> "+t.note+"</p>";}'
 'h+="<p class=method>The 2.9% + $0.30/transaction processing rate is a typical industry benchmark, not this vendor\'s confirmed rate - some platforms bundle processing into the sticker price, others require their own processor at a different rate, and some let you keep your own processor. Always ask the vendor for an all-in quote for your member count before signing. Software price last checked "+t.checked+".</p>";'
 'h+="<a class=cta href=\\""+t.link+"\\">See "+t.name+" full pricing breakdown →</a>";'
 'document.getElementById("cresult").innerHTML=h;document.getElementById("cresult").scrollIntoView({behavior:"smooth"});}'
 '(function(){var p=new URLSearchParams(location.search);var slugp=p.get("t");if(!slugp)return;var sel=document.getElementById("c_tool");for(var i=0;i<CTOOLS.length;i++){if(CTOOLS[i].link.indexOf(slugp)>-1||CTOOLS[i].name.toLowerCase().replace(/[^a-z0-9]+/g,"-").indexOf(slugp)>-1){sel.value=i;break;}}runCalc();})();'
 '</script>')
_cqas=[("How much does gym software really cost?","More than the sticker price in most cases - published tiers rarely include card-processing fees, which typically run 2.9%+$0.30 per transaction if you use the vendor's built-in processor. Use the calculator with your member count and average fee to see a realistic range."),
 ("Do gym software platforms charge for payment processing?","Most do, either bundled into a higher-tier price or billed separately through their in-house processor. A few let you use your own processor at your own negotiated rate. Always ask for an all-in quote."),
 ("Is card processing cost the only hidden fee?","No - marketplace/lead-gen commissions, onboarding/setup fees, and paid add-ons (payroll, marketing automation, extra locations) also stack on top of the base price. This calculator estimates processing only; check each vendor's pricing page for the rest.")]
open(os.path.join(OUT,"real-cost-calculator.html"),"w",encoding="utf-8").write(shell(_ctitle,_cdesc,_cbody,faq_ld(_cqas),"real-cost-calculator.html"))
print("real-cost-calculator.html written")



# --- member CSV cleaner (src/switch-kit.html + src/switch-kit.js, inlined) ---
def _src(f): return open(os.path.join(ROOT,"src",f),encoding="utf-8").read()
_formats="".join(f'<option value="{k}">{esc(v)}</option>' for k,v in [("generic","Generic CSV (any software)"),("gymdesk","Gymdesk"),("pushpress","PushPress Core"),("wodguru","WodGuru"),("gymflow","Gymflow"),("wodify","Wodify")])
_ktitle="Gym member CSV cleaner and software switching checklist"
_kdesc="Free tool for gyms changing software: fix duplicates, bad emails, phone numbers and mixed dates in your member export. Runs in your browser, nothing is uploaded."
_kfaq=faq_ld([("Is my member list uploaded anywhere?","No. The file is read by code running in your browser tab. The page has no upload step, stores nothing, and blocks its own network requests."),
 ("What does it check?","Likely duplicates, missing or invalid emails and phone numbers, impossible or ambiguous dates, missing names, emails shared by several people, and columns that look like card or bank data."),
 ("Can it move saved credit cards?","No. Saved cards should move directly from the old payment processor to the new one. The tool leaves out columns that look like card numbers.")])
_kapp={"@context":"https://schema.org","@type":"SoftwareApplication","name":"Gym member CSV cleaner","description":_kdesc,"url":f"https://{DOMAIN}/switch-kit.html","applicationCategory":"BusinessApplication","operatingSystem":"Any (web browser)","isAccessibleForFree":True,"offers":{"@type":"Offer","price":"0","priceCurrency":"USD"}}
_kcsp="""<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; connect-src 'none'; form-action 'none'; base-uri 'none'">"""
_khtml=shell(_ktitle,_kdesc,_src("switch-kit.html").replace("{{FORMATS}}",_formats),[_kapp,_kfaq],"switch-kit.html",_kcsp)
open(os.path.join(OUT,"switch-kit.html"),"w",encoding="utf-8").write(_khtml.replace("</body>","<script>"+_src("switch-kit.js")+"</script></body>"))
print("switch-kit.html written")

# --- "who to call first" page (src/who-to-call-first.html is the body) ---
_ctitle="Which gym members should you call first?"
_cdesc="Where 18 gym programs show members who stopped coming, and a free file that turns your exports into one ordered call list."
_cfaq=faq_ld([("Does my member data leave my computer?","No. The file reads your exports inside your own browser and blocks its own network access. It saves nothing when you close it."),
 ("Does my gym software already do this?","Probably part of it. All 18 programs we checked have some way to spot members who stopped coming. Our file is for putting several exports into one ordered list and checking later who came back."),
 ("Which files do I need?","A CSV with names and last visit dates, or your check-in export. A member list with fees and end dates makes the order better.")])
open(os.path.join(OUT,"who-to-call-first.html"),"w",encoding="utf-8").write(shell(_ctitle,_cdesc,_src("who-to-call-first.html"),[_cfaq],"who-to-call-first.html"))
print("who-to-call-first.html written")

# --- public data files + llms.txt (affiliate fields stay internal) ---
def _pub(t):
    has=t.get("price_min_month") is not None and t.get("price_max_month")
    src=t.get("price_source")
    return {"name":t["name"],"website":t.get("website",""),"best_for":t.get("best_for",[]),"segment":t.get("target_segment",""),
        "price_min_usd_month":t["price_min_month"] if has else None,"price_max_usd_month":t["price_max_month"] if has else None,
        "price_note":t.get("price_note",""),"extra_costs":t.get("real_spend_note",""),
        "price_basis":t.get("price_basis") or ("official page shows no price; range is third-party reported" if t.get("price_unpublished") else "read on official pricing page") if src else "earlier review, not re-read on the official page in the latest check",
        "price_checked":checked(t),"price_source":src or "","guide":f'https://{DOMAIN}/{slug(t["name"]+" pricing "+str(YEAR)+" — real costs and fees")}.html'}
_public=[_pub(t) for t in TOOLS]
_notes="Prices are US dollars per month and change often. price_checked is the last time we reviewed that tool; price_basis says whether the official pricing page was read on that date. Compiled by an independent site that earns affiliate commission from some vendors."
json.dump({"name":"Gym and studio management software price table","publisher":f"https://{DOMAIN}/","updated":D["_meta"]["last_updated"],"notes":_notes,"tools":_public},
    open(os.path.join(OUT,"gym-software-data.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
with open(os.path.join(OUT,"gym-software-data.csv"),"w",encoding="utf-8",newline="") as _fh:
    _w=csv.DictWriter(_fh,list(_public[0])); _w.writeheader()
    _w.writerows({**x,"best_for":"; ".join(x["best_for"])} for x in _public)
_guides=[(t,slug(t)+".html") for t,_ in pages if not t.startswith(BRAND)]
_list=lambda f: "\n".join(f"- [{t}](https://{DOMAIN}/{u})" for t,u in _guides if f(t))
_info=("Affiliate disclosure","Privacy policy","About","Contact")
open(os.path.join(OUT,"llms.txt"),"w",encoding="utf-8").write(f"""# {BRAND}

> Independent comparison of {len(TOOLS)} gym and studio management platforms, with prices, check dates and sources, plus free browser tools for gym owners.

{_notes}

## Data

- [Price table, JSON](https://{DOMAIN}/gym-software-data.json): all {len(TOOLS)} tools with check date and source
- [Price table, CSV](https://{DOMAIN}/gym-software-data.csv): the same table

## Tools

- [Who to call first](https://{DOMAIN}/who-to-call-first.html): where 18 gym programs show members who stopped coming, plus a free offline file that turns exports into one call list
- [Gym member CSV cleaner](https://{DOMAIN}/switch-kit.html): cleans an exported member list before import into new gym software; runs in the browser
- [Real cost calculator](https://{DOMAIN}/real-cost-calculator.html): adds typical card-processing fees to the software price
- [Software finder](https://{DOMAIN}/finder.html): three questions to a short list

## Pricing guides

{_list(lambda t:" pricing " in t)}

## Comparisons

{_list(lambda t:" vs " in t)}

## Best software by business type

{_list(lambda t:t.startswith("Best gym software"))}

## About

{_list(lambda t:t in _info)}
""")
print("data files + llms.txt written")


# --- sitemap.xml + robots.txt ---
_files = sorted(f for f in os.listdir(OUT) if f.endswith(".html"))
_urls = []
for _f in _files:
    _loc = f"https://{DOMAIN}/" + ("" if _f == "index.html" else _f)
    _pr = "1.0" if _f == "index.html" else ("0.5" if _f in ("privacy-policy.html", "affiliate-disclosure.html") else "0.8")
    _urls.append(f'  <url><loc>{_loc}</loc><lastmod>{D["_meta"]["last_updated"]}</lastmod><priority>{_pr}</priority></url>')
open(os.path.join(OUT, "sitemap.xml"), "w", encoding="utf-8").write(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(_urls) + "\n</urlset>\n")
open(os.path.join(OUT, "robots.txt"), "w", encoding="utf-8").write(
    f"User-agent: *\nAllow: /\nSitemap: https://{DOMAIN}/sitemap.xml\n")
INDEXNOW_KEY="3c959ccbb620b2702fdb79565658101d"  # public by design: proves we own the site to Bing and others
open(os.path.join(OUT, INDEXNOW_KEY + ".txt"), "w").write(INDEXNOW_KEY)
print("sitemap.xml + robots.txt written")
