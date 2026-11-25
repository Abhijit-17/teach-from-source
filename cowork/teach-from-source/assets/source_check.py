#!/usr/bin/env python3
# source_check.py 1.0.0
"""Check that an acquired snapshot is the whole source, not a cut copy.

Usage:
  source_check.py transcript FILE [--duration SECONDS|MM:SS|HH:MM:SS]
  source_check.py text FILE [--words N]

Verdict on the last line: VERDICT: complete | partial | unverified
Exit code: 0 complete, 1 partial, 2 unverified (nothing to compare with).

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


def fmt(s):
    s = int(round(s))
    return '%d:%02d:%02d' % (s // 3600, s % 3600 // 60, s % 60) if s >= 3600 else '%d:%02d' % (s // 60, s % 60)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='kind', required=True)
    t = sub.add_parser('transcript'); t.add_argument('file'); t.add_argument('--duration')
    x = sub.add_parser('text'); x.add_argument('file'); x.add_argument('--words', type=int)
    a = ap.parse_args(argv)
    if a.kind == 'transcript':
        v = check_transcript(a.file, seconds(a.duration) if a.duration else None)
    else:
        v = check_text(a.file, a.words)
    print('VERDICT: ' + v)
    return {'complete': 0, 'partial': 1, 'unverified': 2}[v]


if __name__ == '__main__':
    sys.exit(main())
