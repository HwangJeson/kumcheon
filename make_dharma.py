"""dharma/ 폴더의 한글 파일(.hwpx, .hwp, .txt)을 읽어 법회 달력(dharma.json)에 반영합니다.

한글 파일 쓰는 법
- 법회 하나는 날짜 줄로 시작합니다.
    2027.02.24 지장재일
    2027.02.10 ~ 2027.02.16 정초 7일 참회기도
- 제목 앞에 [중요] 를 붙이면 빨간 날(중요 법회)로 표시됩니다.
    2027.02.21 [중요] 정월대보름 기도
- 날짜 줄 아래의 줄들이 그 법회의 설명(본문)입니다. 빈 줄은 무시합니다.
- 날짜 줄 앞에 있는 글은 무시합니다.
- 한 파일에 여러 법회를 적을 수 있습니다.

반영 규칙
- 날짜와 제목이 같은 법회는 새 내용으로 바뀝니다.
- 그 밖의 법회는 그대로 남습니다. (지우려면 dharma.json 에서 직접 지워야 합니다.)
- 날짜 순서대로 정렬합니다.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'dharma')
OUT = os.path.join(ROOT, 'dharma.json')

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hwp_reader import read_hwpx, read_hwp  # noqa: E402

DATE = r'(\d{4})[.\-/]\s*(\d{1,2})[.\-/]\s*(\d{1,2})'
EVENT_LINE = re.compile(r'^' + DATE + r'(?:\s*[~～]\s*' + DATE + r')?\s+(.+)$')


def iso(y, m, d):
    return '%04d-%02d-%02d' % (int(y), int(m), int(d))


def read_txt(path):
    with open(path, encoding='utf-8-sig') as f:
        return f.read().splitlines()


def parse(lines):
    events = []
    cur = None
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        m = EVENT_LINE.match(line)
        if m:
            y, mo, d, y2, mo2, d2, title = m.groups()
            ev = {'date': iso(y, mo, d)}
            if y2:
                ev['through'] = iso(y2, mo2, d2)
            title = title.strip()
            if title.startswith('[중요]'):
                ev['important'] = True
                title = title[len('[중요]'):].strip()
            ev['title'] = title
            ev['body'] = []
            events.append(ev)
            cur = ev
        elif cur is not None:
            cur['body'].append(line)
    return events


def read_any(path):
    low = path.lower()
    if low.endswith('.hwpx'):
        return read_hwpx(path)
    if low.endswith('.hwp'):
        return read_hwp(path)
    if low.endswith('.txt'):
        return read_txt(path)
    return None


def main():
    try:
        with open(OUT, encoding='utf-8') as f:
            data = json.load(f)
        events = data.get('events', [])
    except (OSError, ValueError):
        events = []

    new = []
    if os.path.isdir(SRC):
        for name in sorted(os.listdir(SRC)):
            path = os.path.join(SRC, name)
            if name.startswith('.') or not os.path.isfile(path):
                continue
            lines = read_any(path)
            if lines is None:
                continue
            new.extend(parse(lines))

    merged = {}
    order = []
    for e in events + new:
        key = (e['date'], e['title'])
        if key not in merged:
            order.append(key)
        merged[key] = e

    out = []
    for key in order:
        e = merged[key]
        item = {'date': e['date']}
        if e.get('through'):
            item['through'] = e['through']
        item['title'] = e['title']
        item['body'] = e.get('body', [])
        if e.get('important'):
            item['important'] = True
        out.append(item)
    out.sort(key=lambda x: x['date'])

    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump({'events': out}, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print('events:', len(out), '(from files:', len(new), ')')


if __name__ == '__main__':
    sys.exit(main())
