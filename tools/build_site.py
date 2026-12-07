#!/usr/bin/env python3
"""Build the AP2 review site (index.html) from the concept notes in the AP vault.

Reads  <AP>/output/concepts/Exam <N>/CH<NN> <Title>/<order>_<Concept>.md
       (format: AP/claude/question-format.md)
Writes index.html in the repo root (one page, data embedded; standard library only).

Published: concept name (and `short` from frontmatter for menus), In Depth (Markdown subset, without
callouts and %% comments), Key Points, questions
(stem, options, answer, explanation), flashcards (`## Flashcards`, one `front::back` per line),
lab photo practice (`## Lab Terms` table; photos in img/lab/, size read from the WebP header).
Not published: Textbook Details, Source links, status, and questions with `verified: flagged`.

Usage:  python3 tools/build_site.py [--ap PATH]
"""
import argparse, html, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
DEFAULT_AP = os.path.expanduser('~/Library/CloudStorage/OneDrive-montgomerycollege.edu/Obsidian/AP')

TITLE = 'Anatomy & Physiology Review'          # site title (shown with a beta tag)
BETA = 'beta'
CHAPTER_SHORT = {26: 'Fluid & Acid-Base Balance', 27: 'Reproductive System', 28: 'Pregnancy & Development'}   # chapter number -> short name for menus, e.g. {26: 'Fluid & Acid-Base Balance'}
EXAMS = [1, 2, 3, 4]          # top bar order; exams without notes are hidden


def inline(s):
    """Markdown inline -> safe HTML: **bold**, *italic*; everything else escaped."""
    s = html.escape(s, quote=False)
    s = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s)
    s = re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])', r'<i>\1</i>', s)
    s = re.sub(r'\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|([^\]]+))?\]\]', lambda m: m.group(2) or m.group(1), s)
    return s


def md_block(text):
    """Small Markdown subset for the In Depth section -> HTML: ### headings, nested - / 1. lists,
    | tables |, paragraphs. Callout lines (>) and Obsidian %% comments %% are dropped, except
    %% anim: <name> %%, which embeds tools/anim/<name>.html (CSS-only animation)."""
    text = re.sub(r'%%\s*anim:\s*([\w-]+)\s*%%', r'@@ANIM:\1@@', text)   # animation marker -> tools/anim/<name>.html
    hook = ''   # "### Memory hook(s)" -> a tips box at the end (user 2026-12-06 22:28)
    m = re.search(r'^### (Memory hooks?)\s*\n(.*?)(?=^### |\Z)', text, re.S | re.M)
    if m:
        items = [re.sub(r'^\s*[-*]\s+', '', l).strip() for l in m.group(2).splitlines() if l.strip() and not l.strip().startswith('%%')]
        hook = '<div class="hook"><div class="hlab">%s</div>%s</div>' % (m.group(1), ''.join('<p>%s</p>' % inline(x) for x in items))
        text = text[:m.start()] + text[m.end():]
    text = re.sub(r'%%.*?%%', '', text, flags=re.S)
    lines = [l.rstrip() for l in text.splitlines() if not l.lstrip().startswith('>')]
    out, stack, i = [], [], 0          # stack of (indent, tag)
    def close(to=-1):
        while stack and stack[-1][0] > to:
            out.append('</li></%s>' % stack.pop()[1])
    while i < len(lines):
        l = lines[i]
        if not l.strip():
            i += 1; continue
        m = re.match(r'^(\s*)([-*]|\d+\.)\s+(.*)$', l)
        if m:
            ind, tag = len(m.group(1)), ('ol' if m.group(2)[0].isdigit() else 'ul')
            if stack and stack[-1][0] == ind and stack[-1][1] != tag:
                close(ind - 1)
            if not stack or ind > stack[-1][0]:
                out.append('<%s><li>' % tag); stack.append((ind, tag))
            else:
                close(ind); out.append('</li><li>')
            out.append(inline(m.group(3))); i += 1; continue
        close()
        a = re.fullmatch(r'\s*@@ANIM:([\w-]+)@@\s*', l)
        if a:
            f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'anim', a.group(1) + '.html')
            if os.path.exists(f):
                out.append(open(f, encoding='utf-8').read())
            else:
                print('WARNING: missing animation', f)
            i += 1; continue
        if l.startswith('### '):
            out.append('<h3>%s</h3>' % inline(l[4:].strip())); i += 1; continue
        if l.lstrip().startswith('|'):
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith('|'):
                cells = [c.strip().replace('\\|', '|') for c in re.split(r'(?<!\\)\|', lines[i].strip().strip('|'))]   # \| inside [[link\|alias]] is not a cell break
                if not all(re.fullmatch(r':?-{2,}:?', c) for c in cells if c):
                    rows.append(cells)
                i += 1
            if rows:
                h = '<div class="tscroll"><table class="md"><thead><tr>' + ''.join('<th>%s</th>' % inline(c) for c in rows[0]) + '</tr></thead><tbody>'
                h += ''.join('<tr>' + ''.join('<td>%s</td>' % inline(c) for c in r) + '</tr>' for r in rows[1:])
                out.append(h + '</tbody></table></div>')
            continue
        out.append('<p>%s</p>' % inline(l.strip())); i += 1
    close()
    return ''.join(out) + hook


