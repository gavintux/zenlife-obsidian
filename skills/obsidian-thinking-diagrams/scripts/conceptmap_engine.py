#!/usr/bin/env python3
"""
Excalidraw Concept Map Engine (諾瓦克概念圖 × 有向命題箭頭 × 真圖分層自動排版 × 碰撞自檢)

Implements Joseph D. Novak's Concept Map specification (see ../references/conceptmap-rules.md):
  - Focus Question (焦點問題) framing at top
  - Top-down hierarchical True Graph (allows multi-parent & cross-branch links)
  - Rounded rectangular concept nodes (color-coded by level or semantic theme)
  - Directed labeled arrows where every edge carries a Linking Word (連接詞),
    forming readable Propositions: [Concept A] --(linking word)--> [Concept B]
  - Dashed curved Cross-Links (跨分支交叉連結) for systemic synthesis
  - Pure Python 3 standard library (zero external dependencies)
  - Supports Obsidian (.conceptmap.excalidraw.md with LZ-String compressed-json),
    Standard (.conceptmap.excalidraw), and Animated (.conceptmap.animate.excalidraw)
  - Strict 8-char alphanumeric IDs ([A-Za-z0-9]{8}) for all text elements
  - Automated geometric verification (bad text IDs, node/text overlaps, missing labels)
"""

from __future__ import annotations

import argparse
import hashlib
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
# 2. Color Themes & Text Utilities
# =============================================================================

# (strokeColor, backgroundColor, textColor) — high contrast on white & pastel fills
THEMES: dict[str, tuple[str, str, str]] = {
    "blue":   ("#1971c2", "#dbeafe", "#1e40af"),
    "green":  ("#2f9e44", "#d3f9d8", "#166534"),
    "yellow": ("#d97706", "#fff3bf", "#92400e"),
    "red":    ("#e03131", "#ffc9c9", "#991b1b"),
    "purple": ("#7048e8", "#e5dbff", "#5b21b6"),
    "teal":   ("#0d9488", "#c3fae8", "#115e59"),
    "orange": ("#ea580c", "#ffd8a8", "#9a3412"),
    "gray":   ("#475569", "#f1f5f9", "#1e293b"),
}

LEVEL_DEFAULT_THEMES = ["blue", "teal", "green", "yellow", "purple", "gray"]
ALNUM = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"


def sanitize_text(text: str) -> str:
    """Apply Excalidraw SKILL.md quote/paren rules and strip emoji."""
    s = (text or "").strip()
    s = s.replace("(", "「").replace(")", "」").replace("（", "「").replace("）", "」")
    out: list[str] = []
    open_q = True
    for ch in s:
        if ch == '"':
            out.append("『" if open_q else "』")
            open_q = not open_q
        elif ord(ch) > 0xFFFF:
            continue  # strip supplementary-plane emoji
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
    h = len(lines) * font_size * 1.25
    return (round(max_w, 1), round(h, 1))


# =============================================================================
# 3. Markdown Outline / Proposition Parser
# =============================================================================

_CROSS_RE = re.compile(r"^(?:[-*]\s+|->\s*)?(.+?)\s*--\[(.+?)\]-->\s*(.+?)\s*$")
_EDGE_PREFIX_RE = re.compile(r"^\[([^\]]+)\]\s*(.+)$")


