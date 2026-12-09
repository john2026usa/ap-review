# Generates the In Depth animations/diagrams in tools/anim/ (run: python3 tools/anim/make_anims.py).
# Each widget is CSS-only (no script): hidden radio inputs + labels switch states.
# Shared styles: anim.css (inserted into site_template.html by build_site.py).
# Class conventions inside the SVG (k = state number, 1-based):
#   .v .onK      hidden except in state K          .dim .onK   faded except in state K
#   .curK        highlighted (accent) in state K    .flK        arrow flows (animated) in state K
#   .offK        hidden in state K
# Only concepts that are on the exam get a widget (user 2026-12-06 18:13).
import html, math, os

OUT = os.path.dirname(os.path.abspath(__file__))
MAXK = 7
E = lambda s: html.escape(s, quote=False)

# ---------------------------------------------------------------- shared CSS
def shared_css():
    c = """.anim{position:relative;margin:12px 0 18px;border:1px solid var(--line);border-radius:12px;padding:12px;background:var(--panel)}
.anim>input{position:absolute;opacity:0;width:1px;height:1px;pointer-events:none}
.an-tabs{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px}
.an-tabs label{cursor:pointer;padding:5px 12px;border:1px solid var(--line);border-radius:999px;font-size:14px;color:var(--ink);user-select:none}
.an-tabs label:hover{border-color:var(--accent)}
.anim>input:focus-visible~.an-tabs{outline:2px solid var(--accent);outline-offset:3px;border-radius:8px}
.an-stage svg{display:block;width:100%;max-width:560px;height:auto;margin:0 auto}
.an-stage text{font-size:12px;fill:var(--ink)}
.an-stage .tm{fill:var(--muted);font-size:11px}
.an-stage .tb{font-weight:700}
.an-stage .tr{fill:var(--bad);font-size:11px;font-weight:600}
.an-stage .ta{fill:var(--accent);font-weight:600}
.an-cap p{display:none;margin:8px 2px 0;font-size:15px}
.anim.static .an-cap p{display:block}
.an-box rect,.an-box circle,.an-box ellipse,.an-box path.sh{fill:var(--panel);stroke:var(--line);stroke-width:1.5;transition:fill .5s,stroke .5s}
.an-box.cell circle,.an-box.cell ellipse{fill:rgba(245,166,35,.22);stroke:rgba(200,120,20,.75)}
.an-ln{stroke:var(--muted);stroke-width:1.6;fill:none;transition:stroke .5s}
.an-hd{fill:var(--muted);transition:fill .5s}
.an-arr.acc .an-ln{stroke:var(--accent)}.an-arr.acc .an-hd{fill:var(--accent)}
.an-arr.red .an-ln{stroke:var(--bad);stroke-dasharray:5 4}.an-arr.red .an-hd{fill:var(--bad)}
.an-arr.flow .an-ln{stroke-dasharray:6 5;animation:an-dash .9s linear infinite}
@keyframes an-dash{to{stroke-dashoffset:-11}}
@keyframes an-pulse{0%,100%{opacity:1}50%{opacity:.45}}
.v,.dim,.an-box,.an-arr,.off{transition:opacity .5s}
.v{opacity:0}.dim{opacity:.22}
.an-stage text{transition:fill .5s}
@media (prefers-reduced-motion:reduce){.anim *{animation:none!important;transition:none!important}}
"""
    for k in range(1, MAXK + 1):
        s = f".anim>input:nth-of-type({k}):checked~"
        c += (f"{s}.an-tabs label:nth-of-type({k}){{background:var(--accent);border-color:var(--accent);color:var(--panel);font-weight:600}}\n"
              f"{s}.an-cap p:nth-of-type({k}){{display:block}}\n"
              f"{s}.an-stage .on{k}{{opacity:1}}\n"
              f"{s}.an-stage .off{k}{{opacity:0}}\n"
              f"{s}.an-stage .cur{k} rect,{s}.an-stage .cur{k} circle,{s}.an-stage .cur{k} ellipse,{s}.an-stage .cur{k} path.sh{{fill:var(--accent-soft);stroke:var(--accent)}}\n"
              f"{s}.an-stage .cur{k} text{{fill:var(--accent);font-weight:600}}\n"
              f"{s}.an-stage .fl{k} .an-ln{{stroke:var(--accent);stroke-dasharray:6 5;animation:an-dash .9s linear infinite}}\n"
              f"{s}.an-stage .fl{k} .an-hd{{fill:var(--accent)}}\n")
    return c

# ---------------------------------------------------------------- drawing helpers
def T(x, y, s, cls='', anchor='middle', extra=''):
    return f'<text x="{x:.0f}" y="{y:.0f}" text-anchor="{anchor}" class="{cls}" {extra}>{E(s)}</text>'

def lines(x, y, s, cls='', anchor='middle', lh=15):
    ls = s.split('\n'); y0 = y - (len(ls) - 1) * lh / 2
    return ''.join(T(x, y0 + i * lh + 4, l, cls, anchor) for i, l in enumerate(ls))

def box(x, y, w, h, s, cls='', tcls=''):
    return f'<g class="an-box {cls}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/>{lines(x + w / 2, y + h / 2, s, tcls)}</g>'

def head(x2, y2, ang, bar=False):
    if bar:
        dx, dy = -math.sin(ang) * 7, math.cos(ang) * 7
        return f'<path class="an-ln" style="stroke-dasharray:none" d="M{x2 + dx:.1f},{y2 + dy:.1f}L{x2 - dx:.1f},{y2 - dy:.1f}" stroke-width="2.5"/>'
    p = [(x2, y2)]
    for a in (ang + 2.6, ang - 2.6):
        p.append((x2 + 9 * math.cos(a), y2 + 9 * math.sin(a)))
    return '<polygon class="an-hd" points="%s"/>' % ' '.join(f'{a:.1f},{b:.1f}' for a, b in p)

def arr(x1, y1, x2, y2, cls='', ctrl=None, bar=False, label=None, lpos=None, lcls='tm', anchor='middle'):
    if ctrl:
        d = f'M{x1},{y1} Q{ctrl[0]},{ctrl[1]} {x2},{y2}'; ang = math.atan2(y2 - ctrl[1], x2 - ctrl[0])
    else:
        d = f'M{x1},{y1} L{x2},{y2}'; ang = math.atan2(y2 - y1, x2 - x1)
    # stop the line short of the arrowhead
    ex, ey = (x2 - 7 * math.cos(ang), y2 - 7 * math.sin(ang)) if not bar else (x2, y2)
    d = d.rsplit(' ', 1)[0] + f' {ex:.1f},{ey:.1f}' if ctrl else f'M{x1},{y1} L{ex:.1f},{ey:.1f}'
    lab = ''
    if label:
        lx, ly = lpos if lpos else ((x1 + x2) / 2, (y1 + y2) / 2 - 5)
        lab = T(lx, ly, label, lcls, anchor)
    return f'<g class="an-arr {cls}"><path class="an-ln" d="{d}"/>{head(x2, y2, ang, bar)}{lab}</g>'

def g(cls, inner):
    return f'<g class="{cls}">{inner}</g>'

def cls_on(states, extra=''):
    return ' '.join([extra] + [f'on{k}' for k in states]).strip()

def widget(name, wid, tabs, caps, h, body, css='', static=False, label=''):
    ins = ''.join(f'<input type="radio" name="{wid}" id="{wid}{i}"{" checked" if i == 0 else ""}>' for i in range(len(tabs)))
    tb = '' if static else '<div class="an-tabs">' + ''.join(f'<label for="{wid}{i}">{E(t)}</label>' for i, t in enumerate(tabs)) + '</div>'
    cp = '<div class="an-cap">' + ''.join(f'<p>{c}</p>' for c in caps) + '</div>'
    st = f'<style>{css}</style>' if css else ''
    out = (f'<!-- {name}: generated by make_anims.py; edit there, not here -->{st}'
           f'<div class="anim{" static" if static else ""}" id="anim-{wid}">{"" if static else ins}{tb}'
           f'<div class="an-stage"><svg viewBox="0 0 400 {h}" role="img" aria-label="{E(label or name)}">{body}</svg></div>{cp}</div>')
    open(os.path.join(OUT, name + '.html'), 'w', encoding='utf-8').write(out)
    return name

