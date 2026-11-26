#!/usr/bin/env python3
# source_check.py 1.0.0
"""Check that an acquired snapshot is the whole source, not a cut copy.

Usage:
  source_check.py transcript FILE [--duration SECONDS|MM:SS|HH:MM:SS]
  source_check.py text FILE [--words N]
  source_check.py refs FILE [--self URL]

Verdict on the last line: VERDICT: complete | partial | unverified
Exit code: 0 complete, 1 partial, 2 unverified (nothing to compare with).

refs lists every outbound reference in a snapshot (links in Markdown or HTML,
bare URLs) with the sentence around it, so that none is missed. It gives a
guess for each: "relied-on" (the sentence hands a claim, method or tool to
the target: "see", "details in", "built on", "part 2"...), "context", or
"ignore" (share buttons, sign-up, the author's own profile, the source
itself). The guess is a help. The agent decides. Exit code is always 0.

transcript: reads a .vtt or .srt file. Compares the end of the last cue with
the length of the video. A video of the length D is whole when the last cue
ends no more than max(30 s, 2 % of D) before D, and no gap between two cues
is longer than max(120 s, 10 % of D).
text: reads an article or page saved as text or Markdown. It looks for signs
of a cut (the text ends in the middle of a sentence, or ends with a cut
marker). If you give the expected length with --words (the page often says
it), it needs at least 85 % of that length.
"""
import argparse, re, sys

TS = re.compile(r'(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})')
CUT_MARKERS = ('[truncated]', '[cut]', '[...]', '(truncated)', 'read more', 'continue reading', 'show more')


def seconds(text):
    """'90', '1:30' or '1:02:03' -> seconds."""
    parts = [float(p) for p in text.split(':')]
    total = 0.0
    for p in parts:
        total = total * 60 + p
    return total


def cues(path):
    """Return a list of (start, end) in seconds for every cue of a VTT or SRT file."""
    out = []
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            if '-->' not in line:
                continue
            left, right = line.split('-->', 1)
            a, b = TS.search(left), TS.search(right)
            if not (a and b):
                continue
            def conv(m):
                h, mi, s, ms = m.groups()
                return int(h or 0) * 3600 + int(mi) * 60 + int(s) + int(ms.ljust(3, '0')) / 1000
            out.append((conv(a), conv(b)))
    return out


def check_transcript(path, duration):
    c = cues(path)
    if not c:
        print('no cues found in', path)
        return 'partial'
    last_end = max(e for _, e in c)
    c_sorted = sorted(c)
    max_gap, gap_at = 0.0, 0.0
    for (s1, e1), (s2, _) in zip(c_sorted, c_sorted[1:]):
        if s2 - e1 > max_gap:
            max_gap, gap_at = s2 - e1, e1
    print('cues: %d, first start %.0f s, last end %.0f s (%s)' % (len(c), c_sorted[0][0], last_end, fmt(last_end)))
    print('longest gap between cues: %.0f s at %s' % (max_gap, fmt(gap_at)))
    if duration is None:
        print('no --duration given: cannot compare the end with the length of the video')
        return 'unverified'
    tol_end = max(30.0, 0.02 * duration)
    tol_gap = max(120.0, 0.10 * duration)
    missing = duration - last_end
    print('video length %.0f s (%s); missing at the end: %.0f s (limit %.0f s)' % (duration, fmt(duration), missing, tol_end))
    if missing > tol_end:
        print('PARTIAL: the transcript ends %s before the end of the video' % fmt(missing))
        return 'partial'
    if max_gap > tol_gap:
        print('PARTIAL: a gap of %s inside the transcript, at %s' % (fmt(max_gap), fmt(gap_at)))
        return 'partial'
    return 'complete'


def check_text(path, words):
    with open(path, encoding='utf-8', errors='replace') as f:
        t = f.read().rstrip()
    n = len(re.findall(r"\w+(?:['’-]\w+)*", t))
    tail = t[-200:].lower()
    print('words: %d' % n)
    if not t:
        print('PARTIAL: the file is empty')
        return 'partial'
    for m in CUT_MARKERS:
        if m in tail:
            print('PARTIAL: the text ends with a cut marker: %r' % m)
            return 'partial'
    last_line = t.splitlines()[-1].strip()
    ends_ok = bool(re.search(r'[.!?:;)\]"”’\'`>|*_-]\s*$', last_line)) or last_line.startswith(('#', '```', '|', '-', '*', '!['))
    if re.search(r'https?://\S+$', last_line):
        ends_ok = True   # a line that ends in a link is a whole line, not a cut sentence
    if not ends_ok:
        print('PARTIAL: the text ends in the middle of a sentence: ...%s' % last_line[-80:])
        return 'partial'
    if words:
        print('expected about %d words; found %d (%.0f %%)' % (words, n, 100.0 * n / words))
        if n < 0.85 * words:
            print('PARTIAL: less than 85 %% of the expected length')
            return 'partial'
        return 'complete'
    print('no --words given: the end looks whole, but the length is not compared with the source')
    return 'unverified'


