"""한글 파일(.hwpx, .hwp)의 글을 줄 단위로 읽는 함수 모음. make_dharma.py 가 사용합니다."""
import re
import struct
import zipfile
import zlib
import html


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