def smooth(pts):
    """Catmull-Rom through points -> cubic Bezier path."""
    d = f'M{pts[0][0]:.1f},{pts[0][1]:.1f}'
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i else pts[i]; p1, p2 = pts[i], pts[i + 1]; p3 = pts[i + 2] if i + 2 < len(pts) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f' C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}'
    return d

ALL = []

# ================================================================ CH26 1 Body fluid compartments
def compartments():
    s1 = (T(200, 16, 'Total body water ≈ 40 L (about 60% of body weight)', 'tb') +
          T(366, 36, 'Plasma ~3 L', 'tm') +
          '<rect x="20" y="42" width="225" height="44" rx="6" fill="rgba(245,166,35,.35)"/>'
          '<rect x="245" y="42" width="108" height="44" fill="rgba(66,133,244,.30)"/>'
          '<rect x="353" y="42" width="27" height="44" rx="4" fill="rgba(214,69,65,.45)"/>' +
          lines(132, 64, 'Intracellular fluid (ICF)\n~25 L', 'tb') + lines(299, 64, 'Interstitial\n~12 L') +
          '<path class="an-ln" d="M20,94 v6 h225 v-6 M250,94 v6 h130 v-6"/>' +
          T(132, 116, '≈ ⅔ inside cells', 'ta') + T(315, 116, '≈ ⅓ outside cells (ECF)', 'ta') +
          T(315, 132, 'interstitial ~80% + plasma ~20%', 'tm') +
          T(20, 158, 'Main ions', 'tm', 'start') +
          T(132, 176, 'K⁺ · HPO₄²⁻ · protein anions', 'tb') + T(315, 176, 'Na⁺ · Cl⁻', 'tb') +
          T(315, 194, 'plasma has more protein', 'tm') +
          T(200, 214, 'Nutrients and wastes pass blood ⇄ interstitial fluid ⇄ cells', 'tm'))
    k = 0.144; x = 20; bars1 = ''; bars2 = ''
    for v, f, lab in [(1500, 'rgba(66,133,244,.35)', 'Beverages 1,500'), (750, 'rgba(66,133,244,.22)', 'Food 750'), (250, 'rgba(66,133,244,.12)', '')]:
        w = v * k; bars1 += f'<rect x="{x:.0f}" y="40" width="{w:.0f}" height="34" fill="{f}" stroke="var(--panel)"/>' + (T(x + w / 2, 61, lab) if lab else ''); x += w
    x = 20
    for v, f, lab in [(1500, 'rgba(245,166,35,.40)', 'Urine 1,500'), (700, 'rgba(245,166,35,.26)', 'Insensible 700'), (200, 'rgba(245,166,35,.16)', ''), (100, 'rgba(245,166,35,.08)', '')]:
        w = v * k; bars2 += f'<rect x="{x:.0f}" y="122" width="{w:.0f}" height="34" fill="{f}" stroke="var(--panel)"/>' + (T(x + w / 2, 143, lab) if lab else ''); x += w
    s2 = (T(20, 30, 'Intake ≈ 2,500 ml/day', 'tb', 'start') + bars1 + T(380, 90, 'Metabolic water 250 ↑', 'tm', 'end') +
          T(20, 112, 'Output ≈ 2,500 ml/day', 'tb', 'start') + bars2 + T(380, 172, 'Sweat 200 · Feces 100 ↑', 'tm', 'end') +
          T(200, 200, 'Intake = output, so total body water stays constant', 'ta'))
    body = g('v on1', s1) + g('v on2', s2)
    ALL.append(widget('body-fluid-compartments', 'bf', ['Compartments', 'Daily water budget'], [
        '<b>Compartments.</b> About two-thirds of body water is inside cells (ICF); one-third is outside (ECF). Most ECF is interstitial fluid; only about a fifth is plasma.',
        '<b>Water budget.</b> Drinks supply most water, but food and metabolic water add the rest. Urine is the largest loss, followed by insensible loss from skin and lungs.'],
        222, body, label='Diagram: body water compartments and daily water budget'))

# ================================================================ CH26 2 Thirst and ADH
def water_loops():
    def loop(sensor, center, effect, extra):
        return (box(100, 12, 200, 42, '↑ Plasma osmolality\n↓ Blood volume / pressure') +
                box(250, 84, 140, 44, sensor) + box(250, 164, 140, 44, center, 'cur0') +
                box(10, 164, 150, 44, effect) + box(10, 84, 150, 44, '↓ Osmolality\n↑ Plasma volume') +
                arr(300, 54, 320, 82, 'acc flow') + arr(320, 128, 320, 162, 'acc flow') + arr(250, 186, 162, 186, 'acc flow') +
                arr(85, 164, 85, 130, 'acc flow') +
                arr(85, 84, 98, 40, 'red', ctrl=(60, 40), bar=True, label='negative feedback', lpos=(30, 62), lcls='tr', anchor='start') + extra)
    th = loop('Hypothalamic\nosmoreceptors', 'Thirst center\n→ you drink', 'Water absorbed\nfrom GI tract',
              T(205, 240, 'Early brake: moist mouth + stomach stretch', 'tr') + arr(320, 232, 320, 210, 'red', bar=True))
    adh = loop('Hypothalamic\nosmoreceptors', 'Posterior pituitary\nreleases ADH', 'Collecting ducts:\naquaporins keep water',
               T(85, 228, 'Scant, concentrated urine', 'ta'))
    body = g('v on1', th) + g('v on2', adh)
    ALL.append(widget('water-intake-output', 'wi', ['Thirst (intake)', 'ADH (output)'], [
        '<b>Thirst.</b> Osmoreceptors sense a rise in osmolality and the thirst center makes you drink. A moist mouth and a stretched stomach stop thirst early, before the water is even absorbed.',
        '<b>ADH.</b> The same stimulus makes the posterior pituitary release ADH. Aquaporins in the collecting ducts let water return to the blood, so urine becomes scant and concentrated. Without ADH (diabetes insipidus), huge volumes of dilute urine are lost.'],
        250, body, label='Animation: thirst and ADH negative feedback loops'))