def parse_markdown_to_spec(md_text: str, fallback_title: str = "概念圖") -> dict[str, Any]:
    """Parse Markdown headings/bullets + optional `[連接詞]` / `A --[詞]--> B` into a Concept Map spec."""
    # Strip YAML frontmatter
    body = re.sub(r"^---\s*\n.*?\n---\s*\n?", "", md_text, flags=re.S)

    title = fallback_title
    focus_question = ""
    nodes: list[dict[str, Any]] = []
    node_by_label: dict[str, str] = {}
    edges: list[dict[str, Any]] = []
    stack: list[tuple[int, str]] = []  # (depth, node_id)

    def ensure_node(label: str, preferred_level: int | None = None) -> str:
        clean = sanitize_text(re.sub(r"[*_`]", "", label).strip())
        if clean in node_by_label:
            return node_by_label[clean]
        nid = f"n{len(nodes) + 1}"
        nd: dict[str, Any] = {"id": nid, "label": clean}
        if preferred_level is not None:
            nd["level"] = preferred_level
        nodes.append(nd)
        node_by_label[clean] = nid
        return nid

    for raw_line in body.splitlines():
        line = raw_line.rstrip()
        if not line.strip() or line.strip().startswith(">") or line.strip().startswith("---"):
            # Capture focus question if user wrote `> 焦點問題：...`
            fq_m = re.match(r"^>\s*(?:焦點問題|Focus Question)\s*[:：]\s*(.+)$", line.strip(), re.I)
            if fq_m:
                focus_question = fq_m.group(1).strip()
            continue

        # Explicit cross-link line: `概念A --[促進]--> 概念B`
        cm = _CROSS_RE.match(line.strip())
        if cm:
            src_id = ensure_node(cm.group(1))
            dst_id = ensure_node(cm.group(3))
            edges.append({"from": src_id, "to": dst_id, "label": cm.group(2).strip(), "cross_link": True})
            continue

        # Headings
        hm = re.match(r"^(#{1,4})\s+(.+)$", line.strip())
        if hm:
            h_level = len(hm.group(1))
            h_text = hm.group(2).strip()
            if h_level == 1 and not nodes:
                title = sanitize_text(h_text)
                nid = ensure_node(h_text, preferred_level=0)
                stack = [(0, nid)]
            else:
                depth = h_level - 1
                while stack and stack[-1][0] >= depth:
                    stack.pop()
                nid = ensure_node(h_text)
                if stack:
                    edges.append({"from": stack[-1][1], "to": nid, "label": "包含"})
                stack.append((depth, nid))
            continue

        # Indented bullet list
        bm = re.match(r"^(\s*)[-*+]\s+(.+)$", line)
        if bm:
            indent = len(bm.group(1).replace("\t", "  "))
            depth = 10 + indent // 2
            content = bm.group(2).strip()
            rel_label = "包含"
            pm = _EDGE_PREFIX_RE.match(content)
            if pm:
                rel_label = pm.group(1).strip()
                content = pm.group(2).strip()
            elif "：" in content and len(content.split("：", 1)[0]) <= 8:
                # Keep crisp label; split overly verbose bullet at colon
                parts = content.split("：", 1)
                content = parts[0].strip()

            while stack and stack[-1][0] >= depth:
                stack.pop()
            nid = ensure_node(content)
            if stack:
                edges.append({"from": stack[-1][1], "to": nid, "label": rel_label})
            stack.append((depth, nid))

    return {
        "title": f"{title}・概念圖" if "概念圖" not in title else title,
        "focus_question": focus_question,
        "nodes": nodes,
        "edges": edges,
    }


# =============================================================================
# 4. Concept Map Layout & Excalidraw Builder
# =============================================================================