def frontmatter(text):
    m = re.match(r'---\n(.*?)\n---\n', text, re.S)
    if not m:
        return {}, text
    fm = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(':')
        v = v.strip()
        if v.startswith('['):
            try:
                v = json.loads(v)
            except ValueError:
                v = [x.strip().strip('"\'') for x in v.strip('[]').split(',') if x.strip()]
        else:
            v = v.strip('"\'')
        fm[k.strip()] = v
    return fm, text[m.end():]


def section(body, name):
    m = re.search(r'^## ' + re.escape(name) + r'\s*\n(.*?)(?=^## |\Z)', body, re.S | re.M)
    return m.group(1) if m else ''


def parse_questions(block, path):
    qs, skipped = [], []
    for part in re.split(r'^### Q\d+\s*$', block, flags=re.M)[1:]:
        meta = dict(re.findall(r'^- (\w+):\s*(.*?)\s*$', part, re.M))
        rest = re.sub(r'^- \w+:.*$', '', part, flags=re.M).strip()
        ans = re.search(r'^\*\*Answer:\*\*\s*([A-D])', rest, re.M)
        exp = re.search(r'^\*\*Explanation:\*\*\s*(.+?)\s*$', rest, re.M)
        head = re.split(r'^\*\*Answer:\*\*', rest, flags=re.M)[0].strip()
        opts = re.findall(r'^([A-D])\.\s*(.+?)\s*$', head, re.M)
        stem = re.split(r'^A\.\s', head, flags=re.M)[0].strip()
        qid = meta.get('id', '?')
        if meta.get('verified') == 'flagged':
            skipped.append(qid); continue
        if meta.get('type', 'mc') != 'mc' or len(opts) != 4 or not ans or not stem:
            print(f'  ! skipped malformed question {qid} in {os.path.basename(path)}', file=sys.stderr)
            skipped.append(qid); continue
        qs.append({'id': qid, 'lv': int(meta.get('difficulty', 0) or 0), 'q': inline(stem),
                   'opts': [[k, inline(t)] for k, t in opts], 'a': ans.group(1),
                   'exp': inline(exp.group(1)) if exp else ''})
    return qs, skipped


LAB_DIR = os.path.join(REPO, 'img', 'lab')


def webp_size(path):
    """Width and height of a WebP file (standard library only)."""
    b = open(path, 'rb').read(40)
    if b[:4] != b'RIFF' or b[8:12] != b'WEBP':
        raise ValueError('not a WebP file: ' + path)
    kind = b[12:16]
    if kind == b'VP8X':
        return 1 + int.from_bytes(b[24:27], 'little'), 1 + int.from_bytes(b[27:30], 'little')
    if kind == b'VP8L':
        n = int.from_bytes(b[21:25], 'little')
        return (n & 0x3FFF) + 1, ((n >> 14) & 0x3FFF) + 1
    return int.from_bytes(b[26:28], 'little') & 0x3FFF, int.from_bytes(b[28:30], 'little') & 0x3FFF   # VP8 (lossy)


def norm(s):
    """Answer key: lower case, letters and digits only, single spaces (spelling still counts).
    Same rule as labKey() in site_template.html."""
    s = s.lower().replace("'", '').replace('’', '')
    return ' '.join(re.sub(r'[^a-z0-9]+', ' ', s).split())