# ================================================================ CH26 4 Sodium balance (RAAS / ANP)
def sodium():
    A = lambda ks, cur: cls_on(ks, 'dim') + f' cur{cur}'
    r = (box(10, 10, 110, 36, '↓ Blood pressure', A([1, 2, 3, 4], 1)) +
         box(145, 10, 125, 36, 'Granular cells (JGC)', A([1, 2, 3, 4], 1)) +
         box(295, 10, 95, 36, 'Renin', A([1, 2, 3, 4], 1)) +
         arr(120, 28, 143, 28, 'fl1') + arr(270, 28, 293, 28, 'fl1') +
         arr(310, 46, 142, 120, cls_on([2, 3, 4], 'dim') + ' fl2', ctrl=(140, 58)) +
         '<g transform="translate(0 26)">' +   # rows 2-5 moved down so the renin arrow clears the label (user 21:57)
         box(10, 76, 120, 40, 'Angiotensinogen\n(from liver)', A([2, 3, 4], 2)) +
         box(155, 76, 100, 40, 'Angiotensin I', A([2, 3, 4], 2)) +
         box(280, 76, 110, 40, 'Angiotensin II', A([2, 3, 4], 2)) +
         arr(130, 96, 153, 96, 'fl2') + arr(255, 96, 278, 96, 'fl2') +
         g(cls_on([2, 3, 4], 'dim'), T(267, 70, 'converting enzyme (lungs)', 'tm')) +
         arr(300, 116, 70, 152, 'fl3 ' + cls_on([3, 4], 'dim')) + arr(330, 116, 205, 152, 'fl3 ' + cls_on([3, 4], 'dim')) +
         arr(345, 116, 340, 152, 'fl3 ' + cls_on([3, 4], 'dim')) +
         box(10, 154, 120, 40, 'Arterioles\nconstrict', A([3, 4], 3)) +
         box(140, 154, 130, 40, 'Adrenal cortex →\naldosterone', A([3, 4], 3)) +
         box(280, 154, 110, 40, 'Post. pituitary →\nADH', A([3, 4], 3)) +
         box(10, 214, 120, 40, '↑ Peripheral\nresistance', A([3, 4], 3)) +
         box(140, 214, 130, 40, '↑ Na⁺ reabsorbed\n(water follows)', A([3, 4], 3)) +
         box(280, 214, 110, 40, '↑ Water\nreabsorbed', A([3, 4], 3)) +
         arr(70, 194, 70, 212, 'fl3 ' + cls_on([3, 4], 'dim')) + arr(205, 194, 205, 212, 'fl3 ' + cls_on([3, 4], 'dim')) +
         arr(335, 194, 335, 212, 'fl3 ' + cls_on([3, 4], 'dim')) +
         arr(70, 254, 150, 270, 'fl4 ' + cls_on([4], 'dim')) + arr(205, 254, 205, 270, 'fl4 ' + cls_on([4], 'dim')) +
         arr(335, 254, 260, 270, 'fl4 ' + cls_on([4], 'dim')) +
         box(100, 272, 210, 32, '↑ Blood volume & pressure', A([4], 4)) + '</g>' +
         arr(100, 314, 9, 48, 'red v on4', ctrl=(-10, 316), bar=True) +
         g('v on4', T(16, 328, 'renin stops', 'tr', 'start')))
    an = (box(110, 10, 180, 36, '↑ Blood pressure / volume') + arr(200, 46, 200, 70, 'acc flow') +
          box(110, 72, 180, 36, 'Atria stretched') + arr(200, 108, 200, 132, 'acc flow') +
          box(110, 134, 180, 36, 'ANP released', 'cur5') +
          arr(160, 170, 95, 198, 'acc flow') + arr(240, 170, 305, 198, 'acc flow') +
          box(10, 200, 175, 42, 'Inhibits renin,\naldosterone, ADH') + box(215, 200, 175, 42, 'Blood vessels\nrelax') +
          arr(97, 242, 160, 264, 'acc flow') + arr(303, 242, 240, 264, 'acc flow') +
          box(70, 266, 260, 38, 'More Na⁺ + water in urine\n(natriuresis) → ↓ BP', 'cur5'))
    body = g(cls_on([1, 2, 3, 4], 'v'), r) + g('v on5', an)
    ALL.append(widget('sodium-balance', 'na', ['1 Renin', '2 Angiotensin II', '3 Targets', '4 Feedback', 'High BP: ANP'], [
        '<b>Step 1.</b> Low blood pressure makes the granular cells of the JGC release renin (less stretch, less NaCl in the filtrate, sympathetic input).',
        '<b>Step 2.</b> Renin converts angiotensinogen from the liver into angiotensin I; converting enzyme, mainly in the lungs, turns it into angiotensin II.',
        '<b>Step 3.</b> Angiotensin II constricts arterioles and triggers aldosterone (Na⁺ reabsorbed, K⁺ secreted) and ADH (water reabsorbed).',
        '<b>Step 4.</b> Water follows salt, so blood volume and pressure rise; the granular cells then stop releasing renin (negative feedback).',
        '<b>ANP.</b> When volume is too high, stretched atria release ANP. It inhibits renin, aldosterone and ADH and relaxes vessels, so more salt and water leave in urine.'],
        336, body, label='Animation: renin-angiotensin-aldosterone mechanism and ANP'))

# ================================================================ CH26 10 Acid-base disorders
def acid_base():
    rows = [('pH', 60, 'mk-ph'), ('PCO₂ (lungs)', 120, 'mk-co'), ('HCO₃⁻ (kidneys)', 180, 'mk-hc')]
    s = (T(20, 22, '●', '', 'start', 'style="fill:var(--bad)"') + T(32, 22, 'primary problem', 'tm', 'start') +
         T(140, 22, '●', '', 'start', 'style="fill:var(--accent)"') + T(152, 22, 'compensation', 'tm', 'start') +
         T(250, 22, '●', '', 'start', 'style="fill:#d4a017"') + T(262, 22, 'resulting pH', 'tm', 'start'))
    for name, y, mk in rows:
        s += (T(10, y + 4, name, 'tb', 'start') + f'<path class="an-ln" d="M120,{y} H380"/>' +
              f'<rect x="228" y="{y - 9}" width="34" height="18" rx="4" fill="var(--accent-soft)" stroke="var(--accent)" stroke-width="1"/>' +
              f'<g class="{mk}"><circle cx="245" cy="{y}" r="7.5"/></g>')
    s += (T(228, 82, '7.35', 'tm') + T(262, 82, '7.45', 'tm') + T(120, 82, 'more acidic', 'tm', 'start') + T(380, 82, 'more alkaline', 'tm', 'end') +
          T(228, 142, '35', 'tm') + T(262, 142, '45 mm Hg', 'tm', 'start') + T(120, 142, 'low', 'tm', 'start') + T(380, 142, 'high', 'tm', 'end') +
          T(245, 202, 'normal', 'tm') + T(120, 202, 'low', 'tm', 'start') + T(380, 202, 'high', 'tm', 'end'))
    # positions per state: (ph, co2, hco3, primary row)
    P = {1: (245, 245, 245, None), 2: (195, 320, 285, 'co'), 3: (295, 170, 205, 'co'), 4: (195, 205, 170, 'hc'), 5: (295, 285, 320, 'hc')}
    css = '.mk-ph,.mk-co,.mk-hc{transition:transform .8s ease}.mk-ph circle,.mk-co circle,.mk-hc circle{fill:var(--muted);transition:fill .5s}'
    for k, (ph, co, hc, prim) in P.items():
        pre = f'#anim-ab>input:nth-of-type({k}):checked~.an-stage '
        css += f'{pre}.mk-ph{{transform:translateX({ph - 245}px)}}{pre}.mk-co{{transform:translateX({co - 245}px)}}{pre}.mk-hc{{transform:translateX({hc - 245}px)}}'
        if prim:
            comp = 'hc' if prim == 'co' else 'co'
            css += f'{pre}.mk-{prim} circle{{fill:var(--bad)}}{pre}.mk-{comp} circle{{fill:var(--accent)}}{pre}.mk-ph circle{{fill:#d4a017}}'
    ALL.append(widget('acid-base-disorders', 'ab', ['Normal', 'Resp. acidosis', 'Resp. alkalosis', 'Metab. acidosis', 'Metab. alkalosis'], [
        '<b>Normal.</b> pH 7.35–7.45 and PCO₂ 35–45 mm Hg. CO₂ is set by the lungs; HCO₃⁻ is set by the kidneys.',
        '<b>Respiratory acidosis.</b> Poor ventilation (emphysema, pulmonary edema) lets CO₂ build up → pH falls. The kidneys compensate: more H⁺ excreted, more HCO₃⁻ kept.',
        '<b>Respiratory alkalosis.</b> Hyperventilation (anxiety, high altitude) blows off CO₂ → pH rises. The kidneys compensate: more HCO₃⁻ excreted.',
        '<b>Metabolic acidosis.</b> HCO₃⁻ is lost (diarrhea) or acids build up (ketosis, alcohol) → pH falls. The lungs compensate by breathing fast and deep, lowering CO₂.',
        '<b>Metabolic alkalosis.</b> Stomach acid is lost (vomiting) or antacids are overused → HCO₃⁻ and pH rise. The lungs compensate by breathing slower, keeping CO₂.'],
        212, s, css=css, label='Animation: four acid-base disorders and their compensation'))

