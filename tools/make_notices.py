"""notices/ 폴더의 한글 파일(.hwpx, .hwp)을 읽어 notices.json 을 새로 만듭니다.

규칙
- 날짜: 파일 이름이 '2027-02-02_...' 로 시작하면 그 날짜, 아니면 저장소에 처음 올린 날짜(git 기록).
- 제목: 파일의 첫 번째 줄. 나머지 줄은 본문.
- 파일을 지우면 그 공지도 목록에서 빠집니다. 항상 notices/ 폴더 전체를 기준으로 다시 만듭니다.
- 정렬: 날짜가 최근인 공지가 위로.
"""
import json
import os
import re
import struct
import subprocess
import sys
import zipfile
import zlib
import html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'notices')
OUT = os.path.join(ROOT, 'notices.json')
NAME_DATE = re.compile(r'^(\d{4})-(\d{2})-(\d{2})[_ ]')


def read_hwpx(path):
    z = zipfile.ZipFile(path)
    paras = []
    for n in sorted(n for n in z.namelist() if re.search(r'section\d+\.xml$', n)):
        x = z.read(n).decode('utf-8')
        for p in re.findall(r'<hp:p\b.*?</hp:p>', x, flags=re.S):
            t = html.unescape(''.join(re.findall(r'<hp:t>(.*?)</hp:t>', p, flags=re.S)))
            paras.append(t.strip())
    return paras


def read_hwp(path):
    import olefile
    ole = olefile.OleFileIO(path)
    hdr = ole.openstream('FileHeader').read()
    compressed = bool(hdr[36] & 1)
    paras = []
    for s in sorted((s for s in ole.listdir() if s[0] == 'BodyText'), key=lambda x: x[-1]):
        data = ole.openstream(s).read()
        if compressed:
            data = zlib.decompress(data, -15)
        i = 0
        while i + 4 <= len(data):
            h = struct.unpack_from('<I', data, i)[0]
            i += 4
            tag = h & 0x3FF
            size = (h >> 20) & 0xFFF
            if size == 0xFFF:
                size = struct.unpack_from('<I', data, i)[0]
                i += 4
            rec = data[i:i + size]
            i += size
            if tag == 67:  # PARA_TEXT
                txt, j = [], 0
                while j + 2 <= len(rec):
                    c = struct.unpack_from('<H', rec, j)[0]
                    j += 2
                    if c in (13, 10):
                        txt.append('\n')
                    elif c < 32:
                        if c in (1, 2, 3, 11, 12, 14, 15, 16, 17, 18, 21, 22, 23):
                            j += 14
                    else:
                        txt.append(chr(c))
                paras.append(''.join(txt))
    lines = []
    for p in paras:
        lines.extend(x.strip() for x in p.split('\n'))
    return lines


def git_date(path):
    try:
        out = subprocess.run(['git', 'log', '-1', '--format=%cs', '--', path],
                             cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
        return out
    except Exception:
        return ''


def main():
    items = []
    if os.path.isdir(SRC):
        for name in sorted(os.listdir(SRC)):
            path = os.path.join(SRC, name)
            low = name.lower()
            if not os.path.isfile(path) or name.startswith('.'):
                continue
            if low.endswith('.hwpx'):
                lines = read_hwpx(path)
            elif low.endswith('.hwp'):
                lines = read_hwp(path)
            else:
                continue
            lines = [l for l in lines if l]
            if not lines:
                continue
            m = NAME_DATE.match(name)
            if m:
                date = '%s-%s-%s' % m.groups()
            else:
                date = git_date(os.path.join('notices', name)) or ''
            stem = os.path.splitext(name)[0]
            items.append({'id': stem, 'date': date, 'title': lines[0], 'body': lines[1:]})
    items.sort(key=lambda x: x['date'], reverse=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump({'notices': items}, f, ensure_ascii=False, indent=1)
    print('notices:', len(items))


if __name__ == '__main__':
    sys.exit(main())
