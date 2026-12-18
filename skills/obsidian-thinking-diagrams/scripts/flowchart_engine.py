#!/usr/bin/env python3
"""
Excalidraw Flowchart Engine (ISO 5807 標準符號 × 跨功能泳道 × 外側回溯路由 × 自動碰撞自檢)

Implements ISO 5807:1985 Flowchart specification (see ../references/flowchart-rules.md):
  - Full ISO 5807 geometric shapes:
      terminal (起止膠囊), process (處理長方形), decision (決策菱形),
      io (輸入/輸出平行四邊形), predefined (雙豎線子流程), database (圓柱資料庫),
      document (底部波浪檔案), manual (倒梯形人工操作), preparation (六角形初始化)
  - Supports both Standard Top-Down Flowcharts and Cross-Functional Swimlane Flowcharts
  - Clean outer-corridor routing for rejection / retry loop-back edges (zero box-cutting)
  - Decision branch pills (是/否, True/False) with automatic collision avoidance
  - Pure Python 3 standard library (zero external dependencies)
  - Supports Obsidian (.flowchart.excalidraw.md with LZ-String compressed-json),
    Standard (.flowchart.excalidraw), and Animated (.flowchart.animate.excalidraw)
  - Strict 8-char alphanumeric IDs ([A-Za-z0-9]{8}) for all text elements
  - Automated --strict verification (bad_text_ids, node_overlaps, text_overlaps,
    decision_missing_branches)
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import re
import sys
from collections import defaultdict, deque
from typing import Any


# =============================================================================
# 1. Pure-Python LZ-String Base64 (100% compatible with Obsidian Excalidraw)
# =============================================================================

_KEY_STR_B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/="
_BASE_REV_DIC = {c: i for i, c in enumerate(_KEY_STR_B64)}


def lz_compress_to_base64(uncompressed: str) -> str:
    if not uncompressed:
        return ""
    res = _lz_compress(uncompressed, 6, lambda a: _KEY_STR_B64[a])
    rem = len(res) % 4
    if rem == 1:
        return res + "==="
    if rem == 2:
        return res + "=="
    if rem == 3:
        return res + "="
    return res


def _lz_compress(uncompressed: str, bits_per_char: int, get_char_from_int) -> str:
    context_dictionary: dict[str, int] = {}
    context_dictionary_to_create: dict[str, bool] = {}
    context_w = ""
    context_enlarge_in = 2
    context_dict_size = 3
    context_num_bits = 2
    context_data: list[str] = []
    context_data_val = 0
    context_data_position = 0

    def write_bits(num_bits: int, value: int) -> None:
        nonlocal context_data_val, context_data_position
        for _ in range(num_bits):
            context_data_val = (context_data_val << 1) | (value & 1)
            if context_data_position == bits_per_char - 1:
                context_data_position = 0
                context_data.append(get_char_from_int(context_data_val))
                context_data_val = 0
            else:
                context_data_position += 1
            value >>= 1

    def write_char_code(code: int) -> None:
        if code < 256:
            write_bits(context_num_bits, 0)
            write_bits(8, code)
        else:
            write_bits(context_num_bits, 1)
            write_bits(16, code)

    for context_c in uncompressed:
        if context_c not in context_dictionary:
            context_dictionary[context_c] = context_dict_size
            context_dict_size += 1
            context_dictionary_to_create[context_c] = True

        context_wc = context_w + context_c
        if context_wc in context_dictionary:
            context_w = context_wc
        else:
            if context_w in context_dictionary_to_create:
                write_char_code(ord(context_w[0]))
                context_enlarge_in -= 1
                if context_enlarge_in == 0:
                    context_enlarge_in = 1 << context_num_bits
                    context_num_bits += 1
                del context_dictionary_to_create[context_w]
            else:
                write_bits(context_num_bits, context_dictionary[context_w])
            context_enlarge_in -= 1
            if context_enlarge_in == 0:
                context_enlarge_in = 1 << context_num_bits
                context_num_bits += 1
            context_dictionary[context_wc] = context_dict_size
            context_dict_size += 1
            context_w = str(context_c)

    if context_w:
        if context_w in context_dictionary_to_create:
            write_char_code(ord(context_w[0]))
            context_enlarge_in -= 1
            if context_enlarge_in == 0:
                context_enlarge_in = 1 << context_num_bits
                context_num_bits += 1
            del context_dictionary_to_create[context_w]
        else:
            write_bits(context_num_bits, context_dictionary[context_w])
        context_enlarge_in -= 1
        if context_enlarge_in == 0:
            context_enlarge_in = 1 << context_num_bits
            context_num_bits += 1

    write_bits(context_num_bits, 2)

    while True:
        context_data_val <<= 1
        if context_data_position == bits_per_char - 1:
            context_data.append(get_char_from_int(context_data_val))
            break
        context_data_position += 1

    return "".join(context_data)


def lz_decompress_from_base64(compressed: str) -> str:
    s = re.sub(r"\s+", "", compressed or "")
    if not s:
        return ""
    length = len(s)
    dictionary: dict[int, str] = {0: "\x00", 1: "\x01", 2: "\x02"}
    enlarge_in = 4
    dict_size = 4
    num_bits = 3
    result: list[str] = []
    data_val = _BASE_REV_DIC[s[0]]
    data_position = 32
    data_index = 1

    def read_bits(maxpower: int) -> int:
        nonlocal data_val, data_position, data_index
        bits = 0
        power = 1
        while power != maxpower:
            resb = data_val & data_position
            data_position >>= 1
            if data_position == 0:
                data_position = 32
                data_val = _BASE_REV_DIC[s[data_index]]
                data_index += 1
            bits |= (1 if resb > 0 else 0) * power
            power <<= 1
        return bits

    nxt = read_bits(4)
    if nxt == 0:
        c = chr(read_bits(256))
    elif nxt == 1:
        c = chr(read_bits(65536))
    elif nxt == 2:
        return ""
    else:
        raise ValueError("Invalid LZ-String stream")

    dictionary[3] = c
    w = c
    result.append(c)

    while True:
        if data_index > length:
            return ""
        c_code = read_bits(1 << num_bits)
        if c_code == 0:
            dictionary[dict_size] = chr(read_bits(256))
            dict_size += 1
            c_code = dict_size - 1
            enlarge_in -= 1
        elif c_code == 1:
            dictionary[dict_size] = chr(read_bits(65536))
            dict_size += 1
            c_code = dict_size - 1
            enlarge_in -= 1
        elif c_code == 2:
            return "".join(result)

        if enlarge_in == 0:
            enlarge_in = 1 << num_bits
            num_bits += 1

        if c_code in dictionary:
            entry = dictionary[c_code]
        elif c_code == dict_size:
            entry = w + w[0]
        else:
            return ""
        result.append(entry)
        dictionary[dict_size] = w + entry[0]
        dict_size += 1
        enlarge_in -= 1
        w = entry
        if enlarge_in == 0:
            enlarge_in = 1 << num_bits
            num_bits += 1


# =============================================================================
# 2. ISO 5807 Shape Themes & Text Utilities
# =============================================================================

# (strokeColor, backgroundColor, textColor)
SHAPE_THEMES: dict[str, tuple[str, str, str]] = {
    "terminal":    ("#2f9e44", "#d3f9d8", "#166534"),
    "terminal_end":("#475569", "#e2e8f0", "#1e293b"),
    "process":     ("#1971c2", "#dbeafe", "#1e40af"),
    "decision":    ("#d97706", "#fff3bf", "#92400e"),
    "io":          ("#0d9488", "#c3fae8", "#115e59"),
    "predefined":  ("#7048e8", "#e5dbff", "#5b21b6"),
    "database":    ("#475569", "#f1f5f9", "#1e293b"),
    "document":    ("#ea580c", "#ffd8a8", "#9a3412"),
    "manual":      ("#e03131", "#ffe3e3", "#991b1b"),
    "preparation": ("#7048e8", "#f3f0ff", "#5b21b6"),
}

CUSTOM_THEMES: dict[str, tuple[str, str, str]] = {
    "blue":   ("#1971c2", "#dbeafe", "#1e40af"),
    "green":  ("#2f9e44", "#d3f9d8", "#166534"),
    "yellow": ("#d97706", "#fff3bf", "#92400e"),
    "red":    ("#e03131", "#ffc9c9", "#991b1b"),
    "purple": ("#7048e8", "#e5dbff", "#5b21b6"),
    "teal":   ("#0d9488", "#c3fae8", "#115e59"),
    "orange": ("#ea580c", "#ffd8a8", "#9a3412"),
    "gray":   ("#475569", "#f1f5f9", "#1e293b"),
}

LANE_TINTS = ["#eff6ff", "#f0fdf4", "#fffbeb", "#f5f3ff", "#f0fdfa", "#fef2f2"]
LANE_STROKES = ["#93c5fd", "#86efac", "#fcd34d", "#c4b5fd", "#5eead4", "#fca5a5"]
ALNUM = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"

SHAPE_ALIASES = {
    "start": "terminal",
    "end": "terminal",
    "terminal": "terminal",
    "step": "process",
    "process": "process",
    "decision": "decision",
    "if": "decision",
    "io": "io",
    "input": "io",
    "output": "io",
    "sub": "predefined",
    "predefined": "predefined",
    "db": "database",
    "database": "database",
    "doc": "document",
    "document": "document",
    "manual": "manual",
    "prep": "preparation",
    "preparation": "preparation",
}


def sanitize_text(text: str) -> str:
    s = (text or "").strip()
    s = s.replace("(", "「").replace(")", "」").replace("（", "「").replace("）", "」")
    out: list[str] = []
    open_q = True
    for ch in s:
        if ch == '"':
            out.append("『" if open_q else "』")
            open_q = not open_q
        elif ord(ch) > 0xFFFF:
            continue
        else:
            out.append(ch)
    return "".join(out)


def est_text_size(text: str, font_size: int) -> tuple[float, float]:
    lines = text.splitlines() or [text]
    max_w = 0.0
    for ln in lines:
        w = 0.0
        for ch in ln:
            w += font_size * (1.04 if ord(ch) > 127 else 0.56)
        max_w = max(max_w, w)
    return (round(max_w, 1), round(len(lines) * font_size * 1.25, 1))


# =============================================================================
# 3. Markdown Step-List Parser
# =============================================================================

_TRANS_RE = re.compile(r"^(?:[-*]\s+|->\s*)?(.+?)\s*--(?:\[(.+?)\])?-->\s*(.+?)\s*$")
_TAGGED_STEP_RE = re.compile(r"^(?:\d+\.\s+|[-*+]\s+)(?:\[([^\]]+)\]\s*)?(.+)$")


def parse_markdown_to_spec(md_text: str, fallback_title: str = "流程圖") -> dict[str, Any]:
    """Parse Markdown numbered/bulleted steps + `[shape]` tags + `A --[條件]--> B` into a Flowchart spec."""
    body = re.sub(r"^---\s*\n.*?\n---\s*\n?", "", md_text, flags=re.S)

    title = fallback_title
    swimlanes: list[str] = []
    cur_lane: str | None = None
    nodes: list[dict[str, Any]] = []
    node_by_label: dict[str, str] = {}
    edges: list[dict[str, Any]] = []
    prev_id: str | None = None

    def ensure_node(label: str, shape: str = "process", lane: str | None = None) -> str:
        clean = sanitize_text(re.sub(r"[*_`]", "", label).strip())
        if clean in node_by_label:
            return node_by_label[clean]
        nid = f"s{len(nodes) + 1}"
        norm_shape = SHAPE_ALIASES.get(shape.lower(), "process")
        nd: dict[str, Any] = {"id": nid, "label": clean, "shape": norm_shape}
        if lane:
            nd["lane"] = lane
        nodes.append(nd)
        node_by_label[clean] = nid
        return nid

    for raw_line in body.splitlines():
        line = raw_line.strip()
        if not line or line.startswith(">") or line.startswith("---"):
            continue

        hm = re.match(r"^(#{1,3})\s+(.+)$", line)
        if hm:
            lvl = len(hm.group(1))
            ht = sanitize_text(hm.group(2).strip())
            if lvl == 1:
                title = ht
            elif lvl == 2:
                cur_lane = ht
                if cur_lane not in swimlanes:
                    swimlanes.append(cur_lane)
            continue

        tm = _TRANS_RE.match(line)
        if tm:
            u = ensure_node(tm.group(1), lane=cur_lane)
            lbl = (tm.group(2) or "").strip()
            v = ensure_node(tm.group(3), lane=cur_lane)
            edges.append({"from": u, "to": v, "label": lbl})
            prev_id = v
            continue

        sm = _TAGGED_STEP_RE.match(line)
        if sm:
            tag = (sm.group(1) or "").strip()
            text = sm.group(2).strip()
            shape = "process"
            edge_lbl = ""
            if tag.lower() in SHAPE_ALIASES:
                shape = SHAPE_ALIASES[tag.lower()]
            elif tag:
                edge_lbl = tag
            if text.endswith("？") or text.endswith("?"):
                shape = "decision"
            nid = ensure_node(text, shape=shape, lane=cur_lane)
            if prev_id and prev_id != nid:
                edges.append({"from": prev_id, "to": nid, "label": edge_lbl})
            prev_id = nid

    if nodes and nodes[0]["shape"] == "process":
        nodes[0]["shape"] = "terminal"
    if len(nodes) > 1 and nodes[-1]["shape"] == "process":
        nodes[-1]["shape"] = "terminal"

    return {
        "title": f"{title}・流程圖" if "流程圖" not in title else title,
        "swimlanes": swimlanes if len(swimlanes) >= 2 else [],
        "nodes": nodes,
        "edges": edges,
    }


# =============================================================================
# 4. Flowchart Layout & ISO 5807 Excalidraw Builder
# =============================================================================

class FlowchartBuilder:
    def __init__(self, spec: dict[str, Any], mode: str = "obsidian", seed: int = 20261217):
        self.spec = spec
        self.mode = mode
        self.rng = random.Random(seed)
        self.used_text_ids: set[str] = set()
        self.elements: list[dict[str, Any]] = []
        self.node_boxes: dict[str, dict[str, Any]] = {}
        self.text_boxes: list[tuple[str, float, float, float, float]] = []
        self.pill_boxes: list[tuple[str, float, float, float, float]] = []

    def _gen_id8(self) -> str:
        while True:
            cid = "".join(self.rng.choice(ALNUM) for _ in range(8))
            if cid not in self.used_text_ids:
                self.used_text_ids.add(cid)
                return cid

    def _gen_seed(self) -> int:
        return self.rng.randint(100_000, 1_999_999_999)

    def _base_el(
        self,
        eid: str,
        etype: str,
        x: float,
        y: float,
        w: float,
        h: float,
        stroke: str,
        bg: str = "transparent",
        sw: float = 2.0,
        style: str = "solid",
        roughness: int = 1,
        opacity: int = 100,
        roundness: dict[str, int] | None = None,
        order: int | None = None,
    ) -> dict[str, Any]:
        el: dict[str, Any] = {
            "id": eid,
            "type": etype,
            "x": round(x, 1),
            "y": round(y, 1),
            "width": round(w, 1),
            "height": round(h, 1),
            "angle": 0,
            "strokeColor": stroke,
            "backgroundColor": bg,
            "fillStyle": "solid",
            "strokeWidth": sw,
            "strokeStyle": style,
            "roughness": roughness,
            "opacity": opacity,
            "groupIds": [],
            "roundness": roundness,
            "seed": self._gen_seed(),
            "version": 1,
            "isDeleted": False,
            "boundElements": None,
            "updated": 1,
            "link": None,
            "locked": False,
        }
        if self.mode == "animated":
            el["customData"] = {"animate": {"order": order or 1, "duration": 450}}
        return el

    def _add_text(
        self,
        tag: str,
        text: str,
        cx: float,
        cy: float,
        fs: int,
        color: str,
        align: str = "center",
        order: int | None = None,
    ) -> dict[str, Any]:
        clean = sanitize_text(text)
        w, h = est_text_size(clean, fs)
        x = cx - w / 2 if align == "center" else (cx if align == "left" else cx - w)
        y = cy - h / 2
        el = self._base_el(self._gen_id8(), "text", x, y, w, h, color, bg="transparent", sw=1, roughness=1, order=order)
        el.update(
            {
                "text": clean,
                "fontSize": fs,
                "fontFamily": 5,
                "textAlign": align,
                "verticalAlign": "middle",
                "containerId": None,
                "originalText": clean,
                "autoResize": True,
                "lineHeight": 1.25,
            }
        )
        self.elements.append(el)
        self.text_boxes.append((tag, el["x"], el["y"], el["x"] + el["width"], el["y"] + el["height"]))
        return el

    def _add_polygon(
        self,
        eid: str,
        x: float,
        y: float,
        pts_rel: list[list[float]],
        stroke: str,
        bg: str,
        sw: float = 2.0,
        roughness: int = 1,
        roundness: dict[str, int] | None = None,
        order: int | None = None,
    ) -> None:
        xs = [p[0] for p in pts_rel]
        ys = [p[1] for p in pts_rel]
        el = self._base_el(
            eid, "line", x, y, max(1.0, max(xs) - min(xs)), max(1.0, max(ys) - min(ys)),
            stroke, bg=bg, sw=sw, roughness=roughness, roundness=roundness, order=order,
        )
        el.update(
            {
                "points": [[round(p[0], 1), round(p[1], 1)] for p in pts_rel],
                "lastCommittedPoint": None,
                "startBinding": None,
                "endBinding": None,
                "startArrowhead": None,
                "endArrowhead": None,
            }
        )
        self.elements.append(el)

    def _size_for_node(self, nd: dict[str, Any]) -> tuple[float, float, int]:
        shape = SHAPE_ALIASES.get((nd.get("shape") or "process").lower(), "process")
        label = nd["label"]
        fs = 16
        tw, th = est_text_size(label, fs)
        if shape == "decision":
            # Diamond inscribed rectangle is 50% width & 50% height -> scale up generously
            w = max(196.0, tw * 1.62 + 52.0)
            h = max(106.0, th * 2.05 + 48.0)
        elif shape == "terminal":
            w = max(156.0, tw + 52.0)
            h = max(56.0, th + 24.0)
        elif shape == "io":
            w = max(176.0, tw + 68.0)
            h = max(62.0, th + 26.0)
        elif shape == "predefined":
            w = max(176.0, tw + 60.0)
            h = max(64.0, th + 28.0)
        elif shape == "database":
            w = max(164.0, tw + 44.0)
            h = max(78.0, th + 42.0)
        elif shape == "document":
            w = max(168.0, tw + 44.0)
            h = max(72.0, th + 34.0)
        elif shape in ("manual", "preparation"):
            w = max(176.0, tw + 62.0)
            h = max(64.0, th + 28.0)
        else:
            w = max(160.0, tw + 42.0)
            h = max(62.0, th + 26.0)
        return (round(w, 1), round(h, 1), fs)

    def _emit_iso_shape(self, nd: dict[str, Any], b: dict[str, Any], is_end: bool, order: int) -> None:
        nid = nd["id"]
        shape = SHAPE_ALIASES.get((nd.get("shape") or "process").lower(), "process")
        custom_col = (nd.get("color") or "").lower()
        if custom_col in CUSTOM_THEMES:
            stroke, bg, txt_col = CUSTOM_THEMES[custom_col]
        elif shape == "terminal" and is_end:
            stroke, bg, txt_col = SHAPE_THEMES["terminal_end"]
        else:
            stroke, bg, txt_col = SHAPE_THEMES.get(shape, SHAPE_THEMES["process"])

        x, y, w, h = b["x"], b["y"], b["w"], b["h"]

        if shape == "terminal":
            self.elements.append(
                self._base_el(f"node-{nid}", "rectangle", x, y, w, h, stroke, bg, sw=2.5, roundness={"type": 3}, order=order)
            )
            self._add_text(f"node-{nid}", nd["label"], b["cx"], b["cy"], int(b["fs"]), txt_col, order=order)
        elif shape == "decision":
            self.elements.append(
                self._base_el(f"node-{nid}", "diamond", x, y, w, h, stroke, bg, sw=2.5, roundness={"type": 2}, order=order)
            )
            self._add_text(f"node-{nid}", nd["label"], b["cx"], b["cy"], int(b["fs"]), txt_col, order=order)
        elif shape == "io":
            slant = 18.0
            pts = [[slant, 0], [w, 0], [w - slant, h], [0, h], [slant, 0]]
            self._add_polygon(f"node-{nid}", x, y, pts, stroke, bg, sw=2.0, order=order)
            self._add_text(f"node-{nid}", nd["label"], b["cx"], b["cy"], int(b["fs"]), txt_col, order=order)
        elif shape == "predefined":
            self.elements.append(
                self._base_el(f"node-{nid}", "rectangle", x, y, w, h, stroke, bg, sw=2.0, roundness=None, order=order)
            )
            # Two inner vertical bars per ISO 5807 Predefined Process
            for idx_b, bx in enumerate((x + 14.0, x + w - 14.0)):
                bar = self._base_el(f"subbar-{nid}-{idx_b}", "line", bx, y, 0, h, stroke, sw=2.0, roughness=0, order=order)
                bar.update({"points": [[0, 0], [0, round(h, 1)]], "lastCommittedPoint": None, "startBinding": None, "endBinding": None, "startArrowhead": None, "endArrowhead": None})
                self.elements.append(bar)
            self._add_text(f"node-{nid}", nd["label"], b["cx"], b["cy"], int(b["fs"]), txt_col, order=order)
        elif shape == "database":
            cap_h = 18.0
            self.elements.append(
                self._base_el(f"node-{nid}", "rectangle", x, y + cap_h / 2, w, h - cap_h / 2, stroke, bg, sw=2.0, roundness={"type": 2}, order=order)
            )
            self.elements.append(
                self._base_el(f"dbcap-{nid}", "ellipse", x, y, w, cap_h, stroke, bg, sw=2.0, order=order)
            )
            self._add_text(f"node-{nid}", nd["label"], b["cx"], b["cy"] + 4.0, int(b["fs"]), txt_col, order=order)
        elif shape == "document":
            # Rectangle with smooth wavy bottom edge
            pts = [
                [0, 0], [w, 0], [w, h - 10],
                [w * 0.75, h - 18], [w * 0.5, h - 8], [w * 0.25, h], [0, h - 8],
                [0, 0],
            ]
            self._add_polygon(f"node-{nid}", x, y, pts, stroke, bg, sw=2.0, roundness={"type": 2}, order=order)
            self._add_text(f"node-{nid}", nd["label"], b["cx"], b["cy"] - 3.0, int(b["fs"]), txt_col, order=order)
        elif shape == "manual":
            inset = 16.0
            pts = [[0, 0], [w, 0], [w - inset, h], [inset, h], [0, 0]]
            self._add_polygon(f"node-{nid}", x, y, pts, stroke, bg, sw=2.0, order=order)
            self._add_text(f"node-{nid}", nd["label"], b["cx"], b["cy"], int(b["fs"]), txt_col, order=order)
        elif shape == "preparation":
            notch = 18.0
            pts = [[notch, 0], [w - notch, 0], [w, h / 2], [w - notch, h], [notch, h], [0, h / 2], [notch, 0]]
            self._add_polygon(f"node-{nid}", x, y, pts, stroke, bg, sw=2.0, order=order)
            self._add_text(f"node-{nid}", nd["label"], b["cx"], b["cy"], int(b["fs"]), txt_col, order=order)
        else:
            # Standard ISO Process rectangle
            self.elements.append(
                self._base_el(f"node-{nid}", "rectangle", x, y, w, h, stroke, bg, sw=2.0, roundness={"type": 2}, order=order)
            )
            self._add_text(f"node-{nid}", nd["label"], b["cx"], b["cy"], int(b["fs"]), txt_col, order=order)

    def _assign_levels(self, nodes: list[dict[str, Any]], edges: list[dict[str, Any]]) -> tuple[dict[str, int], set[int]]:
        """Topological longest-path level assignment; identifies backward loop edges cleanly."""
        node_ids = [n["id"] for n in nodes]
        explicit = {n["id"]: int(n["level"]) for n in nodes if "level" in n and n["level"] is not None}

        adj: dict[str, list[tuple[str, int]]] = defaultdict(list)
        indeg: dict[str, int] = {nid: 0 for nid in node_ids}
        for idx, e in enumerate(edges):
            u, v = e["from"], e["to"]
            if u in indeg and v in indeg:
                adj[u].append((v, idx))
                indeg[v] += 1

        # DFS from roots (or first node) to detect back-edges (cycles)
        roots = [nid for nid in node_ids if indeg[nid] == 0] or [node_ids[0]]
        state: dict[str, int] = {}  # 0=unvisited, 1=visiting, 2=done
        back_edges: set[int] = set()

        def dfs(u: str) -> None:
            state[u] = 1
            for v, eidx in adj[u]:
                if edges[eidx].get("loop_back"):
                    back_edges.add(eidx)
                    continue
                st = state.get(v, 0)
                if st == 1:
                    back_edges.add(eidx)
                elif st == 0:
                    dfs(v)
            state[u] = 2

        for r in roots + node_ids:
            if state.get(r, 0) == 0:
                dfs(r)

        if len(explicit) == len(node_ids):
            for idx, e in enumerate(edges):
                if explicit.get(e["to"], 0) <= explicit.get(e["from"], 0):
                    back_edges.add(idx)
            return explicit, back_edges

        # Longest-path level on DAG (excluding back-edges)
        dag_adj: dict[str, list[str]] = defaultdict(list)
        dag_indeg: dict[str, int] = {nid: 0 for nid in node_ids}
        for idx, e in enumerate(edges):
            if idx in back_edges:
                continue
            u, v = e["from"], e["to"]
            if u in dag_indeg and v in dag_indeg:
                dag_adj[u].append(v)
                dag_indeg[v] += 1

        levels: dict[str, int] = dict(explicit)
        q = deque([nid for nid in node_ids if dag_indeg[nid] == 0] or [node_ids[0]])
        for r in q:
            levels.setdefault(r, 0)

        while q:
            u = q.popleft()
            for v in dag_adj[u]:
                cand = levels[u] + 1
                if v not in explicit and cand > levels.get(v, -1):
                    levels[v] = cand
                dag_indeg[v] -= 1
                if dag_indeg[v] <= 0:
                    q.append(v)

        for nid in node_ids:
            levels.setdefault(nid, 0)
        for idx, e in enumerate(edges):
            if levels[e["to"]] <= levels[e["from"]]:
                back_edges.add(idx)
        return levels, back_edges

    def _pill_collides(self, x1: float, y1: float, x2: float, y2: float) -> bool:
        pad = 6.0
        for _, bx1, by1, bx2, by2 in self.pill_boxes:
            if x1 < bx2 + pad and x2 + pad > bx1 and y1 < by2 + pad and y2 + pad > by1:
                return True
        for b in self.node_boxes.values():
            if x1 < b["x"] + b["w"] + pad and x2 + pad > b["x"] and y1 < b["y"] + b["h"] + pad and y2 + pad > b["y"]:
                return True
        return False

    def build(self) -> dict[str, Any]:
        nodes: list[dict[str, Any]] = list(self.spec.get("nodes") or [])
        edges: list[dict[str, Any]] = list(self.spec.get("edges") or [])
        swimlanes: list[str] = [sanitize_text(s) for s in (self.spec.get("swimlanes") or []) if str(s).strip()]
        if not nodes:
            raise ValueError("Flowchart spec must contain at least one node.")

        node_map: dict[str, dict[str, Any]] = {}
        label_to_id: dict[str, str] = {}
        for idx, nd in enumerate(nodes):
            if not nd.get("id"):
                nd["id"] = f"s{idx + 1}"
            nd["label"] = sanitize_text(nd.get("label") or nd["id"])
            if nd.get("lane"):
                nd["lane"] = sanitize_text(nd["lane"])
                if swimlanes and nd["lane"] not in swimlanes:
                    swimlanes.append(nd["lane"])
            node_map[nd["id"]] = nd
            label_to_id[nd["label"]] = nd["id"]

        for e in edges:
            if e["from"] not in node_map and sanitize_text(e["from"]) in label_to_id:
                e["from"] = label_to_id[sanitize_text(e["from"])]
            if e["to"] not in node_map and sanitize_text(e["to"]) in label_to_id:
                e["to"] = label_to_id[sanitize_text(e["to"])]

        levels, back_edges = self._assign_levels(nodes, edges)
        out_deg: dict[str, int] = defaultdict(int)
        for idx, e in enumerate(edges):
            if idx not in back_edges:
                out_deg[e["from"]] += 1

        sizes: dict[str, tuple[float, float, int]] = {nd["id"]: self._size_for_node(nd) for nd in nodes}
        layers: dict[int, list[str]] = defaultdict(list)
        for nd in nodes:
            layers[levels[nd["id"]]].append(nd["id"])

        sorted_lvls = sorted(layers.keys())
        H_GAP = 78.0
        V_GAP = 86.0
        cur_y = 48.0

        # Layout coordinates: Swimlane columns vs centered standard rows
        lane_rects: list[tuple[str, float, float]] = []  # (lane_name, lane_x, lane_w)
        if swimlanes:
            # Ensure every node has a lane (default to first lane)
            for nd in nodes:
                if not nd.get("lane"):
                    nd["lane"] = swimlanes[0]
            # Compute width per swimlane based on widest row-slice in that lane
            lane_widths: dict[str, float] = {}
            for ln in swimlanes:
                max_slice_w = 240.0
                for lvl in sorted_lvls:
                    nids_in = [nid for nid in layers[lvl] if node_map[nid]["lane"] == ln]
                    if nids_in:
                        sw = sum(sizes[nid][0] for nid in nids_in) + 40.0 * (len(nids_in) - 1) + 72.0
                        max_slice_w = max(max_slice_w, sw)
                lane_widths[ln] = round(max_slice_w, 1)

            total_lanes_w = sum(lane_widths.values())
            canvas_w = max(1080.0, total_lanes_w + 340.0)
            center_x = round(canvas_w / 2.0, 1)
            lx = center_x - total_lanes_w / 2.0
            for ln in swimlanes:
                lane_rects.append((ln, round(lx, 1), lane_widths[ln]))
                lx += lane_widths[ln]
        else:
            row_ws = [
                sum(sizes[nid][0] for nid in layers[lvl]) + H_GAP * max(0, len(layers[lvl]) - 1)
                for lvl in sorted_lvls
            ]
            canvas_w = max(1040.0, max(row_ws) + 380.0)
            center_x = round(canvas_w / 2.0, 1)

        # Header
        title_str = sanitize_text(self.spec.get("title") or "流程圖")
        sub_str = sanitize_text(
            self.spec.get("subtitle")
            or f"ISO 5807 標準流程圖｜{self.spec.get('flowchart_type') or ('跨功能泳道流程' if swimlanes else '起止・步驟・決策・回溯')}"
        )
        self._add_text("title", title_str, center_x, cur_y, 28, "#1e293b", order=1)
        cur_y += 38.0
        self._add_text("subtitle", sub_str, center_x, cur_y, 15, "#475569", order=1)
        cur_y += 46.0

        lane_top_y = cur_y
        if swimlanes:
            cur_y += 58.0  # space for swimlane header banners

        # Position nodes per row
        for lvl in sorted_lvls:
            nids = layers[lvl]
            rh = max(sizes[nid][1] for nid in nids)
            if swimlanes:
                for ln, lx, lw in lane_rects:
                    sub_nids = [nid for nid in nids if node_map[nid]["lane"] == ln]
                    if not sub_nids:
                        continue
                    sub_w = sum(sizes[nid][0] for nid in sub_nids) + 40.0 * max(0, len(sub_nids) - 1)
                    xc = lx + (lw - sub_w) / 2.0
                    for nid in sub_nids:
                        w, h, fs = sizes[nid]
                        ny = cur_y + (rh - h) / 2.0
                        self.node_boxes[nid] = {
                            "x": round(xc, 1), "y": round(ny, 1), "w": w, "h": h,
                            "cx": round(xc + w / 2.0, 1), "cy": round(ny + h / 2.0, 1),
                            "level": lvl, "fs": fs,
                        }
                        xc += w + 40.0
            else:
                rw = sum(sizes[nid][0] for nid in nids) + H_GAP * max(0, len(nids) - 1)
                xc = center_x - rw / 2.0
                for nid in nids:
                    w, h, fs = sizes[nid]
                    ny = cur_y + (rh - h) / 2.0
                    self.node_boxes[nid] = {
                        "x": round(xc, 1), "y": round(ny, 1), "w": w, "h": h,
                        "cx": round(xc + w / 2.0, 1), "cy": round(ny + h / 2.0, 1),
                        "level": lvl, "fs": fs,
                    }
                    xc += w + H_GAP
            cur_y += rh + V_GAP

        body_bottom_y = cur_y - V_GAP + 38.0

        # Emit Swimlane background columns FIRST (bottom z-index!)
        if swimlanes:
            lane_h = body_bottom_y - lane_top_y
            for idx_l, (ln, lx, lw) in enumerate(lane_rects):
                tint = LANE_TINTS[idx_l % len(LANE_TINTS)]
                lstroke = LANE_STROKES[idx_l % len(LANE_STROKES)]
                self.elements.append(
                    self._base_el(f"lane-bg-{idx_l}", "rectangle", lx, lane_top_y, lw, lane_h, lstroke, tint, sw=1.5, style="dashed", roughness=0, opacity=65, roundness=None, order=1)
                )
                self.elements.append(
                    self._base_el(f"lane-hdr-{idx_l}", "rectangle", lx, lane_top_y, lw, 42, lstroke, "#ffffff", sw=1.5, roughness=0, opacity=100, roundness=None, order=1)
                )
                self._add_text(f"lane-lbl-{idx_l}", ln, lx + lw / 2.0, lane_top_y + 21.0, 18, "#1e293b", order=1)

        # Emit all ISO 5807 nodes
        for lvl in sorted_lvls:
            for nid in layers[lvl]:
                nd = node_map[nid]
                is_end = (out_deg.get(nid, 0) == 0) and (lvl > 0)
                self._emit_iso_shape(nd, self.node_boxes[nid], is_end=is_end, order=2 + lvl)

        # Compute outer corridors for clean loop-back return arrows
        all_left = min(b["x"] for b in self.node_boxes.values())
        all_right = max(b["x"] + b["w"] for b in self.node_boxes.values())
        if swimlanes:
            all_left = min(all_left, lane_rects[0][1])
            all_right = max(all_right, lane_rects[-1][1] + lane_rects[-1][2])

        # Emit all edges (forward + outer-corridor loop-back)
        back_right_count = 0
        back_left_count = 0
        for idx, e in enumerate(edges):
            u, v = e["from"], e["to"]
            if u not in self.node_boxes or v not in self.node_boxes:
                continue
            bu, bv = self.node_boxes[u], self.node_boxes[v]
            is_back = idx in back_edges
            lbl = sanitize_text(e.get("label") or "")
            u_shape = SHAPE_ALIASES.get((node_map[u].get("shape") or "process").lower(), "process")

            if not is_back:
                # Forward edge: bottom -> top, or side -> top for decision branches
                if u_shape == "decision" and abs(bv["cx"] - bu["cx"]) > 90:
                    if bv["cx"] > bu["cx"]:
                        x1, y1 = bu["x"] + bu["w"] + 4.0, bu["cy"]
                    else:
                        x1, y1 = bu["x"] - 4.0, bu["cy"]
                    x2, y2 = bv["cx"], bv["y"] - 4.0
                    pts_abs = [(x1, y1), (x2, y1), (x2, y2)]
                    round_cfg = {"type": 2}
                elif bv["level"] - bu["level"] >= 2 and abs(bv["cx"] - bu["cx"]) < 120:
                    # Skip-level vertical edge: bow cleanly around intermediate nodes
                    side_sign = 1.0 if bu["cx"] >= center_x else -1.0
                    corridor_x = (all_right + 56.0) if side_sign > 0 else (all_left - 56.0)
                    x1 = (bu["x"] + bu["w"] + 4.0) if side_sign > 0 else (bu["x"] - 4.0)
                    x2 = (bv["x"] + bv["w"] + 4.0) if side_sign > 0 else (bv["x"] - 4.0)
                    pts_abs = [(x1, bu["cy"]), (corridor_x, bu["cy"]), (corridor_x, bv["cy"]), (x2, bv["cy"])]
                    round_cfg = {"type": 2}
                else:
                    x1, y1 = bu["cx"], bu["y"] + bu["h"] + 4.0
                    x2, y2 = bv["cx"], bv["y"] - 4.0
                    if abs(x2 - x1) < 3.0:
                        pts_abs = [(x1, y1), (x2, y2)]
                        round_cfg = None
                    else:
                        mid_y = (y1 + y2) / 2.0
                        pts_abs = [(x1, y1), (x1, mid_y), (x2, mid_y), (x2, y2)]
                        round_cfg = {"type": 2}
                stroke = "#334155"
                style = e.get("style") or "solid"
                sw = 2.0
            else:
                # Loop-back return arrow routed cleanly outside all boxes
                go_right = (bu["cx"] >= center_x) or (back_right_count <= back_left_count)
                if go_right:
                    back_right_count += 1
                    cx_out = all_right + 54.0 + (back_right_count - 1) * 44.0
                    x1, y1 = bu["x"] + bu["w"] + 4.0, bu["cy"]
                    x2, y2 = bv["x"] + bv["w"] + 4.0, bv["cy"]
                else:
                    back_left_count += 1
                    cx_out = all_left - 54.0 - (back_left_count - 1) * 44.0
                    x1, y1 = bu["x"] - 4.0, bu["cy"]
                    x2, y2 = bv["x"] - 4.0, bv["cy"]
                pts_abs = [(x1, y1), (cx_out, y1), (cx_out, y2), (x2, y2)]
                round_cfg = {"type": 2}
                stroke = "#dc2626"
                style = e.get("style") or "dashed"
                sw = 2.0

            x0, y0 = pts_abs[0]
            rel_pts = [[round(px - x0, 1), round(py - y0, 1)] for px, py in pts_abs]
            xs = [p[0] for p in rel_pts]
            ys = [p[1] for p in rel_pts]
            arr = self._base_el(
                f"edge-{idx}-{u}-{v}", "arrow", x0, y0, max(1.0, max(xs) - min(xs)), max(1.0, max(ys) - min(ys)),
                stroke, sw=sw, style=style, roughness=0, roundness=round_cfg, order=3 + int(bu["level"]),
            )
            arr.update(
                {
                    "points": rel_pts,
                    "lastCommittedPoint": None,
                    "startBinding": None,
                    "endBinding": None,
                    "startArrowhead": None,
                    "endArrowhead": "arrow",
                }
            )
            self.elements.append(arr)

            # Place condition / branch label pill cleanly with collision avoidance
            if lbl:
                lw, lh = est_text_size(lbl, 14)
                pw, ph = lw + 14.0, lh + 6.0
                # Sample candidate anchor points along polyline segments
                seg_mids: list[tuple[float, float]] = []
                if len(pts_abs) == 4 and is_back:
                    # Place cleanly along vertical outer return leg!
                    seg_mids = [
                        (pts_abs[1][0], (pts_abs[1][1] + pts_abs[2][1]) / 2.0),
                        ((pts_abs[0][0] + pts_abs[1][0]) / 2.0, pts_abs[0][1]),
                    ]
                elif len(pts_abs) == 3:
                    seg_mids = [
                        ((pts_abs[0][0] + pts_abs[1][0]) / 2.0, pts_abs[0][1]),
                        (pts_abs[1][0], (pts_abs[1][1] + pts_abs[2][1]) / 2.0),
                    ]
                else:
                    for si in range(len(pts_abs) - 1):
                        seg_mids.append(((pts_abs[si][0] + pts_abs[si + 1][0]) / 2.0, (pts_abs[si][1] + pts_abs[si + 1][1]) / 2.0))

                best_pos = seg_mids[0]
                for mx, my in seg_mids:
                    found = False
                    for sx, sy in [(0, 0), (0, -16), (0, 16), (22, 0), (-22, 0)]:
                        px1, py1 = mx + sx - pw / 2, my + sy - ph / 2
                        if not self._pill_collides(px1, py1, px1 + pw, py1 + ph):
                            best_pos = (mx + sx, my + sy)
                            found = True
                            break
                    if found:
                        break

                plx, ply = best_pos
                bx1, by1 = plx - pw / 2, ply - ph / 2
                is_neg = any(k in lbl for k in ("否", "退", "不", "異常", "失敗", "False", "No"))
                p_stroke = "#dc2626" if (is_back or is_neg) else "#2f9e44"
                p_bg = "#fff5f5" if (is_back or is_neg) else "#f0fdf4"
                p_txt = "#991b1b" if (is_back or is_neg) else "#166534"
                self.elements.append(
                    self._base_el(f"pill-{idx}", "rectangle", bx1, by1, pw, ph, p_stroke, p_bg, sw=1.2, roughness=0, opacity=96, roundness={"type": 3}, order=3 + int(bu["level"]))
                )
                self._add_text(f"edge-lbl-{idx}", lbl, plx, ply, 14, p_txt, order=3 + int(bu["level"]))
                self.pill_boxes.append((f"pill-{idx}", bx1, by1, bx1 + pw, by1 + ph))

        # Legend Footer
        max_y = max((e["y"] + e["height"]) for e in self.elements)
        footer = sanitize_text(
            self.spec.get("footer")
            or "ISO 5807 圖例｜圓角膠囊＝起止   長方形＝處理步驟   菱形＝決策判斷   平行四邊形＝輸入／輸出   雙豎線＝子流程   紅虛線＝退回／重試迴圈"
        )
        self._add_text("footer", footer, center_x, max_y + 44.0, 14, "#475569", order=4 + len(sorted_lvls))

        source = (
            "https://github.com/zsviczian/obsidian-excalidraw-plugin"
            if self.mode == "obsidian"
            else "https://excalidraw.com"
        )
        return {
            "type": "excalidraw",
            "version": 2,
            "source": source,
            "elements": self.elements,
            "appState": {
                "gridSize": None,
                "viewBackgroundColor": "#ffffff",
            },
            "files": {},
        }


# =============================================================================
# 5. Automated Verification & Serialization
# =============================================================================

def verify_flowchart(data: dict[str, Any], spec: dict[str, Any]) -> dict[str, Any]:
    elements = data["elements"]
    text_els = [e for e in elements if e["type"] == "text"]
    node_els = [e for e in elements if e["id"].startswith("node-")]
    arrow_els = [e for e in elements if e["type"] == "arrow"]

    bad_ids = [e["id"] for e in text_els if not re.fullmatch(r"[A-Za-z0-9]{8}", e["id"])]

    node_overlaps = []
    for i in range(len(node_els)):
        a = node_els[i]
        for j in range(i + 1, len(node_els)):
            b = node_els[j]
            if (
                a["x"] < b["x"] + b["width"] + 4
                and a["x"] + a["width"] + 4 > b["x"]
                and a["y"] < b["y"] + b["height"] + 4
                and a["y"] + a["height"] + 4 > b["y"]
            ):
                node_overlaps.append((a["id"], b["id"]))

    text_overlaps = []
    for i in range(len(text_els)):
        a = text_els[i]
        for j in range(i + 1, len(text_els)):
            b = text_els[j]
            if (
                a["x"] < b["x"] + b["width"] + 2
                and a["x"] + a["width"] + 2 > b["x"]
                and a["y"] < b["y"] + b["height"] + 1
                and a["y"] + a["height"] + 1 > b["y"]
            ):
                text_overlaps.append((a["text"], b["text"]))

    # ISO 5807 decision branch check: every decision diamond must have >= 2 outgoing edges
    out_cnt: dict[str, int] = defaultdict(int)
    for e in (spec.get("edges") or []):
        out_cnt[e["from"]] += 1
    decision_missing = [
        nd["label"]
        for nd in (spec.get("nodes") or [])
        if SHAPE_ALIASES.get((nd.get("shape") or "").lower()) == "decision" and out_cnt[nd.get("id", "")] < 2
    ]

    return {
        "total_elements": len(elements),
        "nodes": len(node_els),
        "arrows": len(arrow_els),
        "texts": len(text_els),
        "bad_text_ids": bad_ids,
        "node_overlaps": node_overlaps,
        "text_overlaps": text_overlaps,
        "decision_missing_branches": decision_missing,
    }


def format_obsidian_md(data: dict[str, Any], compress: bool = True) -> str:
    text_els = [e for e in data["elements"] if e["type"] == "text" and not e.get("isDeleted")]
    text_section = "\n\n".join(f"{e['text']} ^{e['id']}" for e in text_els)
    raw_json = json.dumps(data, ensure_ascii=False, indent=2)

    if compress:
        compressed = lz_compress_to_base64(raw_json)
        if lz_decompress_from_base64(compressed) != raw_json:
            raise RuntimeError("LZ-String Base64 round-trip verification failed!")
        wrapped = "\n\n".join(compressed[i : i + 256] for i in range(0, len(compressed), 256))
        drawing_block = f"```compressed-json\n{wrapped}\n```"
    else:
        drawing_block = f"```json\n{raw_json}\n```"

    return (
        "---\n"
        "excalidraw-plugin: parsed\n"
        "tags: [excalidraw]\n"
        "---\n"
        "==⚠  Switch to EXCALIDRAW VIEW in the MORE OPTIONS menu of this document. ⚠== "
        "You can decompress Drawing data with the command palette: 'Decompress current Excalidraw file'. "
        "For more info check in plugin settings under 'Saving'\n\n"
        "# Excalidraw Data\n\n"
        "## Text Elements\n"
        f"{text_section}\n\n"
        "%%\n"
        "## Drawing\n"
        f"{drawing_block}\n"
        "%%\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate ISO 5807 Flowcharts (with optional Cross-Functional Swimlanes) in Excalidraw format."
    )
    parser.add_argument("input", help="Input file (.md step-list or .json spec, or '-' for JSON stdin)")
    parser.add_argument("-o", "--output", help="Output file path (auto-named if omitted)")
    parser.add_argument(
        "--mode",
        choices=["obsidian", "standard", "animated"],
        default="obsidian",
        help="Output mode: obsidian (.flowchart.excalidraw.md), standard (.flowchart.excalidraw), animated (.flowchart.animate.excalidraw)",
    )
    parser.add_argument("--uncompressed", action="store_true", help="Write plain json instead of compressed-json in obsidian mode")
    parser.add_argument("--seed", type=int, default=20261217, help="Random seed for deterministic IDs")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero if any geometric or ISO 5807 check fails")
    args = parser.parse_args()

    if args.input == "-":
        spec = json.loads(sys.stdin.read())
        stem = "flowchart"
    else:
        with open(args.input, "r", encoding="utf-8") as f:
            raw = f.read()
        stem = os.path.splitext(os.path.basename(args.input))[0]
        stem = re.sub(r"[-_.]?flowchart$", "", stem, flags=re.I) or stem
        if args.input.lower().endswith(".json"):
            spec = json.loads(raw)
        else:
            spec = parse_markdown_to_spec(raw, fallback_title=stem)

    builder = FlowchartBuilder(spec, mode=args.mode, seed=args.seed)
    data = builder.build()
    report = verify_flowchart(data, spec)

    if args.output:
        out_path = args.output
    else:
        ext = (
            ".flowchart.excalidraw.md"
            if args.mode == "obsidian"
            else (".flowchart.animate.excalidraw" if args.mode == "animated" else ".flowchart.excalidraw")
        )
        out_dir = os.path.dirname(os.path.abspath(args.input)) if args.input != "-" else os.getcwd()
        out_path = os.path.join(out_dir, f"{stem}{ext}")

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    content = format_obsidian_md(data, compress=not args.uncompressed) if args.mode == "obsidian" else json.dumps(data, ensure_ascii=False, indent=2)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(content)

    print(f"Saved: {out_path}")
    print(
        f"Elements: {report['total_elements']} | Nodes: {report['nodes']} | "
        f"Arrows: {report['arrows']} | Texts: {report['texts']}"
    )
    print(
        f"Checks -> bad_text_ids={len(report['bad_text_ids'])}, "
        f"node_overlaps={len(report['node_overlaps'])}, "
        f"text_overlaps={len(report['text_overlaps'])}, "
        f"decision_missing_branches={len(report['decision_missing_branches'])}"
    )

    has_err = any([
        report["bad_text_ids"],
        report["node_overlaps"],
        report["text_overlaps"],
        report["decision_missing_branches"],
    ])
    if has_err:
        print(f"[ERROR] Verification details: {json.dumps(report, ensure_ascii=False)}", file=sys.stderr)
        if args.strict:
            sys.exit(1)


if __name__ == "__main__":
    main()