# ================================================================ CH27 5 Spermatogenesis
def spermatogenesis():
    def cell(x, y, r, lab, cl):
        return f'<g class="an-box cell {cl}"><circle cx="{x}" cy="{y}" r="{r}"/>{T(x, y + 4, lab, "tm")}</g>'
    def sperm(x, y, cl):
        return (f'<g class="an-box cell {cl}"><ellipse cx="{x}" cy="{y + 12}" rx="4" ry="6"/>'
                f'<path class="an-ln" d="M{x},{y + 6} q4,-6 0,-12 q-4,-6 0,-12"/></g>')
    D = lambda ks, c: cls_on(ks, 'dim') + f' cur{c}'
    s = ('<rect x="40" y="6" width="300" height="26" rx="6" fill="rgba(66,133,244,.12)"/>' + T(300, 24, 'Lumen', 'tm') +
         '<path d="M40,254 H340" stroke="var(--muted)" stroke-width="3"/>' + T(190, 270, 'Basal lamina (edge of tubule)', 'tm') +
         '<rect x="6" y="36" width="26" height="214" rx="10" fill="rgba(46,160,67,.14)" stroke="rgba(46,160,67,.5)"/>' +
         T(19, 143, 'Sustentocyte', 'tm', 'middle', 'transform="rotate(-90 19 143)"') +
         '<g transform="translate(-28 0)">' + cell(110, 228, 12, 'A', D([1, 2, 3, 4], 1)) + T(110, 212, 'stays stem cell', 'tm') +
         cell(190, 228, 14, '2n', D([1, 2, 3, 4], 1)) +
         arr(165, 228, 124, 228, 'fl1 ' + cls_on([1, 2, 3, 4], 'dim')) +
         arr(190, 212, 190, 196, 'fl1 ' + cls_on([1, 2, 3, 4], 'dim')) +
         cell(190, 178, 17, '2n', D([1, 2, 3, 4], 1) + ' cur2') +
         arr(180, 161, 158, 146, 'fl2 ' + cls_on([2, 3, 4], 'dim')) + arr(200, 161, 222, 146, 'fl2 ' + cls_on([2, 3, 4], 'dim')) +
         cell(150, 132, 13, 'n', D([2, 3, 4], 2) + ' cur3') + cell(230, 132, 13, 'n', D([2, 3, 4], 2) + ' cur3'))
    for x0, xs in [(150, (115, 165)), (230, (215, 265))]:
        for x in xs:
            s += arr(x0, 118, x, 100, 'fl3 ' + cls_on([3, 4], 'dim'))
    for x in (115, 165, 215, 265):
        s += cell(x, 90, 9, 'n', D([3, 4], 3) + ' cur4') + arr(x, 79, x, 66, 'fl4 ' + cls_on([4], 'dim')) + sperm(x, 42, D([4], 4))
    s += '</g>'
    for y, lab in [(228, 'Spermatogonia'), (178, 'Primary spermatocyte'), (132, 'Secondary spermatocytes'), (90, 'Spermatids'), (48, 'Sperm (spermatozoa)')]:
        s += T(262, y + 4, lab, 'tm', 'start')
    ALL.append(widget('spermatogenesis', 'sg', ['1 Mitosis', '2 Meiosis I', '3 Meiosis II', '4 Spermiogenesis'], [
        '<b>Mitosis.</b> At the basal lamina, a spermatogonium divides: one type A cell stays as a stem cell, and one type B cell becomes a primary spermatocyte (2n).',
        '<b>Meiosis I.</b> The primary spermatocyte divides into two haploid (n) secondary spermatocytes, moving toward the lumen.',
        '<b>Meiosis II.</b> Each secondary spermatocyte divides, giving four round, nonmotile spermatids.',
        '<b>Spermiogenesis.</b> No division: each spermatid elongates, sheds excess cytoplasm and grows a tail. Sperm are released into the lumen but swim only after maturing in the epididymis.'],
        276, s, label='Animation: stages of spermatogenesis from basal lamina to lumen'))

# ================================================================ CH27 6 HPG axis (male)
def hpg_male():
    s = (box(130, 10, 140, 34, 'Hypothalamus') + box(130, 80, 140, 34, 'Anterior pituitary') +
         box(15, 166, 150, 42, 'Sustentocytes\n→ ABP · inhibin', 'cur2') + box(235, 166, 155, 42, 'Interstitial cells\n→ testosterone', 'cur2') +
         box(110, 238, 180, 30, 'Spermatogenesis', 'cur1') +
         arr(200, 44, 200, 78, 'fl1', label='GnRH', lpos=(212, 66), lcls='tb', anchor='start') +
         arr(165, 114, 100, 164, 'fl1', label='FSH', lpos=(118, 140), lcls='tb', anchor='end') +
         arr(235, 114, 310, 164, 'fl1', label='LH', lpos=(282, 140), lcls='tb', anchor='start') +
         arr(235, 187, 167, 187, 'fl1', label='testosterone', lpos=(201, 182), lcls='tm') +
         arr(90, 208, 160, 236, 'fl1') + arr(312, 208, 240, 236, 'fl1') +
         g('v on2', arr(392, 172, 272, 27, 'red', ctrl=(398, 27), bar=True) + arr(380, 166, 272, 97, 'red', ctrl=(370, 100), bar=True) +
           T(396, 120, 'testosterone', 'tr', 'end') +
           arr(10, 172, 128, 27, 'red', ctrl=(2, 27), bar=True) + arr(22, 166, 128, 97, 'red', ctrl=(30, 100), bar=True) +
           T(6, 120, 'inhibin', 'tr', 'start')))
    ALL.append(widget('hpg-male', 'hm', ['Stimulation', 'Negative feedback'], [
        '<b>Stimulation.</b> GnRH → anterior pituitary → FSH and LH. FSH makes sustentocytes produce ABP, which keeps testosterone high near the sperm-forming cells; LH makes interstitial cells produce testosterone, the trigger for spermatogenesis.',
        '<b>Negative feedback.</b> Testosterone inhibits the hypothalamus (GnRH) and pituitary (FSH, LH). Inhibin from sustentocytes, released when sperm count is high, mainly inhibits FSH (and GnRH).'],
        276, s, label='Diagram: hypothalamic-pituitary-gonadal axis in males'))

# ================================================================ CH27 8 Oogenesis
def oogenesis():
    D = lambda ks, c: cls_on(ks, 'dim') + f' cur{c}'
    def cell(x, y, r, lab, cl, pb=None):
        p = f'<circle cx="{pb[0]}" cy="{pb[1]}" r="{pb[2]}"/>' if pb else ''
        return f'<g class="an-box cell {cl}"><circle cx="{x}" cy="{y}" r="{r}"/>{p}</g>' + T(x, y + 4, lab, 'tm')
    s = (cell(40, 80, 13, '2n', D([1, 2, 3, 4, 5], 1)) + T(40, 112, 'Oogonium', 'tm') +
         arr(55, 80, 92, 80, 'fl1 ' + cls_on([1, 2, 3, 4, 5], 'dim'), label='mitosis', lpos=(73, 70)) +
         cell(118, 80, 22, '2n', D([1, 2, 3, 4, 5], 1) + ' cur2') + T(118, 118, 'Primary oocyte', 'tm') +
         g(cls_on([1, 2], 'v'), T(118, 134, '⏸ paused in prophase I', 'tr')) +
         g('v on2', T(118, 150, 'many degenerate in childhood', 'tm')) +
         arr(142, 80, 190, 80, 'fl3 ' + cls_on([3, 4, 5], 'dim'), label='meiosis I', lpos=(166, 70)) +
         cell(220, 80, 22, 'n', D([3, 4, 5], 3) + ' cur4', pb=(250, 56, 6)) + T(220, 118, 'Secondary oocyte', 'tm') +
         g(cls_on([3, 4, 5], 'dim'), T(250, 42, '1st polar body', 'tm')) +
         g(cls_on([3, 4], 'v'), T(220, 134, '⏸ paused in metaphase II', 'tr')) +
         g('v on4', arr(220, 146, 220, 170, 'acc flow') + T(220, 184, 'ovulated', 'ta')) +
         arr(246, 80, 298, 80, 'fl5 ' + cls_on([5], 'dim'), label='meiosis II', lpos=(272, 70)) +
         g('v on5', T(272, 104, 'sperm enters', 'tr')) +
         cell(330, 80, 24, 'n', D([5], 5), pb=(362, 56, 5)) + T(330, 118, 'Ovum', 'tm') +
         g(cls_on([5], 'dim'), T(396, 42, '2nd polar body', 'tm', 'end')))
    ticks = [(40, 'Fetal'), (100, 'Birth'), (170, 'Puberty'), (260, 'Each month'), (370, 'Menopause')]
    s += '<path class="an-ln" d="M20,222 H385"/>' + ''.join(f'<path class="an-ln" d="M{x},217 v10"/>' + T(x, 244, l, 'tm') for x, l in ticks)
    for k, x in zip(range(1, 6), (40, 135, 230, 260, 290)):
        s += f'<circle class="v on{k}" cx="{x}" cy="222" r="7" fill="var(--accent)"/>'
    ALL.append(widget('oogenesis', 'og', ['Before birth', 'Childhood', 'Each month', 'Ovulation', 'Fertilization'], [
        '<b>Before birth.</b> Oogonia multiply by mitosis and become primary oocytes in primordial follicles. They start meiosis I and stop in prophase I. At birth the lifetime supply is set.',
        '<b>Childhood.</b> The primary oocytes stay paused, and many of them degenerate.',
        '<b>Each month after puberty.</b> FSH activates a few follicles; in the selected one, meiosis I finishes: a secondary oocyte keeps almost all the cytoplasm, and the first polar body gets almost none.',
        '<b>Ovulation.</b> The secondary oocyte is released while paused in metaphase II.',
        '<b>Fertilization.</b> Only if a sperm enters does meiosis II finish, giving the ovum and a second polar body.'],
        252, s, label='Animation: oogenesis across a lifetime'))