class ConceptMapBuilder:
    def __init__(self, spec: dict[str, Any], mode: str = "obsidian", seed: int = 20261217):
        self.spec = spec
        self.mode = mode
        self.rng = random.Random(seed)
        self.used_text_ids: set[str] = set()
        self.elements: list[dict[str, Any]] = []
        self.node_boxes: dict[str, dict[str, float]] = {}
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
            el["customData"] = {
                "animate": {
                    "order": order if order is not None else 1,
                    "duration": 450,
                }
            }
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

    def _assign_levels(self, nodes: list[dict[str, Any]], edges: list[dict[str, Any]]) -> dict[str, int]:
        """Compute top-down Novak hierarchy levels using explicit levels or BFS/longest-path."""
        node_ids = [n["id"] for n in nodes]
        explicit = {n["id"]: int(n["level"]) for n in nodes if "level" in n and n["level"] is not None}
        if len(explicit) == len(node_ids):
            return explicit

        adj: dict[str, list[str]] = defaultdict(list)
        indeg: dict[str, int] = {nid: 0 for nid in node_ids}
        for e in edges:
            if e.get("cross_link"):
                continue
            u, v = e["from"], e["to"]
            if u in indeg and v in indeg and u != v:
                adj[u].append(v)
                indeg[v] += 1

        levels: dict[str, int] = dict(explicit)
        roots = [nid for nid in node_ids if indeg[nid] == 0] or [node_ids[0]]
        q = deque()
        for r in roots:
            if r not in levels:
                levels[r] = 0
            q.append(r)

        # Relax longest path (bounded to prevent cycle loops)
        max_iters = len(node_ids) * 4 + 10
        iters = 0
        while q and iters < max_iters:
            iters += 1
            u = q.popleft()
            for v in adj[u]:
                cand = levels[u] + 1
                if v not in explicit and cand > levels.get(v, -1):
                    levels[v] = cand
                    q.append(v)

        for nid in node_ids:
            if nid not in levels:
                levels[nid] = 0
        return levels

    def _order_layers_barycenter(
        self,
        layers: dict[int, list[str]],
        edges: list[dict[str, Any]],
    ) -> dict[int, list[str]]:
        """Minimize edge crossings across adjacent hierarchy layers."""
        parents_of: dict[str, list[str]] = defaultdict(list)
        children_of: dict[str, list[str]] = defaultdict(list)
        for e in edges:
            if e.get("cross_link"):
                continue
            parents_of[e["to"]].append(e["from"])
            children_of[e["from"]].append(e["to"])

        sorted_lvls = sorted(layers.keys())
        pos_in_layer: dict[str, float] = {}
        for lvl in sorted_lvls:
            for idx, nid in enumerate(layers[lvl]):
                pos_in_layer[nid] = float(idx)

        for _ in range(3):
            # Top-down sweep
            for lvl in sorted_lvls[1:]:
                def key_td(nid: str) -> tuple[float, float]:
                    ps = [pos_in_layer[p] for p in parents_of[nid] if p in pos_in_layer]
                    avg = sum(ps) / len(ps) if ps else pos_in_layer[nid]
                    return (avg, pos_in_layer[nid])
                layers[lvl].sort(key=key_td)
                for idx, nid in enumerate(layers[lvl]):
                    pos_in_layer[nid] = float(idx)
            # Bottom-up sweep
            for lvl in reversed(sorted_lvls[:-1]):
                def key_bu(nid: str) -> tuple[float, float]:
                    cs = [pos_in_layer[c] for c in children_of[nid] if c in pos_in_layer]
                    avg = sum(cs) / len(cs) if cs else pos_in_layer[nid]
                    return (avg, pos_in_layer[nid])
                layers[lvl].sort(key=key_bu)
                for idx, nid in enumerate(layers[lvl]):
                    pos_in_layer[nid] = float(idx)

        return layers

    def _seg_hits_box(
        self,
        p1: tuple[float, float],
        p2: tuple[float, float],
        box: dict[str, float],
        shrink: float = 2.0,
    ) -> bool:
        x1 = box["x"] + shrink
        y1 = box["y"] + shrink
        x2 = box["x"] + box["w"] - shrink
        y2 = box["y"] + box["h"] - shrink
        if x1 >= x2 or y1 >= y2:
            return False
        for k in range(17):
            t = k / 16.0
            px = p1[0] + (p2[0] - p1[0]) * t
            py = p1[1] + (p2[1] - p1[1]) * t
            if x1 <= px <= x2 and y1 <= py <= y2:
                return True
        return False

    def _curve_hits_any_node(self, pts: list[tuple[float, float]], ignore_ids: set[str]) -> bool:
        for nid, box in self.node_boxes.items():
            if nid in ignore_ids:
                continue
            for i in range(len(pts) - 1):
                if self._seg_hits_box(pts[i], pts[i + 1], box):
                    return True
        return False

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
        if not nodes:
            raise ValueError("Concept map spec must contain at least one node.")

        # Support referencing edges by label if id omitted
        node_map: dict[str, dict[str, Any]] = {}
        label_to_id: dict[str, str] = {}
        for idx, nd in enumerate(nodes):
            if not nd.get("id"):
                nd["id"] = f"n{idx + 1}"
            nd["label"] = sanitize_text(nd.get("label") or nd["id"])
            node_map[nd["id"]] = nd
            label_to_id[nd["label"]] = nd["id"]

        for e in edges:
            if e["from"] not in node_map and sanitize_text(e["from"]) in label_to_id:
                e["from"] = label_to_id[sanitize_text(e["from"])]
            if e["to"] not in node_map and sanitize_text(e["to"]) in label_to_id:
                e["to"] = label_to_id[sanitize_text(e["to"])]

        levels = self._assign_levels(nodes, edges)
        layers: dict[int, list[str]] = defaultdict(list)
        for nd in nodes:
            layers[levels[nd["id"]]].append(nd["id"])
        layers = self._order_layers_barycenter(layers, edges)

        # Compute size for each concept node
        sizes: dict[str, tuple[float, float, int]] = {}
        for nd in nodes:
            nid = nd["id"]
            lvl = levels[nid]
            fs = 20 if lvl == 0 else (18 if lvl == 1 else 16)
            tw, th = est_text_size(nd["label"], fs)
            w = max(136.0, tw + 36.0)
            h = max(58.0, th + 26.0)
            sizes[nid] = (round(w, 1), round(h, 1), fs)

        # Compute layer widths and center all rows cleanly around canvas center X
        H_GAP = 56.0
        V_GAP = 128.0  # generous vertical corridor for arrows + linking phrase pills!
        row_widths: dict[int, float] = {}
        row_heights: dict[int, float] = {}
        for lvl, nids in layers.items():
            row_widths[lvl] = sum(sizes[nid][0] for nid in nids) + H_GAP * max(0, len(nids) - 1)
            row_heights[lvl] = max(sizes[nid][1] for nid in nids)

        max_row_w = max(row_widths.values())
        canvas_w = max(1100.0, max_row_w + 180.0)
        center_x = round(canvas_w / 2.0, 1)

        # Header geometry
        title_str = sanitize_text(self.spec.get("title") or "概念圖")
        fq_str = sanitize_text(self.spec.get("focus_question") or "")
        cur_y = 64.0
        self._add_text("title", title_str, center_x, cur_y, 28, "#1e293b", order=1)
        cur_y += 42.0
        if fq_str:
            fq_disp = fq_str if fq_str.startswith("焦點問題") else f"焦點問題：{fq_str}"
            fqw, fqh = est_text_size(fq_disp, 16)
            pw, ph = fqw + 32.0, fqh + 14.0
            self.elements.append(
                self._base_el("focus-q-box", "rectangle", center_x - pw / 2, cur_y - ph / 2, pw, ph, "#1971c2", "#eff6ff", sw=1.5, style="dashed", roughness=0, roundness={"type": 3}, order=1)
            )
            self._add_text("focus-q", fq_disp, center_x, cur_y, 16, "#1e40af", order=1)
            cur_y += 62.0
        else:
            self._add_text("subtitle", "諾瓦克概念圖｜上位抽象至下位具體 × 有向連接詞命題 × 跨分支交叉連結", center_x, cur_y, 15, "#475569", order=1)
            cur_y += 52.0

        # Position nodes row by row (top-down hierarchy)
        sorted_lvls = sorted(layers.keys())
        for lvl in sorted_lvls:
            nids = layers[lvl]
            rw = row_widths[lvl]
            rh = row_heights[lvl]
            x_cur = center_x - rw / 2.0
            for nid in nids:
                w, h, fs = sizes[nid]
                ny = cur_y + (rh - h) / 2.0
                self.node_boxes[nid] = {
                    "x": round(x_cur, 1),
                    "y": round(ny, 1),
                    "w": w,
                    "h": h,
                    "cx": round(x_cur + w / 2.0, 1),
                    "cy": round(ny + h / 2.0, 1),
                    "level": lvl,
                    "fs": fs,
                }
                x_cur += w + H_GAP
            cur_y += rh + V_GAP

        # Emit concept node shapes & texts (bottom layer before edges? Actually emit edges first or nodes first:
        # In Excalidraw, arrows with clean gaps sit nicely; emitting nodes then edges ensures pills stay on top!)
        for lvl in sorted_lvls:
            for nid in layers[lvl]:
                nd = node_map[nid]
                b = self.node_boxes[nid]
                theme_name = (nd.get("color") or "").lower()
                if theme_name in THEMES:
                    stroke, bg, txt_col = THEMES[theme_name]
                else:
                    stroke, bg, txt_col = THEMES[LEVEL_DEFAULT_THEMES[lvl % len(LEVEL_DEFAULT_THEMES)]]
                sw = 3.0 if lvl == 0 else (2.5 if lvl == 1 else 2.0)
                order = 2 + lvl
                self.elements.append(
                    self._base_el(
                        f"node-{nid}", "rectangle", b["x"], b["y"], b["w"], b["h"],
                        stroke, bg, sw=sw, roughness=1, roundness={"type": 3}, order=order,
                    )
                )
                self._add_text(f"node-{nid}", nd["label"], b["cx"], b["cy"], int(b["fs"]), txt_col, order=order)

        # Track outgoing/incoming ports per node to fan arrows cleanly
        out_edges_by_src: dict[str, list[int]] = defaultdict(list)
        in_edges_by_dst: dict[str, list[int]] = defaultdict(list)
        for idx, e in enumerate(edges):
            if e["from"] not in self.node_boxes or e["to"] not in self.node_boxes:
                continue
            if not e.get("cross_link"):
                out_edges_by_src[e["from"]].append(idx)
                in_edges_by_dst[e["to"]].append(idx)

        # Sort fan ports left-to-right by opposite endpoint X
        for src, eidxs in out_edges_by_src.items():
            eidxs.sort(key=lambda i: self.node_boxes[edges[i]["to"]]["cx"])
        for dst, eidxs in in_edges_by_dst.items():
            eidxs.sort(key=lambda i: self.node_boxes[edges[i]["from"]]["cx"])

        # Emit all edges + linking phrase pills
        cross_idx = 0
        for idx, e in enumerate(edges):
            u, v = e["from"], e["to"]
            if u not in self.node_boxes or v not in self.node_boxes:
                continue
            bu, bv = self.node_boxes[u], self.node_boxes[v]
            is_cross = bool(e.get("cross_link")) or (bu["level"] >= bv["level"])
            lbl = sanitize_text(e.get("label") or "")

            if not is_cross:
                # Hierarchical downward arrow (bottom of parent -> top of child)
                olist = out_edges_by_src[u]
                ilist = in_edges_by_dst[v]
                oi = olist.index(idx)
                ii = ilist.index(idx)
                out_span = min(bu["w"] * 0.68, max(0.0, (len(olist) - 1) * 34.0))
                in_span = min(bv["w"] * 0.68, max(0.0, (len(ilist) - 1) * 34.0))
                x1 = bu["cx"] - out_span / 2 + (out_span * oi / max(1, len(olist) - 1)) if len(olist) > 1 else bu["cx"]
                x2 = bv["cx"] - in_span / 2 + (in_span * ii / max(1, len(ilist) - 1)) if len(ilist) > 1 else bv["cx"]
                y1 = bu["y"] + bu["h"] + 4.0
                y2 = bv["y"] - 4.0

                # 9-point smooth monotonic curve for hierarchy edges
                dx, dy = x2 - x1, y2 - y1
                pts_abs: list[tuple[float, float]] = []
                # Slight horizontal bow if skipping >= 2 layers to steer clear of middle row
                level_span = bv["level"] - bu["level"]
                if level_span >= 2:
                    side_sign = -1.0 if x1 <= center_x else 1.0
                    cx_b = (x1 + x2) / 2 + side_sign * 130.0
                    cy_b = (y1 + y2) / 2
                    for s_i in range(9):
                        t = s_i / 8.0
                        mt = 1.0 - t
                        pts_abs.append((mt * mt * x1 + 2 * mt * t * cx_b + t * t * x2, mt * mt * y1 + 2 * mt * t * cy_b + t * t * y2))
                else:
                    for s_i in range(9):
                        t = s_i / 8.0
                        s_val = 3 * t * t - 2 * t * t * t
                        pts_abs.append((x1 + dx * s_val, y1 + dy * t))
                stroke = "#334155"
                style = "solid"
                sw = 2.0
                order = 3 + int(bu["level"])
            else:
                # Cross-Link (dashed curved arrow across branches or levels)
                cross_idx += 1
                same_row = bu["level"] == bv["level"]
                lbl_w_est = (est_text_size(lbl, 14)[0] + 18.0) if lbl else 0.0

                def _quad_pts(
                    sx: float, sy: float, cx_ctrl: float, cy_ctrl: float, ex: float, ey: float
                ) -> list[tuple[float, float]]:
                    res = []
                    for s_i in range(11):
                        t = s_i / 10.0
                        mt = 1.0 - t
                        res.append((
                            mt * mt * sx + 2 * mt * t * cx_ctrl + t * t * ex,
                            mt * mt * sy + 2 * mt * t * cy_ctrl + t * t * ey,
                        ))
                    return res

                has_between_nodes = False
                if same_row:
                    lo_x = min(bu["x"] + bu["w"], bv["x"] + bv["w"])
                    hi_x = max(bu["x"], bv["x"])
                    for nid_o, bo in self.node_boxes.items():
                        if nid_o in (u, v):
                            continue
                        if bo["level"] == bu["level"] and bo["x"] + bo["w"] > lo_x and bo["x"] < hi_x:
                            has_between_nodes = True
                            break

                gap_x = abs((bv["x"] - (bu["x"] + bu["w"])) if bu["cx"] < bv["cx"] else (bu["x"] - (bv["x"] + bv["w"])))

                if same_row and not has_between_nodes and gap_x >= lbl_w_est + 12.0:
                    # Directly adjacent same-row nodes with enough horizontal gap for the pill
                    if bu["cx"] < bv["cx"]:
                        x1, y1 = bu["x"] + bu["w"] + 5.0, bu["cy"]
                        x2, y2 = bv["x"] - 5.0, bv["cy"]
                    else:
                        x1, y1 = bu["x"] - 5.0, bu["cy"]
                        x2, y2 = bv["x"] + bv["w"] + 5.0, bv["cy"]
                    cx_b = (x1 + x2) / 2
                    cy_b = (y1 + y2) / 2 + (24.0 if cross_idx % 2 else -24.0)
                    pts_abs = _quad_pts(x1, y1, cx_b, cy_b, x2, y2)
                elif same_row:
                    # Same-row cross-link spanning intermediate nodes OR tight adjacent gap:
                    # Route cleanly below (or above) the row so the arrow & pill never cross nodes
                    cand_arcs: list[list[tuple[float, float]]] = []
                    # Below row arcs (preferred for readability in top-down layout)
                    bx1, by1 = bu["cx"], bu["y"] + bu["h"] + 5.0
                    bx2, by2 = bv["cx"], bv["y"] + bv["h"] + 5.0
                    # If nodes have outgoing hierarchy edges, offset cross-link port slightly toward opposite node
                    if out_edges_by_src.get(u):
                        bx1 += (min(bu["w"] * 0.28, 28.0) if bv["cx"] > bu["cx"] else -min(bu["w"] * 0.28, 28.0))
                    if out_edges_by_src.get(v):
                        bx2 += (min(bv["w"] * 0.28, 28.0) if bu["cx"] > bv["cx"] else -min(bv["w"] * 0.28, 28.0))
                    base_drop = 64.0 if not has_between_nodes else 78.0
                    for extra in (0.0, 26.0, 52.0):
                        cand_arcs.append(_quad_pts(bx1, by1, (bx1 + bx2) / 2, max(by1, by2) + base_drop + extra, bx2, by2))
                    # Above row fallback arcs
                    tx1, ty1 = bu["cx"], bu["y"] - 5.0
                    tx2, ty2 = bv["cx"], bv["y"] - 5.0
                    for extra in (0.0, 26.0):
                        cand_arcs.append(_quad_pts(tx1, ty1, (tx1 + tx2) / 2, min(ty1, ty2) - (base_drop + extra), tx2, ty2))

                    pts_abs = cand_arcs[0]
                    for cand in cand_arcs:
                        if not self._curve_hits_any_node(cand, {u, v}):
                            pts_abs = cand
                            break
                else:
                    # Cross-level cross-link: connect outer/facing sides with obstacle-avoiding arc
                    if bu["cx"] <= bv["cx"]:
                        x1, y1 = bu["x"] + bu["w"] + 5.0, bu["cy"]
                        x2, y2 = bv["x"] - 5.0, bv["cy"]
                    else:
                        x1, y1 = bu["x"] - 5.0, bu["cy"]
                        x2, y2 = bv["x"] + bv["w"] + 5.0, bv["cy"]
                    dx_c, dy_c = x2 - x1, y2 - y1
                    dist_c = math.hypot(dx_c, dy_c) or 1.0
                    nx, ny = -dy_c / dist_c, dx_c / dist_c
                    sign = 1.0 if (cross_idx % 2 == 1) else -1.0
                    cand_bows = [sign * 65.0, -sign * 65.0, sign * 130.0, -sign * 130.0, sign * 210.0, -sign * 210.0]
                    pts_abs = _quad_pts(x1, y1, (x1 + x2) / 2 + nx * cand_bows[0], (y1 + y2) / 2 + ny * cand_bows[0], x2, y2)
                    for bow in cand_bows:
                        cand = _quad_pts(x1, y1, (x1 + x2) / 2 + nx * bow, (y1 + y2) / 2 + ny * bow, x2, y2)
                        if not self._curve_hits_any_node(cand, {u, v}):
                            pts_abs = cand
                            break

                stroke = "#64748b"
                style = "dashed"
                sw = 1.8
                order = 4 + len(sorted_lvls)

            x0, y0 = pts_abs[0]
            rel_pts = [[round(px - x0, 1), round(py - y0, 1)] for px, py in pts_abs]
            xs = [p[0] for p in rel_pts]
            ys = [p[1] for p in rel_pts]
            arr = self._base_el(
                f"edge-{idx}-{u}-{v}", "arrow", x0, y0, max(1.0, max(xs) - min(xs)), max(1.0, max(ys) - min(ys)),
                stroke, sw=sw, style=style, roughness=0, roundness={"type": 2}, order=order,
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

            # Place Linking Word pill cleanly along the curve with collision avoidance
            if lbl:
                lw, lh = est_text_size(lbl, 14)
                pw, ph = lw + 14.0, lh + 6.0
                best_pos = None
                cand_ts = [0.50, 0.40, 0.60, 0.32, 0.68, 0.24, 0.76]
                cand_shifts = [(0, 0), (0, -16), (0, 16), (22, 0), (-22, 0), (0, -30), (0, 30)]
                for ct in cand_ts:
                    fidx = ct * (len(pts_abs) - 1)
                    i0 = min(len(pts_abs) - 2, int(fidx))
                    frac = fidx - i0
                    mx = pts_abs[i0][0] * (1 - frac) + pts_abs[i0 + 1][0] * frac
                    my = pts_abs[i0][1] * (1 - frac) + pts_abs[i0 + 1][1] * frac
                    for sx, sy in cand_shifts:
                        px1 = mx + sx - pw / 2
                        py1 = my + sy - ph / 2
                        if not self._pill_collides(px1, py1, px1 + pw, py1 + ph):
                            best_pos = (mx + sx, my + sy)
                            break
                    if best_pos:
                        break
                if best_pos is None:
                    mid = pts_abs[len(pts_abs) // 2]
                    best_pos = (mid[0], mid[1])

                plx, ply = best_pos
                bx1, by1 = plx - pw / 2, ply - ph / 2
                pill_stroke = "#64748b" if is_cross else "#94a3b8"
                pill_bg = "#f8fafc" if is_cross else "#ffffff"
                lbl_col = "#475569" if is_cross else "#1e293b"
                self.elements.append(
                    self._base_el(
                        f"pill-{idx}", "rectangle", bx1, by1, pw, ph,
                        pill_stroke, pill_bg, sw=1, style="dashed" if is_cross else "solid",
                        roughness=0, opacity=96, roundness={"type": 3}, order=order,
                    )
                )
                self._add_text(f"edge-lbl-{idx}", lbl, plx, ply, 14, lbl_col, order=order)
                self.pill_boxes.append((f"pill-{idx}", bx1, by1, bx1 + pw, by1 + ph))

        # Bottom legend footer
        max_y = max((e["y"] + e["height"]) for e in self.elements)
        footer = sanitize_text(
            self.spec.get("footer")
            or "閱讀方式：「概念 A」──[連接詞]──►「概念 B」組成完整命題｜實線箭頭＝階層推演｜虛線箭頭＝跨分支交叉連結"
        )
        self._add_text("footer", footer, center_x, max_y + 44.0, 14, "#475569", order=5 + len(sorted_lvls))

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

def verify_concept_map(data: dict[str, Any], spec: dict[str, Any]) -> dict[str, Any]:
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

    missing_labels = [
        f"{e.get('from')}->{e.get('to')}"
        for e in (spec.get("edges") or [])
        if not (e.get("label") or "").strip()
    ]

    # Check whether any arrow segment passes through an unrelated concept node
    spec_edges = list(spec.get("edges") or [])
    arrow_node_intersections: list[tuple[str, str]] = []
    for a in arrow_els:
        aid = a["id"]
        ignore_nodes: set[str] = set()
        em = re.match(r"^edge-(\d+)-", aid)
        if em:
            e_idx = int(em.group(1))
            if 0 <= e_idx < len(spec_edges):
                ignore_nodes.add(f"node-{spec_edges[e_idx]['from']}")
                ignore_nodes.add(f"node-{spec_edges[e_idx]['to']}")
        pts = [(a["x"] + p[0], a["y"] + p[1]) for p in a.get("points") or []]
        for nd in node_els:
            if nd["id"] in ignore_nodes:
                continue
            rx1 = nd["x"] + 2.0
            ry1 = nd["y"] + 2.0
            rx2 = nd["x"] + nd["width"] - 2.0
            ry2 = nd["y"] + nd["height"] - 2.0
            hit = False
            for k in range(len(pts) - 1):
                p1, p2 = pts[k], pts[k + 1]
                for s_i in range(17):
                    t = s_i / 16.0
                    px = p1[0] + (p2[0] - p1[0]) * t
                    py = p1[1] + (p2[1] - p1[1]) * t
                    if rx1 <= px <= rx2 and ry1 <= py <= ry2:
                        hit = True
                        break
                if hit:
                    break
            if hit:
                arrow_node_intersections.append((aid, nd["id"]))

    return {
        "total_elements": len(elements),
        "concept_nodes": len(node_els),
        "arrows": len(arrow_els),
        "texts": len(text_els),
        "bad_text_ids": bad_ids,
        "node_overlaps": node_overlaps,
        "text_overlaps": text_overlaps,
        "missing_linking_phrases": missing_labels,
        "arrow_node_intersections": arrow_node_intersections,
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
        description="Generate Novak Concept Maps in Obsidian/Standard/Animated Excalidraw format."
    )
    parser.add_argument("input", help="Input file (.md outline or .json spec, or '-' for JSON stdin)")
    parser.add_argument("-o", "--output", help="Output file path (auto-named if omitted)")
    parser.add_argument(
        "--mode",
        choices=["obsidian", "standard", "animated"],
        default="obsidian",
        help="Output mode: obsidian (.conceptmap.excalidraw.md), standard (.conceptmap.excalidraw), animated (.conceptmap.animate.excalidraw)",
    )
    parser.add_argument("--uncompressed", action="store_true", help="Write plain json instead of compressed-json in obsidian mode")
    parser.add_argument("--seed", type=int, default=20261217, help="Random seed for deterministic IDs")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero if any geometric or Novak rule check fails")
    args = parser.parse_args()

    if args.input == "-":
        spec = json.loads(sys.stdin.read())
        stem = "conceptmap"
    else:
        with open(args.input, "r", encoding="utf-8") as f:
            raw = f.read()
        stem = os.path.splitext(os.path.basename(args.input))[0]
        stem = re.sub(r"[-_.]?conceptmap$", "", stem, flags=re.I) or stem
        if args.input.lower().endswith(".json"):
            spec = json.loads(raw)
        else:
            spec = parse_markdown_to_spec(raw, fallback_title=stem)

    builder = ConceptMapBuilder(spec, mode=args.mode, seed=args.seed)
    data = builder.build()
    report = verify_concept_map(data, spec)

    if args.output:
        out_path = args.output
    else:
        ext = (
            ".conceptmap.excalidraw.md"
            if args.mode == "obsidian"
            else (".conceptmap.animate.excalidraw" if args.mode == "animated" else ".conceptmap.excalidraw")
        )
        out_dir = os.path.dirname(os.path.abspath(args.input)) if args.input != "-" else os.getcwd()
        out_path = os.path.join(out_dir, f"{stem}{ext}")

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    content = format_obsidian_md(data, compress=not args.uncompressed) if args.mode == "obsidian" else json.dumps(data, ensure_ascii=False, indent=2)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(content)

    print(f"Saved: {out_path}")
    print(
        f"Elements: {report['total_elements']} | Concepts: {report['concept_nodes']} | "
        f"Arrows: {report['arrows']} | Texts: {report['texts']}"
    )
    print(
        f"Checks -> bad_text_ids={len(report['bad_text_ids'])}, "
        f"node_overlaps={len(report['node_overlaps'])}, "
        f"text_overlaps={len(report['text_overlaps'])}, "
        f"missing_linking_phrases={len(report['missing_linking_phrases'])}, "
        f"arrow_node_intersections={len(report['arrow_node_intersections'])}"
    )

    has_err = any([
        report["bad_text_ids"],
        report["node_overlaps"],
        report["text_overlaps"],
        report["missing_linking_phrases"],
        report["arrow_node_intersections"],
    ])
    if has_err:
        print(f"[ERROR] Verification details: {json.dumps(report, ensure_ascii=False)}", file=sys.stderr)
        if args.strict:
            sys.exit(1)


if __name__ == "__main__":
    main()
