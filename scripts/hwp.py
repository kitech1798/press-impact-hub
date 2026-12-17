"""HWP 5.0 보도자료에서 본문 문단과 사진을 꺼낸다 — 홈페이지에 없는 보도자료(원본이 HWP뿐)용.

HWP 5.0은 OLE 복합 문서다. 본문은 BodyText/Section* 스트림(raw deflate 압축)에 레코드로 들어 있고,
문단 글자는 태그 67(HWPTAG_PARA_TEXT)의 UTF-16LE 값이다. 사진은 BinData/BIN*.jpg|png 스트림.
글자 사이의 제어 문자(표·그림 위치 등)는 종류에 따라 1글자 또는 8글자(16바이트)를 차지한다 — 이걸 건너뛰지 않으면 깨진 글자가 섞인다.
"""
from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass
from pathlib import Path

import olefile

PARA_TEXT = 67
# 8글자짜리 제어 문자(인라인·확장). 나머지 0~31은 1글자짜리.
_WIDE_CTRL = {1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23}


@dataclass(frozen=True)
class HwpImage:
    name: str
    data: bytes


def _inflate(raw: bytes) -> bytes:
    try:
        return zlib.decompress(raw, -15)
    except zlib.error:
        return raw  # 압축 안 한 문서


def records(stream: bytes):
    """(태그, 값 바이트) 순서대로."""
    i, n = 0, len(stream)
    while i + 4 <= n:
        (h,) = struct.unpack_from("<I", stream, i)
        i += 4
        tag, size = h & 0x3FF, (h >> 20) & 0xFFF
        if size == 0xFFF:
            (size,) = struct.unpack_from("<I", stream, i)
            i += 4
        yield tag, stream[i:i + size]
        i += size


def para_text(payload: bytes) -> str:
    """PARA_TEXT 값 → 평문. 제어 문자는 버리고 탭(9는 8글자 제어라 여기서도 버림)·줄바꿈만 공백으로."""
    out: list[str] = []
    chars = [payload[k] | (payload[k + 1] << 8) for k in range(0, len(payload) - 1, 2)]
    j = 0
    while j < len(chars):
        c = chars[j]
        if c < 32:
            if c in _WIDE_CTRL:
                j += 8
                continue
            if c in (10, 13):
                out.append("\n")
            j += 1
            continue
        out.append(chr(c))
        j += 1
    return "".join(out).strip()


def paragraphs(path: Path) -> list[str]:
    ole = olefile.OleFileIO(str(path))
    try:
        sections = sorted(e for e in ole.listdir() if e[0] == "BodyText")
        out: list[str] = []
        for sec in sections:
            for tag, val in records(_inflate(ole.openstream(sec).read())):
                if tag == PARA_TEXT and (t := para_text(val)):
                    out.append(t)
        return out
    finally:
        ole.close()


def images(path: Path) -> list[HwpImage]:
    ole = olefile.OleFileIO(str(path))
    try:
        out = []
        for e in ole.listdir():
            if e[0] == "BinData" and e[-1].lower().endswith((".jpg", ".jpeg", ".png")):
                out.append(HwpImage(e[-1], _inflate(ole.openstream(e).read())))
        return out
    finally:
        ole.close()