# ================================================================ CH27 9 Ovarian cycle (follicle growth)
def follicles():
    cx, cy = 200, 112
    def ring(n, r, shape):
        o = ''
        for i in range(n):
            a = 2 * math.pi * i / n; x, y = cx + r * math.cos(a), cy + r * math.sin(a); d = math.degrees(a)
            o += shape(x, y, d)
        return o
    flat = lambda x, y, d: f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="7" ry="2.6" transform="rotate({d + 90:.0f} {x:.1f} {y:.1f})" fill="rgba(46,160,67,.35)" stroke="rgba(46,160,67,.8)"/>'
    cube = lambda x, y, d: f'<rect x="{x - 4:.1f}" y="{y - 4:.1f}" width="8" height="8" transform="rotate({d:.0f} {x:.1f} {y:.1f})" fill="rgba(46,160,67,.35)" stroke="rgba(46,160,67,.8)"/>'
    dot = lambda x, y, d: f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.3" fill="rgba(46,160,67,.45)"/>'
    ooc = lambda r, x=cx, y=cy: f'<circle cx="{x}" cy="{y}" r="{r}" fill="rgba(245,166,35,.3)" stroke="rgba(200,120,20,.8)" stroke-width="1.5"/><circle cx="{x}" cy="{y}" r="{r * .3:.0f}" fill="rgba(200,120,20,.45)"/>'
    lab = lambda x1, y1, x2, y2, t, a='start': f'<path class="an-ln" d="M{x1},{y1} L{x2},{y2}" stroke-width="1"/>' + T(x2 + (4 if a == 'start' else -4), y2 + 4, t, 'tm', a)
    st = []
    st.append(ooc(20) + ring(12, 24, flat) + lab(222, 98, 262, 74, 'primary oocyte') + lab(180, 128, 144, 150, 'flat follicle cells', 'end'))
    st.append(ooc(24) + ring(16, 30, cube) + lab(228, 94, 266, 70, 'oocyte grows') + lab(176, 136, 144, 156, 'cuboidal cells', 'end'))
    st.append(f'<circle cx="{cx}" cy="{cy}" r="64" fill="none" stroke="rgba(160,82,45,.7)" stroke-dasharray="4 3"/>' + ring(16, 34, dot) + ring(22, 44, dot) + ring(28, 54, dot) +
              f'<circle cx="{cx}" cy="{cy}" r="28" fill="none" stroke="rgba(139,92,246,.7)" stroke-width="3"/>' + ooc(25) +
              lab(250, 90, 300, 60, 'granulosa cells') + lab(250, 165, 300, 190, 'theca folliculi') + lab(172, 108, 100, 60, 'zona pellucida', 'end'))
    ant = (f'<circle cx="{cx}" cy="{cy}" r="96" fill="rgba(160,82,45,.10)" stroke="rgba(160,82,45,.7)" stroke-dasharray="4 3"/>'
           f'<circle cx="{cx}" cy="{cy}" r="86" fill="rgba(46,160,67,.25)"/><circle cx="{cx}" cy="{cy}" r="74" fill="rgba(66,133,244,.18)"/>'
           f'<path d="M{cx - 60},{cy + 46} Q{cx - 44},{cy + 4} {cx - 20},{cy + 22} Q{cx - 30},{cy + 52} {cx - 52},{cy + 54}Z" fill="rgba(46,160,67,.35)"/>')
    st.append(ant + f'<circle cx="{cx - 30}" cy="{cy + 20}" r="24" fill="rgba(46,160,67,.35)"/><circle cx="{cx - 30}" cy="{cy + 20}" r="19" fill="none" stroke="rgba(139,92,246,.7)" stroke-width="3"/>' + ooc(16, cx - 30, cy + 20) +
              T(cx + 20, cy - 20, 'antrum (fluid)', 'tm') + lab(cx - 46, cy + 34, 60, 214, 'oocyte + corona radiata', 'start') +
              lab(cx + 70, cy + 40, 330, 190, 'granulosa') + lab(cx + 90, cy - 30, 330, 30, 'theca'))
    st.append('<path d="M60,40 Q200,4 340,40" fill="none" stroke="var(--muted)" stroke-width="2"/>' + T(64, 60, 'ovary surface', 'tm', 'start') +
              f'<path d="M150,60 Q150,180 200,180 Q250,180 250,60" fill="rgba(46,160,67,.2)" stroke="rgba(160,82,45,.7)" stroke-dasharray="4 3"/>' +
              '<g class="fo-ov"><circle cx="200" cy="70" r="22" fill="rgba(46,160,67,.35)"/>' + ooc(15, 200, 70) + '</g>' +
              T(290, 110, 'secondary oocyte', 'ta', 'start') + T(290, 126, '+ corona radiata', 'tm', 'start') + T(60, 120, 'LH surge', 'tr'))
    st.append(f'<circle cx="{cx}" cy="{cy}" r="62" fill="rgba(212,160,23,.45)" stroke="rgba(160,110,10,.8)"/>' + T(cx, cy - 8, 'corpus luteum', 'tb') +
              T(cx, cy + 10, 'progesterone +', 'tm') + T(cx, cy + 24, 'some estrogen', 'tm') +
              arr(268, 112, 320, 112, 'acc flow') + '<circle cx="350" cy="112" r="20" fill="var(--panel)" stroke="var(--muted)"/>' + T(350, 150, 'corpus albicans', 'tm') + T(350, 166, '(no pregnancy)', 'tm') +
              T(200, 206, 'With hCG (pregnancy) it keeps working ~3 months', 'tm'))
    st.append('<image href="img/anim/ovarian-follicle-migration.gif" x="0" y="0" width="400" height="230"/>')  # GIF from make_follicle_gif.py
    body = ''.join(g(f'v on{i + 1}', x) for i, x in enumerate(st))
    css = ('#anim-fo .fo-ov{animation:fo-out 2.4s ease-in infinite}'
           '@keyframes fo-out{0%{transform:translate(0,60px);opacity:0}20%{opacity:1}100%{transform:translate(60px,-40px);opacity:0}}')
    ALL.append(widget('ovarian-cycle-follicles', 'fo', ['Primordial', 'Primary', 'Secondary', 'Vesicular', 'Ovulation', 'Corpus luteum', 'Migration'], [
        '<b>Primordial follicle.</b> A primary oocyte wrapped by one layer of flat cells.',
        '<b>Primary follicle.</b> The follicle cells become cuboidal and the oocyte grows.',
        '<b>Secondary follicle.</b> Follicle cells multiply into layers of granulosa cells; the theca folliculi forms outside and the oocyte secretes the zona pellucida.',
        '<b>Vesicular (Graafian) follicle.</b> Fluid merges into a large antrum; the oocyte sits on a stalk inside the corona radiata. The mature follicle bulges from the ovary (about 14 days).',
        '<b>Ovulation.</b> After the LH surge, the wall ruptures and the secondary oocyte leaves with its corona radiata.',
        '<b>Corpus luteum.</b> The ruptured follicle becomes the corpus luteum, which makes progesterone and some estrogen. Without pregnancy it degenerates into the corpus albicans.',
        '<b>Follicle migration (model).</b> A follicle starts in the outer cortex, moves deeper as it grows, then enlarges and moves back toward the surface, where it bulges out and ovulates.'],
        230, body, css=css, label='Animation: follicle development, ovulation and corpus luteum'))