URL = re.compile(r"https?://[^\s)\]>\"'<]+")
MD_LINK = re.compile(r"\[([^\]]{1,200})\]\((https?://[^\s)]+)\)")
HTML_LINK = re.compile(r"<a\s[^>]*href=[\"'](https?://[^\"']+)[\"'][^>]*>(.*?)</a>", re.I | re.S)
RELIED = re.compile(
    r"\b(see|details?|more (in|on|about)|full (guide|write-?up|post|article|thread|version|list)|"
    r"i (wrote|described|explain|cover|covered|built|made|open-?sourced)|wrote up|part (\d+|one|two|three)|"
    r"built (on|with)|based on|start(ing)? from|forked from|fork of|follows?|implements?|repo|repository|"
    r"paper|spec(ification)?|docs?|documentation|source code|code is|skill|tool|read (the|this|more)|"
    r"explained in|described in|in (this|the) (post|article|thread|guide|paper|repo|video))\b", re.I)
IGNORE_HOST = re.compile(r"(twitter\.com/intent|x\.com/intent|facebook\.com/sharer|linkedin\.com/(sharing|share)|"
                         r"reddit\.com/submit|api\.whatsapp\.com|t\.me/share|mailto:|/subscribe|/signup|/sign-up|/login|"
                         r"/privacy|/terms|/cookie|googletagmanager|doubleclick)", re.I)
BACKGROUND = re.compile(r"\b(background|for context|related|further reading|for fun|history of|e\.g\.|such as|for example)\b", re.I)
PROFILE = re.compile(r"^https?://(www\.)?(x|twitter|instagram|facebook|linkedin|github|youtube)\.com/@?[\w.-]+/?$", re.I)


def norm(u):
    u = u.rstrip('.,;:!?)\'"')
    u = re.sub(r"[?&](utm_[a-z]+|ref|ref_src|s|t|si|feature)=[^&#]*", "", u)
    u = u.split('#')[0].rstrip('?&')
    return u.rstrip('/')


def refs(path, self_url=None):
    with open(path, encoding='utf-8', errors='replace') as f:
        t = f.read()
    found = {}   # url -> (anchor, position)
    for m in MD_LINK.finditer(t):
        found.setdefault(norm(m.group(2)), (m.group(1).strip(), m.start()))
    for m in HTML_LINK.finditer(t):
        found.setdefault(norm(m.group(1)), (re.sub(r"<[^>]+>", "", m.group(2)).strip(), m.start()))
    for m in URL.finditer(t):
        found.setdefault(norm(m.group(0)), ('', m.start()))
    me = norm(self_url) if self_url else None
    rows, counts = [], {'relied-on': 0, 'context': 0, 'ignore': 0}
    for url, (anchor, pos) in sorted(found.items(), key=lambda kv: kv[1][1]):
        ls = t.rfind('\n\n', 0, pos) + 2 if t.rfind('\n\n', 0, pos) >= 0 else 0   # stay in the paragraph
        le = t.find('\n\n', pos); le = len(t) if le < 0 else le
        a, b = max(ls, pos - 120), min(le, pos + 100)
        ctx = re.sub(r"\s+", " ", t[a:b]).strip()
        if (me and url == me) or IGNORE_HOST.search(url) or PROFILE.match(url):
            cls = 'ignore'
        elif BACKGROUND.search(t[max(ls, pos - 60):pos]):
            cls = 'context'
        elif RELIED.search(ctx):
            cls = 'relied-on'
        else:
            cls = 'context'
        counts[cls] += 1
        rows.append((cls, url, anchor, ctx))
    print('references: %d (relied-on guess %d, context %d, ignore %d)' % (
        len(rows), counts['relied-on'], counts['context'], counts['ignore']))
    for i, (cls, url, anchor, ctx) in enumerate(rows, 1):
        print('%d\t%s\t%s\t%s\t...%s...' % (i, cls, url, anchor[:60], ctx[:260]))
    return rows


def fmt(s):
    s = int(round(s))
    return '%d:%02d:%02d' % (s // 3600, s % 3600 // 60, s % 60) if s >= 3600 else '%d:%02d' % (s // 60, s % 60)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='kind', required=True)
    t = sub.add_parser('transcript'); t.add_argument('file'); t.add_argument('--duration')
    x = sub.add_parser('text'); x.add_argument('file'); x.add_argument('--words', type=int)
    r = sub.add_parser('refs'); r.add_argument('file'); r.add_argument('--self', dest='self_url')
    a = ap.parse_args(argv)
    if a.kind == 'refs':
        refs(a.file, a.self_url)
        return 0
    if a.kind == 'transcript':
        v = check_transcript(a.file, seconds(a.duration) if a.duration else None)
    else:
        v = check_text(a.file, a.words)
    print('VERDICT: ' + v)
    return {'complete': 0, 'partial': 1, 'unverified': 2}[v]


if __name__ == '__main__':
    sys.exit(main())