def parse_lab(block, path):
    """`## Lab Terms` table -> [{img, w, h, items: [{q, a, ok}]}], one entry per photo, in note order.
    Columns: Photo | Source | Arrow | Question | Answer | Also accepted (";"-separated)."""
    photos = {}
    for line in block.splitlines():
        if not line.lstrip().startswith('|'):
            continue
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) < 5 or cells[0] in ('Photo', '') or set(cells[0]) <= set('-: '):
            continue
        img, _src, arrow, q, a = cells[:5]
        alt = cells[5] if len(cells) > 5 else ''
        f = os.path.join(LAB_DIR, img)
        if not os.path.exists(f):
            print(f'  ! lab photo missing: img/lab/{img} ({os.path.basename(path)})', file=sys.stderr)
            continue
        if img not in photos:
            w, h = webp_size(f)
            photos[img] = {'img': 'img/lab/' + img, 'w': w, 'h': h, 'items': []}
        it = photos[img]['items']
        if int(arrow) != len(it) + 1:
            print(f'  ! lab arrows out of order: {img} arrow {arrow} ({os.path.basename(path)})', file=sys.stderr)
        ok = [norm(a)] + [norm(x) for x in alt.split(';') if x.strip()]
        it.append({'q': inline(q), 'a': html.escape(a), 'ok': list(dict.fromkeys(ok))})
    return list(photos.values())


def read_vault(ap):
    root = os.path.join(ap, 'output', 'concepts')
    exams, flagged = {}, []
    for ed in sorted(os.listdir(root)):
        m = re.match(r'Exam (\d+)$', ed)
        if not m:
            continue
        en = int(m.group(1))
        chapters = []
        for cd in sorted(os.listdir(os.path.join(root, ed))):
            cm = re.match(r'CH(\d+)\s+(.+)$', cd)
            if not cm:
                continue
            concepts = []
            for fn in os.listdir(os.path.join(root, ed, cd)):
                fm_ = re.match(r'(\d+)_(.+)\.md$', fn)
                if not fm_:
                    continue
                path = os.path.join(root, ed, cd, fn)
                fm, body = frontmatter(open(path, encoding='utf-8').read())
                points = [inline(l[2:].strip()) for l in section(body, 'Key Points').splitlines() if l.startswith('- ')]
                depth = md_block(section(body, 'In Depth'))
                qs, skip = parse_questions(section(body, 'Questions'), path)
                cards = [[inline(a.strip()), inline(b.strip())] for a, _, b in
                         (l.partition('::') for l in section(body, 'Flashcards').splitlines()) if _ and a.strip() and b.strip()]
                flagged += skip
                lab = parse_lab(section(body, 'Lab Terms'), path)
                concepts.append({'order': int(fm_.group(1)), 'name': fm.get('concept') or fm_.group(2),
                                 'short': fm.get('short') or '', 'lec': fm.get('scope') == 'lecture-only', 'aliases': fm.get('aliases') or [], 'points': points, 'depth': depth, 'qs': qs, 'cards': cards, 'lab': lab})
            concepts.sort(key=lambda c: c['order'])
            chapters.append({'num': int(cm.group(1)), 'title': cm.group(2), 'short': CHAPTER_SHORT.get(int(cm.group(1)), ''), 'concepts': concepts})
        chapters.sort(key=lambda c: c['num'])
        exams[en] = chapters
    return exams, flagged


def main():
    ap_ = argparse.ArgumentParser()
    ap_.add_argument('--ap', default=DEFAULT_AP, help='path to the Obsidian AP vault')
    a = ap_.parse_args()
    exams, flagged = read_vault(a.ap)
    data = {'title': TITLE, 'beta': BETA,
            'exams': [{'n': n, 'chapters': exams.get(n, [])} for n in EXAMS]}
    tpl = open(os.path.join(HERE, 'site_template.html'), encoding='utf-8').read()
    js = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    css = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'anim', 'anim.css')   # shared animation styles
    if os.path.exists(css):
        tpl = tpl.replace('/* __ANIM_CSS__ (tools/anim/anim.css, inserted by build_site.py) */', open(css, encoding='utf-8').read())
    out = tpl.replace('__DATA__', js).replace('__PAGETITLE__', TITLE)
    open(os.path.join(REPO, 'index.html'), 'w', encoding='utf-8').write(out)
    nq = sum(len(c['qs']) for ch in exams.values() for x in ch for c in x['concepts'])
    nc = sum(len(x['concepts']) for ch in exams.values() for x in ch)
    nf = sum(len(c['cards']) for ch in exams.values() for x in ch for c in x['concepts'])
    lp = [p for ch in exams.values() for x in ch for c in x['concepts'] for p in c['lab']]
    nb = sum(len(p['items']) for p in lp)
    print(f'index.html: {nc} concepts, {nq} questions, {nf} flashcards, {len(lp)} lab photos ({nb} blanks); not published (flagged): {len(flagged)} {flagged}')


if __name__ == '__main__':
    main()