# ================================================================ CH27 10/11 Ovarian + uterine cycle chart
def cycle_chart():
    X = lambda d: 70 + (d - 1) * 320 / 27
    fsh = [(1, 66), (4, 58), (7, 66), (11, 76), (13, 64), (14, 56), (16, 78), (21, 86), (25, 86), (28, 70)]
    lh = [(1, 84), (8, 82), (12, 78), (13.5, 30), (14, 18), (14.6, 30), (16, 80), (21, 86), (28, 86)]
    es = [(1, 176), (6, 168), (10, 140), (12.5, 114), (14, 140), (15.5, 158), (21, 136), (25, 160), (28, 178)]
    pr = [(1, 180), (13, 180), (15, 172), (18, 140), (21, 116), (24, 132), (27, 172), (28, 180)]
    P = lambda pts: smooth([(X(d), y) for d, y in pts])
    bands = [(1, 5), (6, 13), (13.4, 14.6), (15, 28)]
    s = ''
    for k, (a, b) in enumerate(bands, 1):
        s += f'<rect class="v on{k}" x="{X(a) - 5:.0f}" y="4" width="{X(b) - X(a) + 10:.0f}" height="282" rx="6" fill="var(--accent-soft)"/>'
    s += (T(4, 54, 'Pituitary', 'tm', 'start') + T(4, 146, 'Ovarian', 'tm', 'start') + T(4, 160, 'hormones', 'tm', 'start') +
          T(4, 212, 'Ovary', 'tm', 'start') + T(4, 262, 'Uterus', 'tm', 'start') +
          f'<path d="{P(fsh)}" fill="none" stroke="#8b5cf6" stroke-width="2"/>' + f'<path d="{P(lh)}" fill="none" stroke="#e05d5d" stroke-width="2.2"/>' +
          T(X(2), 52, 'FSH', '', 'start', 'style="fill:#8b5cf6;font-weight:600"') + T(X(15), 22, 'LH surge', '', 'start', 'style="fill:#e05d5d;font-weight:600"') +
          f'<path d="{P(es)}" fill="none" stroke="#3b82f6" stroke-width="2"/>' + f'<path d="{P(pr)}" fill="none" stroke="#d4a017" stroke-width="2.2"/>' +
          T(X(7), 128, 'Estrogen', '', 'end', 'style="fill:#3b82f6;font-weight:600"') + T(X(22), 110, 'Progesterone', '', 'start', 'style="fill:#d4a017;font-weight:600"') +
          '<path class="an-ln" d="M70,96 H390 M70,190 H390" stroke-width="1" stroke-dasharray="2 3"/>' +
          T((X(1) + X(13)) / 2, 216, 'Follicle grows', 'tm') + T(X(14), 216, '✸', 'tr') + T((X(15) + X(28)) / 2, 216, 'Corpus luteum', 'tm'))
    endo = [(1, 248), (3, 262), (5, 270), (9, 262), (14, 250), (18, 240), (22, 234), (27, 236), (28, 258)]
    top = smooth([(X(d), y) for d, y in endo])
    s += (f'<path d="{top} L{X(28):.1f},276 L{X(1):.1f},276 Z" fill="rgba(224,93,93,.30)" stroke="rgba(224,93,93,.7)"/>' +
          '<path d="M70,276 H390" stroke="var(--muted)" stroke-width="2"/>' +
          ''.join(f'<path class="an-ln" d="M{X(d):.1f},276 v5"/>' + T(X(d), 296, str(d), 'tm') for d in (1, 5, 14, 28)) + T(56, 296, 'day', 'tm', 'end'))
    caps = ['<b>Days 1–5 · menstrual phase (follicular).</b> Estrogen and progesterone are low, so the stratum functionalis is shed. FSH rises and new follicles start to grow.',
            '<b>Days 6–13 · proliferative phase (follicular).</b> Growing follicles make estrogen (thecal cells make androgens, granulosa cells convert them). Estrogen rebuilds the lining, makes progesterone receptors and thins cervical mucus. Moderate estrogen inhibits FSH and LH.',
            '<b>Day 14 · ovulation.</b> High, sustained estrogen flips to positive feedback → LH surge. Meiosis I finishes, the follicle ruptures, and it becomes the corpus luteum.',
            '<b>Days 15–28 · secretory phase (luteal).</b> The corpus luteum makes progesterone (+ estrogen), which turns the lining secretory and inhibits FSH and LH. Without hCG, the corpus luteum dies, progesterone falls, and menstruation begins.']
    ALL.append(widget('ovarian-uterine-cycle', 'cy', ['Menstrual', 'Proliferative', 'Ovulation', 'Secretory'], caps, 302, s,
                      label='Diagram: hormone levels, ovarian events and endometrium over a 28-day cycle'))

# ================================================================ CH28 1 Fertilization
def fertilization():
    cx, cy = 190, 118
    base = (f'<circle class="fz-zona" cx="{cx}" cy="{cy}" r="58" fill="rgba(139,92,246,.14)" stroke="rgba(139,92,246,.6)" stroke-width="2"/>'
            f'<circle cx="{cx}" cy="{cy}" r="48" fill="rgba(245,166,35,.28)" stroke="rgba(200,120,20,.8)" stroke-width="1.5"/>')
    cor = ''.join(f'<circle cx="{cx + 72 * math.cos(a):.1f}" cy="{cy + 72 * math.sin(a):.1f}" r="8" fill="rgba(46,160,67,.3)" stroke="rgba(46,160,67,.7)"/>'
                  for a in [2 * math.pi * i / 18 for i in range(18)])
    def sperm(x, y, ang, cl=''):
        return (f'<g class="{cl}" transform="translate({x:.1f} {y:.1f}) rotate({ang:.0f})"><ellipse cx="0" cy="0" rx="6" ry="4" fill="var(--panel)" stroke="var(--ink)" stroke-width="1.3"/>'
                f'<path d="M-6,0 q-6,-4 -12,0 q-6,4 -12,0 q-6,-4 -12,0" fill="none" stroke="var(--ink)" stroke-width="1.2"/></g>')
    s = base + g(cls_on([1, 2, 3], 'v'), cor) + g(cls_on([4, 5], 'v'), ''.join(
        f'<circle cx="{cx + 74 * math.cos(a):.1f}" cy="{cy + 74 * math.sin(a):.1f}" r="7" fill="rgba(46,160,67,.12)"/>' for a in [2 * math.pi * i / 18 for i in range(18)]))
    s += ''.join(f'<path class="an-ln" d="M{a},{b} L{c},{d}" stroke-width="1"/>' for a, b, c, d in [(296, 36, 252, 66), (296, 54, 240, 86), (296, 72, 230, 98)]) + T(300, 40, 'corona radiata', 'tm', 'start') + T(300, 58, 'zona pellucida', 'tm', 'start') + T(300, 76, 'oocyte', 'tm', 'start')
    # 1 approach
    s += g('v on1', '<g class="fz-in">' + sperm(60, 100, 0) + sperm(40, 140, -10) + sperm(70, 175, -25) + '</g>' + T(200, 214, 'hyaluronidase helps sperm slip between corona cells', 'ta'))
    # 2 acrosomal reaction
    pts = [(math.radians(a)) for a in (150, 180, 210, 235)]
    s += g('v on2', ''.join(sperm(cx + 64 * math.cos(a), cy + 64 * math.sin(a), math.degrees(a) + 180) +
                            f'<circle class="fz-burst" cx="{cx + 57 * math.cos(a):.1f}" cy="{cy + 57 * math.sin(a):.1f}" r="6" fill="rgba(224,93,93,.5)"/>' for a in pts) +
           T(200, 214, 'Ca²⁺ in → acrosomal enzymes digest holes in the zona', 'ta'))
    # 3 binding & fusion
    a = math.radians(180)
    s += g('v on3', sperm(cx - 52, cy, 0, 'fz-fuse') + sperm(cx + 64 * math.cos(2.6), cy + 64 * math.sin(2.6), math.degrees(2.6) + 180) +
           T(200, 214, 'one sperm binds receptors → membranes fuse', 'ta'))
    # 4 block
    s += g('v on4', f'<circle cx="{cx}" cy="{cy}" r="58" fill="none" stroke="rgba(139,92,246,.95)" stroke-width="5"/>' +
           ''.join(f'<circle class="fz-cg" cx="{cx + 42 * math.cos(t):.1f}" cy="{cy + 42 * math.sin(t):.1f}" r="3" fill="rgba(224,93,93,.8)"/>' for t in [2 * math.pi * i / 14 for i in range(14)]) +
           '<g class="fz-away">' + sperm(cx + 66 * math.cos(2.6), cy + 66 * math.sin(2.6), math.degrees(2.6) + 180) + sperm(cx + 66 * math.cos(3.8), cy + 66 * math.sin(3.8), math.degrees(3.8) + 180) + '</g>' +
           T(200, 214, 'Ca²⁺ → cortical reaction: zona hardens, other sperm detach', 'tr'))
    # 5 zygote
    s += g('v on5', f'<circle class="fz-pn1" cx="{cx - 14}" cy="{cy}" r="11" fill="rgba(66,133,244,.4)" stroke="rgba(66,133,244,.9)"/>'
                    f'<circle class="fz-pn2" cx="{cx + 14}" cy="{cy}" r="11" fill="rgba(224,93,93,.35)" stroke="rgba(224,93,93,.9)"/>'
                    f'<circle cx="{cx + 30}" cy="{cy - 52}" r="5" fill="var(--panel)" stroke="var(--muted)"/>' + T(cx + 20, cy - 64, '2nd polar body', 'tm', 'end') +
                    T(200, 214, 'meiosis II finishes → pronuclei meet → zygote', 'ta'))
    css = ('#anim-fz .fz-in{animation:fz-in 2.6s ease-in-out infinite}@keyframes fz-in{0%{transform:translateX(-20px);opacity:0}25%{opacity:1}100%{transform:translateX(40px);opacity:.2}}'
           '#anim-fz .fz-burst{animation:an-pulse 1s ease-in-out infinite}'
           '#anim-fz .fz-cg{animation:fz-cg 1.6s ease-out infinite;transform-box:fill-box;transform-origin:center}@keyframes fz-cg{0%{transform:scale(1);opacity:1}100%{transform:scale(2.6);opacity:0}}'
           '#anim-fz .fz-away{animation:fz-away 2s ease-out infinite}@keyframes fz-away{0%{transform:translateX(0);opacity:1}100%{transform:translateX(-30px);opacity:0}}'
           '#anim-fz .fz-pn1{animation:fz-a 2.4s ease-in-out infinite alternate}#anim-fz .fz-pn2{animation:fz-b 2.4s ease-in-out infinite alternate}'
           '@keyframes fz-a{from{transform:translateX(-14px)}to{transform:translateX(0)}}@keyframes fz-b{from{transform:translateX(14px)}to{transform:translateX(0)}}')
    ALL.append(widget('fertilization', 'fz', ['1 Approach', '2 Acrosomal reaction', '3 Binding & fusion', '4 Block to polyspermy', '5 Zygote'], [
        '<b>Approach.</b> Capacitated sperm weave past the granulosa cells of the corona radiata, helped by surface enzymes (hyaluronidase).',
        '<b>Acrosomal reaction.</b> Binding to zona receptors opens Ca²⁺ channels; acrosomal enzymes from many sperm digest holes through the zona pellucida.',
        '<b>Binding and fusion.</b> One sperm binds the oocyte membrane receptors; the membranes fuse and the sperm contents enter.',
        '<b>Block to polyspermy.</b> The oocyte sheds its remaining receptors (membrane block), and Ca²⁺ triggers the cortical reaction: the zona hardens and other sperm detach (zona reaction).',
        '<b>Zygote.</b> The oocyte finishes meiosis II (second polar body); the two pronuclei approach and their chromosomes combine.'],
        226, s, css=css, label='Animation: steps of fertilization'))

# ================================================================ CH28 2 Cleavage
def cleavage():
    # tube and uterus
    s = ('<ellipse cx="34" cy="70" rx="24" ry="16" fill="rgba(245,166,35,.2)" stroke="var(--muted)"/>' + T(34, 100, 'ovary', 'tm') +
         '<path d="M62,52 C120,20 200,30 280,58" fill="none" stroke="rgba(224,93,93,.5)" stroke-width="12" stroke-linecap="round"/>' +
         '<path d="M276,40 Q390,30 380,80 Q370,140 330,150 Q290,140 282,80 Z" fill="rgba(224,93,93,.18)" stroke="rgba(224,93,93,.6)"/>' +
         T(120, 22, 'uterine tube', 'tm') + T(345, 168, 'uterus', 'tm'))
    pos = [(100, 37), (160, 33), (240, 45), (318, 90), (350, 128)]
    for k, (x, y) in enumerate(pos, 1):
        s += f'<circle class="v on{k}" cx="{x}" cy="{y}" r="6" fill="var(--accent)"/>'
    cx, cy = 150, 192
    zona = f'<circle cx="{cx}" cy="{cy}" r="40" fill="none" stroke="rgba(139,92,246,.6)" stroke-width="3"/>'
    c = lambda x, y, r: f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="rgba(245,166,35,.28)" stroke="rgba(200,120,20,.8)"/>'
    st = [zona + c(cx, cy, 34) + f'<circle cx="{cx}" cy="{cy}" r="9" fill="rgba(200,120,20,.45)"/>',
          zona + c(cx - 17, cy, 17) + c(cx + 17, cy, 17),
          zona + ''.join(c(cx + r * math.cos(a), cy + r * math.sin(a), 9) for r, n in [(0, 1), (14, 6), (27, 10)] for a in [2 * math.pi * i / n for i in range(n)]),
          f'<circle cx="{cx}" cy="{cy}" r="40" fill="rgba(66,133,244,.10)"/>' + ''.join(c(cx + 36 * math.cos(a), cy + 36 * math.sin(a), 5.5) for a in [2 * math.pi * i / 22 for i in range(22)]) +
          ''.join(c(cx + dx, cy - 22 + dy, 7) for dx, dy in [(-12, 0), (0, -4), (12, 0), (-6, 9), (6, 9)]) +
          f'<path class="an-ln" d="M{cx + 40},{cy - 10} L{cx + 70},{cy - 30}" stroke-width="1"/>' + T(cx + 74, cy - 26, 'trophoblast', 'tm', 'start') +
          f'<path class="an-ln" d="M{cx + 12},{cy - 22} L{cx + 70},{cy - 6}" stroke-width="1"/>' + T(cx + 74, cy - 2, 'inner cell mass', 'tm', 'start') +
          T(cx, cy + 18, 'cavity', 'tm'),
          '<path d="M40,214 Q150,198 260,214 L260,236 L40,236Z" fill="rgba(224,93,93,.22)" stroke="rgba(224,93,93,.6)"/>' + T(286, 230, 'endometrium', 'tm', 'start') +
          f'<g transform="translate(0 6)"><circle cx="{cx}" cy="{cy}" r="34" fill="rgba(66,133,244,.10)" stroke="rgba(200,120,20,.8)"/>' +
          ''.join(c(cx + dx, cy + 14 + dy, 6) for dx, dy in [(-10, 0), (0, 4), (10, 0)]) +
          f'<path d="M{cx - 30},{cy + 18} q-4,14 4,22 M{cx},{cy + 34} v14 M{cx + 30},{cy + 18} q4,14 -4,22" stroke="rgba(200,120,20,.9)" stroke-width="2" fill="none"/></g>' +
          T(cx + 50, cy - 10, 'trophoblast invades', 'tm', 'start')]
    times = ['Zygote (day 0)', '2 blastomeres · ~24–36 h', 'Morula · ~72 h, 16+ cells', 'Blastocyst · day 4–5, ~100 cells', 'Implantation · ~day 7']
    for k, (x, t) in enumerate(zip(st, times), 1):
        s += g(f'v on{k}', x + T(20, 132, t, 'ta', 'start'))
    ALL.append(widget('cleavage', 'cl', ['Zygote', '2 cells', 'Morula', 'Blastocyst', 'Implantation'], [
        '<b>Zygote.</b> Fertilization happens in the uterine tube. Cleavage begins: mitosis without growth, so cells get smaller each division.',
        '<b>Two blastomeres.</b> The first division comes about 24–36 hours after fertilization, while peristalsis and cilia move the embryo along.',
        '<b>Morula.</b> By about 72 hours, a berry-shaped ball of 16 or more cells reaches the uterus.',
        '<b>Blastocyst.</b> Fluid fills a cavity; the outer trophoblast will help form the placenta and chorion, and the inner cell mass becomes the embryonic disc. It floats free for 2–3 days.',
        '<b>Implantation.</b> Around day 7 the trophoblast attaches to the endometrium and invades it.'],
        248, s, label='Animation: cleavage from zygote to implantation'))

# ================================================================ CH28 4 Extraembryonic membranes
def membranes():
    s = ('<g class="an-box cur4"><path class="sh" d="M200,14 C320,14 360,90 350,140 C340,200 280,232 200,232 C120,232 50,200 50,124 C50,60 100,14 200,14Z"/></g>' +
         ''.join(f'<path d="M{54 - abs(i - 3) * 1.5:.0f},{78 + 14 * i} h-14" stroke="rgba(160,82,45,.7)" stroke-width="2.5" stroke-linecap="round"/><circle cx="{38 - abs(i - 3) * 1.5:.0f}" cy="{78 + 14 * i}" r="3.5" fill="rgba(160,82,45,.5)"/>' for i in range(7)) +
         '<g class="an-box cur1"><ellipse cx="220" cy="98" rx="74" ry="56"/></g>' +
         '<path d="M190,70 C230,50 270,80 258,112 C250,132 224,134 214,122 C232,120 240,100 226,88 C214,78 196,88 190,70Z" fill="rgba(245,166,35,.45)" stroke="rgba(200,120,20,.9)"/>' +
         '<path d="M214,126 C200,150 150,160 82,138" fill="none" stroke="rgba(160,82,45,.8)" stroke-width="6"/>' +
         '<g class="an-box cur2"><circle cx="232" cy="182" r="22"/></g><path d="M222,128 L228,160" stroke="rgba(160,82,45,.8)" stroke-width="3"/>' +
         '<g class="an-box cur3"><ellipse cx="168" cy="158" rx="16" ry="9"/></g>' +
         T(226, 30, 'amnion', 'tm', 'start') + T(262, 190, 'yolk sac', 'tm', 'start') + T(112, 186, 'allantois', 'tm') +
         T(330, 30, 'chorion', 'tm', 'start') + T(8, 50, 'chorionic villi', 'tm', 'start') + T(220, 104, 'embryo', 'tm') + T(120, 128, 'cord', 'tm'))
    ALL.append(widget('extraembryonic-membranes', 'em', ['Amnion', 'Yolk sac', 'Allantois', 'Chorion'], [
        '<b>Amnion.</b> A fluid-filled sac around the embryo: cushions it, keeps temperature steady, allows movement and keeps body parts from fusing.',
        '<b>Yolk sac.</b> Hangs from the ventral surface of the embryo; forms part of the digestive tube and makes the earliest blood cells and vessels.',
        '<b>Allantois.</b> A small outpocket at the caudal end of the yolk sac; it is the base of the umbilical cord and becomes part of the urinary bladder.',
        '<b>Chorion.</b> Trophoblast + mesoderm; it encloses everything, grows chorionic villi that form the placenta, and secretes hCG.'],
        240, s, label='Diagram: the four extraembryonic membranes'))

# ================================================================ CH28 6 Labor
def labor():
    prep = (box(10, 10, 120, 40, 'Fetal adrenal\nhormones ↑') + arr(130, 30, 158, 30, 'acc flow') + box(160, 10, 230, 40, 'Placenta releases\nlots of estrogen', 'cur1') +
            arr(220, 50, 80, 86, 'acc flow') + arr(275, 50, 205, 86, 'acc flow') + arr(330, 50, 330, 86, 'acc flow') +
            box(10, 88, 130, 44, 'Oxytocin receptors\nin myometrium') + box(150, 88, 110, 44, 'Gap junctions\nlink muscle') + box(270, 88, 120, 44, 'Overrides\nprogesterone') +
            arr(200, 132, 200, 160, 'acc flow') + box(70, 162, 260, 36, 'Irritable uterus: Braxton Hicks contractions') +
            box(70, 216, 260, 36, 'Surfactant protein A (fetal lungs)\n→ softens the cervix'))
    loop = (box(135, 8, 130, 40, 'Head stretches\nthe cervix', 'cur2') + box(265, 108, 130, 40, 'Signals to the\nhypothalamus') +
            box(135, 208, 130, 40, 'Posterior pituitary\nreleases oxytocin', 'cur2') + box(5, 108, 130, 40, 'Stronger uterine\ncontractions', 'cur2') +
            arr(265, 28, 328, 106, 'acc flow', ctrl=(330, 28)) + arr(330, 148, 267, 228, 'acc flow', ctrl=(330, 228)) +
            arr(135, 228, 70, 150, 'acc flow', ctrl=(70, 228)) + arr(70, 108, 133, 28, 'acc flow', ctrl=(70, 28)) +
            T(48, 168, '+ prostaglandins', 'tm', 'start') + T(48, 182, '(placenta)', 'tm', 'start') +
            '<g class="lb-c">' + T(200, 124, 'Positive feedback', 'tb') + T(200, 140, 'until the baby is born', 'tm') + '</g>')
    css = '#anim-lb .lb-c{animation:an-pulse 1.6s ease-in-out infinite}'
    ALL.append(widget('labor', 'lb', ['Getting ready', 'Positive feedback'], [
        '<b>Getting ready.</b> Rising fetal adrenal hormones make the placenta release large amounts of estrogen, which adds oxytocin receptors and gap junctions to the myometrium and overrides progesterone — the uterus becomes irritable (Braxton Hicks). Surfactant protein A helps soften the cervix.',
        '<b>Positive feedback.</b> Fetal oxytocin makes the placenta release prostaglandins. Contractions push the head against the cervix; the stretch signals the hypothalamus, oxytocin is released, and contractions get stronger — until birth ends the loop.'],
        258, g('v on1', prep) + g('v on2', loop), css=css, label='Animation: how labor starts and its positive feedback loop'))

# ================================================================ CH28 7 Lactation
def lactation():
    L, R = lambda: 'dim on1 on3 cur1', lambda: 'dim on2 on3 cur2'
    s = (box(10, 10, 115, 40, 'Baby suckles') + arr(125, 30, 140, 30, 'acc flow') + box(142, 10, 116, 40, 'Nipple\nmechanoreceptors') +
         arr(258, 30, 273, 30, 'acc flow') + box(275, 10, 115, 40, 'Hypothalamus') +
         arr(300, 50, 110, 94, 'fl1 fl3 ' + 'dim on1 on3', ctrl=(200, 60)) + arr(332, 50, 300, 94, 'fl2 fl3 dim on2 on3') +
         box(20, 96, 175, 40, 'PRF → anterior\npituitary', L()) + box(210, 96, 180, 40, 'Oxytocin → posterior\npituitary', R()) +
         arr(107, 136, 107, 160, 'fl1 fl3 dim on1 on3') + arr(300, 136, 300, 160, 'fl2 fl3 dim on2 on3') +
         box(20, 162, 175, 40, 'Prolactin → alveolar\ngland cells', L()) + box(210, 162, 180, 40, 'Myoepithelial cells\ncontract', R()) +
         arr(107, 202, 107, 222, 'fl1 fl3 dim on1 on3') + arr(300, 202, 300, 222, 'fl2 fl3 dim on2 on3') +
         box(20, 224, 175, 32, 'Milk is made', L()) + box(210, 224, 180, 32, 'Milk is ejected (let-down)', R()) +
         g('dim on2 on3', T(300, 272, 'also: uterus contracts back to size', 'tm')))
    ALL.append(widget('lactation', 'lc', ['Milk production', 'Milk ejection', 'Both reflexes'], [
        '<b>Production.</b> Suckling sends impulses to the hypothalamus → PRFs → the anterior pituitary releases prolactin → alveolar cells make milk. Without suckling, prolactin falls and milk stops.',
        '<b>Ejection (let-down).</b> The same impulses release oxytocin from the posterior pituitary → myoepithelial cells around the alveoli contract and squeeze milk out. Oxytocin also helps the uterus shrink.',
        '<b>One stimulus, two reflexes.</b> Prolactin = PROduce (anterior pituitary); oxytocin = Out (posterior pituitary).'],
        280, s, label='Animation: the two suckling reflexes of lactation'))

if __name__ == '__main__':
    open(os.path.join(OUT, 'anim.css'), 'w', encoding='utf-8').write(shared_css())
    for f in (compartments, water_loops, sodium, acid_base, spermatogenesis, hpg_male, oogenesis, follicles, cycle_chart,
              fertilization, cleavage, membranes, labor, lactation):
        f()
    print('written:', ', '.join(ALL))
