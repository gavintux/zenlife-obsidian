#!/usr/bin/env python3
"""
Excalidraw Systems Map / Causal Loop Diagram Engine
(因果迴路圖 CLD × 操作性存量流量 × 自動迴路排版與極性奇偶驗證)

Strictly implements the Systems Map / CLD Rules:
  - Built-in Specification: ../references/systems-map-rules.md
  - Optional Workspace Override: .agents/rules/systems-map-rules.md

Features:
  - Pure Python 3 standard library (zero external dependencies)
  - Supports both Markdown/DSL (.md) and structured JSON specs (.json / stdin '-')
  - Supports Obsidian (.systems-map.excalidraw.md with LZ-String compressed-json),
    Standard (.excalidraw), and Animated (.animate.excalidraw) output modes
  - 4 semantic node styles: variable (中性變數), stock (存量方框),
    goal (平衡迴路目標虛線框), intervention (綠色對策介入點)
  - Smooth curved unidirectional arrows (no double-headed arrows; bidirectional
    pairs automatically bow in opposite directions)
  - Polarity badges (+ / −), Delay marks (//), Loop badges (R-1 / B-1 + phrase)
  - Automatic loop-aware layout (1-loop oval, 2-loop figure-8, multi-loop
    force-directed, DAG layered, or explicit grid pos: [gx, gy])
  - Bottom narrative story, archetype, leverage note & legend panel
  - Strict 8-char alphanumeric IDs for all text elements (Obsidian parser safe)
  - Automated verification: R/B negative-link parity check, missing loop edges,
    node/text overlap checks, and CLD variable-naming notices
"""

import argparse
import json
import math
import os
import random
import re
import sys


# =============================================================================
# 1. Pure-Python LZ-String Base64 (100% compatible with Obsidian Excalidraw)
# =============================================================================

_KEY_STR_B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/="
_BASE_REV_DIC = {c: i for i, c in enumerate(_KEY_STR_B64)}


def lz_compress_to_base64(uncompressed: str) -> str:
    if uncompressed is None:
        return ""
    res = _lz_compress(uncompressed, 6, lambda a: _KEY_STR_B64[a])
    rem = len(res) % 4
    return res + ("=" * ((4 - rem) % 4))


def _lz_compress(uncompressed: str, bits_per_char: int, get_char):
    context_dict = {}
    context_dict_to_create = {}
    context_w = ""
    context_enlarge_in = 2
    context_dict_size = 3
    context_num_bits = 2
    context_data = []
    context_data_val = 0
    context_data_pos = 0

    def write_bits(val: int, nbits: int):
        nonlocal context_data_val, context_data_pos
        for _ in range(nbits):
            context_data_val = (context_data_val << 1) | (val & 1)
            if context_data_pos == bits_per_char - 1:
                context_data_pos = 0
                context_data.append(get_char(context_data_val))
                context_data_val = 0
            else:
                context_data_pos += 1
            val >>= 1

    def write_w():
        nonlocal context_enlarge_in, context_num_bits
        if context_w in context_dict_to_create:
            code = ord(context_w[0])
            if code < 256:
                write_bits(0, context_num_bits)
                write_bits(code, 8)
            else:
                write_bits(1, context_num_bits)
                write_bits(code, 16)
            context_enlarge_in -= 1
            if context_enlarge_in == 0:
                context_enlarge_in = 2 ** context_num_bits
                context_num_bits += 1
            del context_dict_to_create[context_w]
        else:
            write_bits(context_dict[context_w], context_num_bits)
        context_enlarge_in -= 1
        if context_enlarge_in == 0:
            context_enlarge_in = 2 ** context_num_bits
            context_num_bits += 1

    for ch in uncompressed:
        if ch not in context_dict:
            context_dict[ch] = context_dict_size
            context_dict_size += 1
            context_dict_to_create[ch] = True
        wc = context_w + ch
        if wc in context_dict:
            context_w = wc
        else:
            write_w()
            context_dict[wc] = context_dict_size
            context_dict_size += 1
            context_w = ch

    if context_w != "":
        write_w()

    write_bits(2, context_num_bits)
    while True:
        context_data_val <<= 1
        if context_data_pos == bits_per_char - 1:
            context_data.append(get_char(context_data_val))
            break
        context_data_pos += 1

    return "".join(context_data)


def lz_decompress_from_base64(inp: str) -> str:
    if not inp:
        return ""
    dictionary = {i: i for i in range(3)}
    enlarge_in, dict_size, num_bits = 4, 4, 3
    result = []
    data_val = _BASE_REV_DIC[inp[0]]
    data_pos = 32
    data_idx = 1

    def read_bits(maxpower: int) -> int:
        nonlocal data_val, data_pos, data_idx
        bits, power = 0, 1
        while power != maxpower:
            resb = data_val & data_pos
            data_pos >>= 1
            if data_pos == 0:
                data_pos = 32
                data_val = _BASE_REV_DIC[inp[data_idx]]
                data_idx += 1
            bits |= (1 if resb > 0 else 0) * power
            power <<= 1
        return bits

    next_val = read_bits(4)
    if next_val == 0:
        c = chr(read_bits(256))
    elif next_val == 1:
        c = chr(read_bits(65536))
    else:
        return ""

    dictionary[3] = c
    w = c
    result.append(c)

    while True:
        if data_idx > len(inp):
            return ""
        code = read_bits(2 ** num_bits)
        if code == 0:
            dictionary[dict_size] = chr(read_bits(256))
            code = dict_size
            dict_size += 1
            enlarge_in -= 1
        elif code == 1:
            dictionary[dict_size] = chr(read_bits(65536))
            code = dict_size
            dict_size += 1
            enlarge_in -= 1
        elif code == 2:
            return "".join(result)

        if enlarge_in == 0:
            enlarge_in = 2 ** num_bits
            num_bits += 1

        if code in dictionary:
            entry = dictionary[code]
        elif code == dict_size:
            entry = w + w[0]
        else:
            return ""

        result.append(entry)
        dictionary[dict_size] = w + entry[0]
        dict_size += 1
        enlarge_in -= 1
        w = entry
        if enlarge_in == 0:
            enlarge_in = 2 ** num_bits
            num_bits += 1


# =============================================================================
# 2. Visual Palette, Typography & Geometry Utilities
# =============================================================================

NODE_STYLES = {
    "variable": {
        "bg": "#f8fafc",
        "stroke": "#475569",
        "text": "#0f172a",
        "sw": 1.8,
        "style": "solid",
        "roundness": {"type": 3},
        "fs": 18,
    },
    "stock": {
        "bg": "#e7f5ff",
        "stroke": "#1971c2",
        "text": "#1e3a8a",
        "sw": 3.0,
        "style": "solid",
        "roundness": None,
        "fs": 18,
    },
    "goal": {
        "bg": "#fff9db",
        "stroke": "#d97706",
        "text": "#92400e",
        "sw": 2.0,
        "style": "dashed",
        "roundness": {"type": 3},
        "fs": 17,
    },
    "intervention": {
        "bg": "#ebfbee",
        "stroke": "#2f9e44",
        "text": "#166534",
        "sw": 2.4,
        "style": "solid",
        "roundness": {"type": 3},
        "fs": 17,
    },
}

LOOP_STYLES = {
    "R": {"bg": "#fff4e6", "stroke": "#d9480f", "text": "#c2410c"},
    "B": {"bg": "#e7f5ff", "stroke": "#1971c2", "text": "#1e40af"},
}

EDGE_COLORS = {
    "+": "#1971c2",
    "-": "#c92a2a",
    "highlight": "#e03131",
    "intervention": "#2f9e44",
}

ACTION_PREFIXES = ("改善", "提升", "增加", "減少", "降低", "優化", "投放", "導入", "加強", "建立", "推動", "執行")


def sanitize_excalidraw_text(text: str) -> str:
    """Apply SKILL.md typography rules: replace ASCII quotes/parens with fullwidth."""
    text = str(text).strip()
    text = re.sub(r'"([^"]*)"', r"『\1』", text)
    text = text.replace('"', "『")
    text = text.replace("(", "「").replace(")", "」")
    return text


def est_text_w(text: str, fs: float) -> float:
    best = 0.0
    for ln in text.split("\n"):
        w = 0.0
        for ch in ln:
            if ord(ch) > 127:
                w += fs * 1.02
            elif ch == " ":
                w += fs * 0.35
            else:
                w += fs * 0.58
        if w > best:
            best = w
    return best


def est_text_h(text: str, fs: float, line_height: float = 1.25) -> float:
    return max(1, len(text.split("\n"))) * fs * line_height


def wrap_text_lines(text: str, max_width_px: float, fs: float) -> str:
    """Soft-wrap long CJK/ASCII lines for clean narrative boxes."""
    out_lines = []
    for para in text.split("\n"):
        para = para.strip()
        if not para:
            continue
        cur = ""
        cur_w = 0.0
        for ch in para:
            cw = fs * (1.02 if ord(ch) > 127 else (0.35 if ch == " " else 0.58))
            if cur and cur_w + cw > max_width_px:
                out_lines.append(cur)
                cur = ch.lstrip()
                cur_w = cw if cur else 0.0
            else:
                cur += ch
                cur_w += cw
        if cur:
            out_lines.append(cur)
    return "\n".join(out_lines)


def quad_bezier(p0, p1, p2, t: float):
    mt = 1.0 - t
    x = mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0]
    y = mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]
    return (x, y)


def quad_bezier_tangent(p0, p1, p2, t: float):
    dx = 2 * (1.0 - t) * (p1[0] - p0[0]) + 2 * t * (p2[0] - p1[0])
    dy = 2 * (1.0 - t) * (p1[1] - p0[1]) + 2 * t * (p2[1] - p1[1])
    L = math.hypot(dx, dy) or 1.0
    return (dx / L, dy / L)


def ray_box_exit(cx: float, cy: float, w: float, h: float, dir_x: float, dir_y: float, pad: float = 8.0):
    """Find point where ray from (cx, cy) along (dir_x, dir_y) exits box padded by `pad`."""
    hw = w / 2.0 + pad
    hh = h / 2.0 + pad
    tx = (hw / abs(dir_x)) if abs(dir_x) > 1e-6 else 1e9
    ty = (hh / abs(dir_y)) if abs(dir_y) > 1e-6 else 1e9
    t = min(tx, ty)
    return (cx + dir_x * t, cy + dir_y * t)


def boxes_overlap(a, b, pad: float = 4.0) -> bool:
    return (
        a[0] < b[2] + pad
        and a[2] + pad > b[0]
        and a[1] < b[3] + pad
        and a[3] + pad > b[1]
    )


# =============================================================================
# 3. Markdown / DSL Parser (.md -> Systems Map Spec)
# =============================================================================

_TYPE_ALIASES = {
    "存量": "stock",
    "stock": "stock",
    "目標": "goal",
    "目标": "goal",
    "goal": "goal",
    "對策": "intervention",
    "对策": "intervention",
    "介入": "intervention",
    "intervention": "intervention",
    "變數": "variable",
    "变数": "variable",
    "variable": "variable",
}


def _extract_typed_node(raw: str):
    s = raw.strip()
    ntype = None
    m = re.match(r"^\[(存量|stock|目標|目标|goal|對策|对策|介入|intervention|變數|变数|variable)\]\s*(.+)$", s, re.I)
    if m:
        ntype = _TYPE_ALIASES[m.group(1).lower()]
        s = m.group(2).strip()
    return s, ntype


def parse_markdown_systems_map(md_text: str, fallback_title: str = "系統圖") -> dict:
    """Parse lightweight Markdown / DSL syntax into a structured Systems Map spec."""
    if md_text.startswith("---"):
        parts = md_text.split("---", 2)
        if len(parts) >= 3:
            md_text = parts[2]

    title = fallback_title
    subtitle = ""
    narrative_lines = []
    archetype = ""
    leverage = ""
    nodes_by_label = {}
    edges = []
    loops = []

    def ensure_node(raw_name: str, explicit_type=None):
        lbl, parsed_type = _extract_typed_node(raw_name)
        ntype = explicit_type or parsed_type
        if lbl not in nodes_by_label:
            nodes_by_label[lbl] = {"id": lbl, "label": lbl, "type": ntype or "variable"}
        elif ntype:
            nodes_by_label[lbl]["type"] = ntype
        return lbl

    for raw_line in md_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        # Title / Subtitle
        m_h1 = re.match(r"^#\s+(.+)$", line)
        if m_h1 and title == fallback_title:
            title = m_h1.group(1).strip()
            continue
        if line.startswith("##"):
            continue

        # Metadata lines
        if line.startswith(">"):
            narrative_lines.append(line.lstrip("> ").strip())
            continue
        m_meta = re.match(r"^(?:[-*]\s*)?(敘事|叙事|故事|story|基模|archetype|槓桿|杠杆|leverage|副標|副标|subtitle)\s*[:：]\s*(.+)$", line, re.I)
        if m_meta:
            k = m_meta.group(1).lower()
            v = m_meta.group(2).strip()
            if k in ("敘事", "叙事", "故事", "story"):
                narrative_lines.append(v)
            elif k in ("基模", "archetype"):
                archetype = v
            elif k in ("槓桿", "杠杆", "leverage"):
                leverage = v
            elif k in ("副標", "副标", "subtitle"):
                subtitle = v
            continue

        item = re.sub(r"^[-*]\s+", "", line)

        # Loop declaration:
        #   [迴路 R-1 口碑推薦] A -> B -> C -> D
        #   loop R-1 口碑推薦: A -> B -> C -> D
        m_loop = re.match(
            r"^(?:\[(?:迴路|回路|loop)\s+([RBrb][-\d]*)\s*(.*?)\]\s*[:：]?|loop\s+([RBrb][-\d]*)\s*(.*?)\s*[:：])\s*(.+)$",
            item,
            re.I,
        )
        if m_loop:
            lid = (m_loop.group(1) or m_loop.group(3)).upper()
            lname = (m_loop.group(2) or m_loop.group(4) or "").strip()
            chain_str = m_loop.group(5).strip()
            chain = [ensure_node(tok) for tok in re.split(r"\s*(?:-->|->|=>|→)\s*", chain_str) if tok.strip()]
            # Drop repeated closing node if user wrote A -> B -> C -> A
            if len(chain) >= 2 and chain[0] == chain[-1]:
                chain = chain[:-1]
            ltype = "R" if lid.startswith("R") else "B"
            loops.append({"id": lid, "type": ltype, "name": lname, "nodes": chain})
            continue

        # Edge declaration:
        #   A -> (+) B
        #   A -> (-, 延遲) B
        #   A -> (+, delay, 重點) B
        #   A -> (+ //) B
        m_edge = re.match(
            r"^(.+?)\s*(?:-->|->|=>|→)\s*\(\s*([+\-−])(?:\s*[,，/]?\s*([^)]*))?\s*\)\s*(.+)$",
            item,
        )
        if m_edge:
            src_raw, pol_raw, opts_raw, dst_raw = m_edge.groups()
            src = ensure_node(src_raw)
            dst = ensure_node(dst_raw)
            pol = "-" if pol_raw in ("-", "−") else "+"
            opts = (opts_raw or "").lower()
            delay = any(tok in opts for tok in ("delay", "延遲", "延迟", "//"))
            highlight = any(tok in opts for tok in ("highlight", "重點", "重点", "!", "紅", "红"))
            edges.append({
                "from": src,
                "to": dst,
                "polarity": pol,
                "delay": delay,
                "highlight": highlight,
            })
            continue

        # Standalone typed node declaration: [存量] 內容存量
        lbl, ntype = _extract_typed_node(item)
        if ntype:
            ensure_node(lbl, ntype)

    return {
        "title": title,
        "subtitle": subtitle,
        "narrative": " ".join(narrative_lines).strip(),
        "archetype": archetype,
        "leverage": leverage,
        "nodes": list(nodes_by_label.values()),
        "edges": edges,
        "loops": loops,
    }


# =============================================================================
# 4. Graph Normalization & Automatic Loop-Aware Layout Engine
# =============================================================================

def _node_box_size(node: dict):
    ntype = node.get("type", "variable")
    st = NODE_STYLES.get(ntype, NODE_STYLES["variable"])
    clean = sanitize_excalidraw_text(node["label"])
    fs = st["fs"]
    tw = est_text_w(clean, fs)
    th = est_text_h(clean, fs)
    pad_x = 34.0 if ntype == "stock" else 28.0
    pad_y = 20.0 if ntype == "stock" else 16.0
    w = max(116.0, tw + pad_x)
    h = max(48.0, th + pad_y)
    return w, h, fs


def compute_layout(nodes: list, edges: list, loops: list, seed: int = 20261217) -> dict:
    """
    Compute clean (cx, cy) positions for every node id.
    Supports:
      1. Explicit normalized grid pos: [gx, gy] (scaled to spacious pixels)
      2. 1-loop oval + radial satellites
      3. 2-loop figure-8 (shared pivot nodes at seam) + radial satellites
      4. 0-loop DAG layered layout
      5. Multi-loop deterministic force-directed layout
    Always finishes with bounding-box overlap resolution.
    """
    rng = random.Random(seed)
    n_map = {n["id"]: n for n in nodes}
    n_ids = [n["id"] for n in nodes]
    sizes = {n["id"]: _node_box_size(n)[:2] for n in nodes}

    # Adjacency for neighbor lookups
    neighbors = {nid: set() for nid in n_ids}
    out_adj = {nid: [] for nid in n_ids}
    in_deg = {nid: 0 for nid in n_ids}
    for e in edges:
        s, d = e["from"], e["to"]
        if s in n_map and d in n_map and s != d:
            neighbors[s].add(d)
            neighbors[d].add(s)
            out_adj[s].append(d)
            in_deg[d] += 1

    # Check if user supplied grid positions
    positioned = {n["id"]: n["pos"] for n in nodes if isinstance(n.get("pos"), (list, tuple)) and len(n["pos"]) == 2}
    pos = {}

    if positioned:
        # Scale grid coordinates to generous pixel spacing
        max_w = max((sizes[nid][0] for nid in n_ids), default=140.0)
        cell_x = max(270.0, max_w + 115.0)
        cell_y = 180.0
        for nid, (gx, gy) in positioned.items():
            pos[nid] = [float(gx) * cell_x, float(gy) * cell_y]
        # Place any unpositioned nodes outside their connected anchors
        _place_satellites(pos, n_ids, neighbors, sizes)
    elif len(loops) == 1 and len(loops[0].get("nodes") or []) >= 2:
        l_nodes = [nid for nid in loops[0]["nodes"] if nid in n_map]
        k = len(l_nodes)
        max_w = max((sizes[nid][0] for nid in l_nodes), default=140.0)
        rx = max(230.0, (k * (max_w + 60.0)) / (2.0 * math.pi) * 1.18)
        ry = max(165.0, rx * 0.72)
        for i, nid in enumerate(l_nodes):
            ang = -math.pi / 2.0 + 2.0 * math.pi * i / k
            pos[nid] = [rx * math.cos(ang), ry * math.sin(ang)]
        _place_satellites(pos, n_ids, neighbors, sizes)
    elif len(loops) == 2 and all(len(lp.get("nodes") or []) >= 2 for lp in loops):
        l1 = [nid for nid in loops[0]["nodes"] if nid in n_map]
        l2 = [nid for nid in loops[1]["nodes"] if nid in n_map]
        shared = [nid for nid in l1 if nid in set(l2)]
        only1 = [nid for nid in l1 if nid not in set(shared)]
        only2 = [nid for nid in l2 if nid not in set(shared)]
        max_w = max((sizes[nid][0] for nid in n_ids), default=140.0)
        rad_x = max(220.0, max_w + 110.0)
        rad_y = max(170.0, max(len(only1), len(only2), 2) * 58.0)

        if shared:
            # Figure-8 layout: shared pivot(s) at x=0, Loop 1 on left, Loop 2 on right
            s_cnt = len(shared)
            for idx, nid in enumerate(shared):
                sy = (idx - (s_cnt - 1) / 2.0) * 125.0
                pos[nid] = [0.0, sy]
            # Order only1 around left arc (angles from +115 deg to +245 deg -> top-left to bottom-left)
            _place_arc_nodes(pos, only1, center_x=-rad_x, center_y=0.0, rx=rad_x, ry=rad_y, start_ang=-math.pi * 0.58, end_ang=-math.pi * 1.42)
            # Order only2 around right arc (angles from -65 deg to +65 deg)
            _place_arc_nodes(pos, only2, center_x=+rad_x, center_y=0.0, rx=rad_x, ry=rad_y, start_ang=-math.pi * 0.42, end_ang=+math.pi * 0.42)
        else:
            # Disjoint 2 loops side-by-side
            sep = rad_x + 150.0
            for i, nid in enumerate(l1):
                ang = -math.pi / 2.0 + 2.0 * math.pi * i / len(l1)
                pos[nid] = [-sep + rad_x * 0.85 * math.cos(ang), rad_y * 0.85 * math.sin(ang)]
            for i, nid in enumerate(l2):
                ang = -math.pi / 2.0 + 2.0 * math.pi * i / len(l2)
                pos[nid] = [+sep + rad_x * 0.85 * math.cos(ang), rad_y * 0.85 * math.sin(ang)]
        _place_satellites(pos, n_ids, neighbors, sizes)
    elif len(loops) == 0:
        # Layered DAG left-to-right (ideal for Stock-and-Flow operational models)
        depth = {nid: 0 for nid in n_ids}
        # Bellman-Ford style longest path (bounded iterations so cycles if undeclared don't hang)
        for _ in range(len(n_ids)):
            changed = False
            for e in edges:
                s, d = e["from"], e["to"]
                if s in depth and d in depth and s != d:
                    if depth[d] < depth[s] + 1 and depth[s] + 1 <= len(n_ids):
                        depth[d] = depth[s] + 1
                        changed = True
            if not changed:
                break
        layers = {}
        for nid in n_ids:
            layers.setdefault(depth[nid], []).append(nid)
        max_w = max((sizes[nid][0] for nid in n_ids), default=150.0)
        col_gap = max(270.0, max_w + 110.0)
        row_gap = 155.0
        for col in sorted(layers.keys()):
            col_nodes = layers[col]
            m = len(col_nodes)
            for idx, nid in enumerate(col_nodes):
                pos[nid] = [col * col_gap, (idx - (m - 1) / 2.0) * row_gap]
    else:
        # 3+ loops: initialize loops on spaced circles, then deterministic force relaxation
        L = len(loops)
        ring_r = 280.0 + L * 40.0
        for li, lp in enumerate(loops):
            lang = -math.pi / 2.0 + 2.0 * math.pi * li / L
            lcx, lcy = ring_r * math.cos(lang), ring_r * math.sin(lang)
            lnodes = [nid for nid in lp.get("nodes") or [] if nid in n_map]
            sub_r = max(140.0, len(lnodes) * 32.0)
            for i, nid in enumerate(lnodes):
                if nid not in pos:
                    ang = lang + 2.0 * math.pi * i / max(1, len(lnodes))
                    pos[nid] = [lcx + sub_r * math.cos(ang), lcy + sub_r * math.sin(ang)]
        _place_satellites(pos, n_ids, neighbors, sizes)
        _relax_forces(pos, n_ids, edges, sizes, rng, iterations=140)

    # Final universal bounding-box separation pass (guarantees zero node overlaps)
    _resolve_node_overlaps(pos, n_ids, sizes, pad_x=54.0, pad_y=46.0)
    return {nid: (round(p[0], 1), round(p[1], 1)) for nid, p in pos.items()}


def _place_arc_nodes(pos, node_list, center_x, center_y, rx, ry, start_ang, end_ang):
    m = len(node_list)
    if m == 0:
        return
    if m == 1:
        mid = (start_ang + end_ang) / 2.0
        pos[node_list[0]] = [center_x + rx * math.cos(mid), center_y + ry * math.sin(mid)]
        return
    for i, nid in enumerate(node_list):
        t = i / (m - 1)
        ang = start_ang + (end_ang - start_ang) * t
        pos[nid] = [center_x + rx * math.cos(ang), center_y + ry * math.sin(ang)]


def _place_satellites(pos, n_ids, neighbors, sizes):
    """Place nodes not yet in `pos` radially outward from their placed neighbors."""
    unplaced = [nid for nid in n_ids if nid not in pos]
    if not unplaced:
        return
    if not pos:
        for i, nid in enumerate(unplaced):
            pos[nid] = [i * 260.0, 0.0]
        return

    # Compute global centroid of placed nodes
    gcx = sum(p[0] for p in pos.values()) / len(pos)
    gcy = sum(p[1] for p in pos.values()) / len(pos)

    for _pass in range(len(unplaced) + 1):
        remaining = []
        for nid in unplaced:
            placed_nb = [nb for nb in neighbors.get(nid, ()) if nb in pos]
            if placed_nb:
                ax = sum(pos[nb][0] for nb in placed_nb) / len(placed_nb)
                ay = sum(pos[nb][1] for nb in placed_nb) / len(placed_nb)
                vx, vy = ax - gcx, ay - gcy
                dist = math.hypot(vx, vy)
                if dist < 10.0:
                    vx, vy = 0.0, -1.0
                else:
                    vx, vy = vx / dist, vy / dist
                step = max(210.0, sizes[nid][0] * 0.85 + 95.0)
                pos[nid] = [ax + vx * step, ay + vy * step]
            else:
                remaining.append(nid)
        if not remaining or len(remaining) == len(unplaced):
            for idx, nid in enumerate(remaining):
                pos[nid] = [gcx + (idx - len(remaining) / 2.0) * 260.0, gcy - 260.0]
            break
        unplaced = remaining


def _relax_forces(pos, n_ids, edges, sizes, rng, iterations=120):
    k_ideal = 275.0
    for it in range(iterations):
        disp = {nid: [0.0, 0.0] for nid in n_ids}
        # Repulsion
        for i in range(len(n_ids)):
            u = n_ids[i]
            for j in range(i + 1, len(n_ids)):
                v = n_ids[j]
                dx = pos[u][0] - pos[v][0]
                dy = pos[u][1] - pos[v][1]
                dist = math.hypot(dx, dy)
                if dist < 1.0:
                    dx, dy = rng.uniform(-1, 1), rng.uniform(-1, 1)
                    dist = math.hypot(dx, dy) or 1.0
                min_d = (sizes[u][0] + sizes[v][0]) / 2.0 + 95.0
                rep = (k_ideal * k_ideal) / dist
                if dist < min_d:
                    rep *= 2.5
                fx, fy = (dx / dist) * rep, (dy / dist) * rep
                disp[u][0] += fx
                disp[u][1] += fy
                disp[v][0] -= fx
                disp[v][1] -= fy
        # Spring attraction along edges
        for e in edges:
            u, v = e["from"], e["to"]
            if u not in pos or v not in pos or u == v:
                continue
            dx = pos[u][0] - pos[v][0]
            dy = pos[u][1] - pos[v][1]
            dist = math.hypot(dx, dy) or 1.0
            att = (dist * dist) / (k_ideal * 1.15)
            fx, fy = (dx / dist) * att, (dy / dist) * att
            disp[u][0] -= fx
            disp[u][1] -= fy
            disp[v][0] += fx
            disp[v][1] += fy
        temp = 38.0 * (1.0 - it / iterations) + 2.0
        for nid in n_ids:
            dx, dy = disp[nid]
            d = math.hypot(dx, dy) or 1.0
            step = min(d, temp)
            pos[nid][0] += (dx / d) * step
            pos[nid][1] += (dy / d) * step


def _resolve_node_overlaps(pos, n_ids, sizes, pad_x=54.0, pad_y=46.0):
    for _ in range(80):
        moved = False
        for i in range(len(n_ids)):
            u = n_ids[i]
            wu, hu = sizes[u]
            for j in range(i + 1, len(n_ids)):
                v = n_ids[j]
                wv, hv = sizes[v]
                dx = pos[v][0] - pos[u][0]
                dy = pos[v][1] - pos[u][1]
                need_x = (wu + wv) / 2.0 + pad_x
                need_y = (hu + hv) / 2.0 + pad_y
                ox = need_x - abs(dx)
                oy = need_y - abs(dy)
                if ox > 0 and oy > 0:
                    moved = True
                    if ox < oy:
                        push = (ox / 2.0 + 2.0) * (1.0 if dx >= 0 else -1.0)
                        pos[u][0] -= push
                        pos[v][0] += push
                    else:
                        push = (oy / 2.0 + 2.0) * (1.0 if dy >= 0 else -1.0)
                        pos[u][1] -= push
                        pos[v][1] += push
        if not moved:
            break


# =============================================================================
# 5. Excalidraw Systems Map Builder
# =============================================================================

class SystemsMapBuilder:
    def __init__(self, spec: dict, mode: str = "obsidian", seed: int = 20261217):
        self.spec = spec
        self.mode = mode
        self.rng = random.Random(seed)
        self.elements = []
        self.used_text_ids = set()
        self.seed = seed

        # Normalized graph data
        self.nodes = []
        self.node_map = {}
        self.edges = []
        self.loops = []

    def _new_seed(self) -> int:
        return self.rng.randint(10_000_000, 999_999_999)

    def _new_text_id(self) -> str:
        """Generate a strict 8-char alphanumeric ID ([A-Za-z0-9]{8}) for Obsidian safety."""
        alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
        while True:
            tid = "".join(self.rng.choice(alphabet) for _ in range(8))
            if tid not in self.used_text_ids:
                self.used_text_ids.add(tid)
                return tid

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
        sw: float = 2,
        style: str = "solid",
        roundness=None,
        roughness: int = 0,
        opacity: int = 100,
        order=None,
    ) -> dict:
        el = {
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
            "seed": self._new_seed(),
            "version": 1,
            "isDeleted": False,
            "boundElements": None,
            "updated": 1,
            "link": None,
            "locked": False,
        }
        if self.mode == "animated" and order is not None:
            el["customData"] = {"animate": {"order": int(order), "duration": 500}}
        return el

    def _add_text_centered(self, text: str, cx: float, cy: float, fs: int, color: str, align: str = "center", order=None):
        clean = sanitize_excalidraw_text(text)
        w = est_text_w(clean, fs)
        h = est_text_h(clean, fs)
        x = (cx - w / 2.0) if align == "center" else cx
        y = cy - h / 2.0
        el = self._base_el(self._new_text_id(), "text", x, y, w, h, color, sw=1, order=order)
        el.update({
            "text": clean,
            "fontSize": fs,
            "fontFamily": 5,
            "textAlign": align,
            "verticalAlign": "middle",
            "containerId": None,
            "originalText": clean,
            "autoResize": True,
            "lineHeight": 1.25,
        })
        self.elements.append(el)
        return el

    def _add_line(self, eid: str, x1: float, y1: float, x2: float, y2: float, color: str, sw: float = 2.0, style: str = "solid", order=None):
        dx, dy = x2 - x1, y2 - y1
        el = self._base_el(eid, "line", x1, y1, abs(dx), abs(dy), color, sw=sw, style=style, order=order)
        el.update({
            "points": [[0, 0], [round(dx, 1), round(dy, 1)]],
            "lastCommittedPoint": None,
            "startBinding": None,
            "endBinding": None,
            "startArrowhead": None,
            "endArrowhead": None,
        })
        self.elements.append(el)
        return el

    def _add_curved_arrow(self, eid: str, pts_abs: list, color: str, sw: float = 2.4, style: str = "solid", order=None):
        ox, oy = pts_abs[0]
        rel = [[round(p[0] - ox, 1), round(p[1] - oy, 1)] for p in pts_abs]
        xs = [p[0] for p in pts_abs]
        ys = [p[1] for p in pts_abs]
        el = self._base_el(
            eid,
            "arrow",
            ox,
            oy,
            max(xs) - min(xs),
            max(ys) - min(ys),
            color,
            sw=sw,
            style=style,
            roundness={"type": 2},
            roughness=0,
            order=order,
        )
        el.update({
            "points": rel,
            "lastCommittedPoint": None,
            "startBinding": None,
            "endBinding": None,
            "startArrowhead": None,
            "endArrowhead": "arrow",
        })
        self.elements.append(el)
        return el

    def _normalize_spec(self):
        raw_nodes = self.spec.get("nodes") or []
        raw_edges = self.spec.get("edges") or []
        raw_loops = self.spec.get("loops") or []

        label_to_id = {}
        nodes = []
        node_map = {}

        def add_node(nd: dict):
            nid = str(nd.get("id") or nd.get("label") or "").strip()
            lbl = str(nd.get("label") or nid).strip()
            if not nid:
                return None
            if nid in node_map:
                return nid
            ntype = str(nd.get("type") or "variable").lower()
            if ntype not in NODE_STYLES:
                ntype = "variable"
            entry = {
                "id": nid,
                "label": lbl,
                "type": ntype,
                "pos": nd.get("pos"),
            }
            nodes.append(entry)
            node_map[nid] = entry
            label_to_id[lbl] = nid
            label_to_id[sanitize_excalidraw_text(lbl)] = nid
            return nid

        for nd in raw_nodes:
            add_node(nd)

        def resolve_ref(ref: str):
            r = str(ref).strip()
            if r in node_map:
                return r
            if r in label_to_id:
                return label_to_id[r]
            clean = sanitize_excalidraw_text(r)
            if clean in label_to_id:
                return label_to_id[clean]
            # Auto-register node referenced by edge/loop
            return add_node({"id": r, "label": r, "type": "variable"})

        edges = []
        for idx, ed in enumerate(raw_edges):
            s = resolve_ref(ed["from"])
            d = resolve_ref(ed["to"])
            if not s or not d or s == d:
                continue
            pol_raw = str(ed.get("polarity", "+")).strip()
            pol = "-" if pol_raw in ("-", "−", "neg", "negative") else "+"
            edges.append({
                "idx": idx,
                "from": s,
                "to": d,
                "polarity": pol,
                "delay": bool(ed.get("delay", False)),
                "highlight": bool(ed.get("highlight", False)),
                "label": str(ed.get("label") or "").strip(),
                "curve": ed.get("curve"),
            })

        loops = []
        for idx, lp in enumerate(raw_loops):
            lid = str(lp.get("id") or f"L-{idx + 1}").strip().upper()
            ltype = str(lp.get("type") or ("R" if lid.startswith("R") else "B")).strip().upper()
            if ltype not in ("R", "B"):
                ltype = "R"
            lnodes = [resolve_ref(x) for x in (lp.get("nodes") or []) if str(x).strip()]
            if len(lnodes) >= 2 and lnodes[0] == lnodes[-1]:
                lnodes = lnodes[:-1]
            loops.append({
                "id": lid,
                "type": ltype,
                "name": str(lp.get("name") or "").strip(),
                "nodes": lnodes,
            })

        self.nodes = nodes
        self.node_map = node_map
        self.edges = edges
        self.loops = loops

    def build(self) -> dict:
        self._normalize_spec()
        if not self.nodes:
            raise ValueError("Input systems map has no nodes.")

        # 1. Compute clean layout in local coordinates
        raw_pos = compute_layout(self.nodes, self.edges, self.loops, seed=self.seed)
        node_dims = {n["id"]: _node_box_size(n) for n in self.nodes}

        # Normalize canvas origin so graph sits comfortably below title
        min_x = min(raw_pos[n["id"]][0] - node_dims[n["id"]][0] / 2.0 for n in self.nodes)
        max_x = max(raw_pos[n["id"]][0] + node_dims[n["id"]][0] / 2.0 for n in self.nodes)
        min_y = min(raw_pos[n["id"]][1] - node_dims[n["id"]][1] / 2.0 for n in self.nodes)
        max_y = max(raw_pos[n["id"]][1] + node_dims[n["id"]][1] / 2.0 for n in self.nodes)

        left_pad = 130.0
        top_pad = 195.0
        shift_x = left_pad - min_x
        shift_y = top_pad - min_y

        pos = {nid: (raw_pos[nid][0] + shift_x, raw_pos[nid][1] + shift_y) for nid in raw_pos}
        graph_min_x = min_x + shift_x
        graph_max_x = max_x + shift_x
        graph_max_y = max_y + shift_y
        graph_cx = (graph_min_x + graph_max_x) / 2.0

        # 2. Title & Subtitle
        title = sanitize_excalidraw_text(self.spec.get("title") or "系統思考・因果迴路圖")
        subtitle = sanitize_excalidraw_text(
            self.spec.get("subtitle")
            or "因果迴路圖「CLD」｜「+」同向、「−」反向、「//」時間延遲｜R 增強迴路 × B 調節迴路"
        )
        self._add_text_centered(title, graph_cx, 62.0, 28, "#0f172a", order=1)
        if subtitle:
            self._add_text_centered(subtitle, graph_cx, 102.0, 15, "#475569", order=1)

        # Track occupied bounding boxes for badge/polarity collision avoidance
        node_boxes = {}
        occupied_boxes = []

        # 3. Render Nodes (order=2)
        for idx, nd in enumerate(self.nodes):
            nid = nd["id"]
            ntype = nd["type"]
            st = NODE_STYLES[ntype]
            cx, cy = pos[nid]
            w, h, fs = node_dims[nid]
            x, y = cx - w / 2.0, cy - h / 2.0

            self.elements.append(
                self._base_el(
                    f"node-{idx + 1}",
                    "rectangle",
                    x,
                    y,
                    w,
                    h,
                    st["stroke"],
                    bg=st["bg"],
                    sw=st["sw"],
                    style=st["style"],
                    roundness=st["roundness"],
                    roughness=0,
                    order=2,
                )
            )
            # For Stock nodes, draw an inner frame line to evoke classic System Dynamics stock box
            if ntype == "stock":
                inset = 5.0
                self.elements.append(
                    self._base_el(
                        f"stock-in-{idx + 1}",
                        "rectangle",
                        x + inset,
                        y + inset,
                        w - 2 * inset,
                        h - 2 * inset,
                        st["stroke"],
                        bg="transparent",
                        sw=1.2,
                        style="solid",
                        roundness=None,
                        roughness=0,
                        order=2,
                    )
                )

            self._add_text_centered(nd["label"], cx, cy, fs, st["text"], order=2)
            bbox = (x, y, x + w, y + h)
            node_boxes[nid] = bbox
            occupied_boxes.append(bbox)

        # Precompute loop centroids & edge-to-loop membership for outward curve bowing
        loop_centroids = []
        edge_loop_centroids = {}
        for lp in self.loops:
            lnodes = [nid for nid in lp["nodes"] if nid in pos]
            if len(lnodes) >= 2:
                lcx = sum(pos[nid][0] for nid in lnodes) / len(lnodes)
                lcy = sum(pos[nid][1] for nid in lnodes) / len(lnodes)
            else:
                lcx, lcy = graph_cx, (top_pad + graph_max_y) / 2.0
            loop_centroids.append((lcx, lcy))
            for k in range(len(lnodes)):
                u = lnodes[k]
                v = lnodes[(k + 1) % len(lnodes)]
                edge_loop_centroids.setdefault((u, v), []).append((lcx, lcy))

        # Group edges by unordered & directed pairs to handle bidirectional / parallel edges cleanly
        pair_counts = {}
        dir_groups = {}
        for e in self.edges:
            dir_groups.setdefault((e["from"], e["to"]), []).append(e)
            key = tuple(sorted((e["from"], e["to"])))
            pair_counts[key] = pair_counts.get(key, 0) + 1

        # 4. Render Causal Arrows + Polarity Badges + Delay Marks (order=3)
        edge_curves_pts = []
        for ei, e in enumerate(self.edges):
            u, v = e["from"], e["to"]
            x1, y1 = pos[u]
            x2, y2 = pos[v]
            dx, dy = x2 - x1, y2 - y1
            dist = math.hypot(dx, dy) or 1.0
            # Left-hand normal of u -> v
            nx, ny = -dy / dist, dx / dist

            # Determine curvature magnitude & sign
            has_reverse = (v, u) in dir_groups
            siblings = dir_groups[(u, v)]
            sib_idx = siblings.index(e)
            sib_cnt = len(siblings)

            if e.get("curve") is not None:
                bend_ratio = float(e["curve"])
            else:
                base_bend = 0.22 if has_reverse else 0.17
                # Determine outward sign relative to loop centroid (if part of a loop)
                sign = 1.0
                if (u, v) in edge_loop_centroids and not has_reverse:
                    lcx, lcy = edge_loop_centroids[(u, v)][0]
                    mx, my = (x1 + x2) / 2.0, (y1 + y2) / 2.0
                    # Vector from centroid to midpoint
                    out_dot = (mx - lcx) * nx + (my - lcy) * ny
                    sign = 1.0 if out_dot >= 0 else -1.0
                elif has_reverse:
                    # Guaranteed opposite bow for A->B vs B->A: left-hand normal naturally separates both!
                    sign = 1.0
                else:
                    # Slight outward bow relative to overall graph center
                    mx, my = (x1 + x2) / 2.0, (y1 + y2) / 2.0
                    gcy_mid = (top_pad + graph_max_y) / 2.0
                    out_dot = (mx - graph_cx) * nx + (my - gcy_mid) * ny
                    sign = 1.0 if out_dot >= 0 else -1.0

                if sib_cnt > 1:
                    # Fan parallel same-direction edges cleanly
                    offset = (sib_idx - (sib_cnt - 1) / 2.0)
                    bend_ratio = sign * base_bend + offset * 0.22
                else:
                    bend_ratio = sign * base_bend

            bend_px = bend_ratio * dist
            # Clamp bend so very long arcs stay graceful
            bend_px = max(-145.0, min(145.0, bend_px))
            ctrl = ((x1 + x2) / 2.0 + nx * bend_px, (y1 + y2) / 2.0 + ny * bend_px)

            # Clip start and end cleanly to node bounding-box perimeters
            wu, hu, _ = node_dims[u]
            wv, hv, _ = node_dims[v]
            sdx, sdy = ctrl[0] - x1, ctrl[1] - y1
            sL = math.hypot(sdx, sdy) or 1.0
            p0 = ray_box_exit(x1, y1, wu, hu, sdx / sL, sdy / sL, pad=7.0)

            edx, edy = ctrl[0] - x2, ctrl[1] - y2
            eL = math.hypot(edx, edy) or 1.0
            p2 = ray_box_exit(x2, y2, wv, hv, edx / eL, edy / eL, pad=9.0)

            # Recompute gentle control point between clipped endpoints
            mid_clipped = ((p0[0] + p2[0]) / 2.0, (p0[1] + p2[1]) / 2.0)
            p1 = (mid_clipped[0] + nx * bend_px * 0.85, mid_clipped[1] + ny * bend_px * 0.85)

            # Sample 5 points on quadratic Bezier for ultra-smooth Excalidraw arrow
            pts = [quad_bezier(p0, p1, p2, t) for t in (0.0, 0.25, 0.5, 0.75, 1.0)]
            edge_curves_pts.append((p0, p1, p2, pts))

            src_is_iv = self.node_map[u]["type"] == "intervention"
            if src_is_iv:
                ecolor = EDGE_COLORS["intervention"]
                estyle = "dashed"
                esw = 2.4
            elif e["highlight"]:
                ecolor = EDGE_COLORS["highlight"]
                estyle = "solid"
                esw = 3.2
            else:
                ecolor = EDGE_COLORS[e["polarity"]]
                estyle = "solid"
                esw = 2.3

            ord_edge = 4 if src_is_iv else 3
            self._add_curved_arrow(f"arrow-e{ei + 1}", pts, ecolor, sw=esw, style=estyle, order=ord_edge)

            # Polarity badge (+ / −) near t = 0.76, offset outward along curve normal
            pol_pt = quad_bezier(p0, p1, p2, 0.76)
            tx, ty = quad_bezier_tangent(p0, p1, p2, 0.76)
            onx, ony = -ty, tx
            if bend_px < 0:
                onx, ony = -onx, -ony
            pol_sym = "＋" if e["polarity"] == "+" else "−"
            badge_r = 12.0
            pol_cx, pol_cy = self._place_non_overlapping(
                pol_pt[0] + onx * 20.0,
                pol_pt[1] + ony * 20.0,
                badge_r * 2,
                badge_r * 2,
                occupied_boxes,
                prefer_dir=(onx, ony),
            )
            self.elements.append(
                self._base_el(
                    f"pol-bg-e{ei + 1}",
                    "ellipse",
                    pol_cx - badge_r,
                    pol_cy - badge_r,
                    badge_r * 2,
                    badge_r * 2,
                    ecolor,
                    bg="#ffffff",
                    sw=1.5,
                    roughness=0,
                    order=ord_edge,
                )
            )
            self._add_text_centered(pol_sym, pol_cx, pol_cy, 15, ecolor, order=ord_edge)
            occupied_boxes.append((pol_cx - badge_r, pol_cy - badge_r, pol_cx + badge_r, pol_cy + badge_r))

            # Optional Delay Mark (//) at midpoint t = 0.50
            if e["delay"]:
                mid_pt = quad_bezier(p0, p1, p2, 0.50)
                mtx, mty = quad_bezier_tangent(p0, p1, p2, 0.50)
                mnx, mny = -mty, mtx
                bar_half = 11.0
                for bi, off in enumerate((-4.5, +4.5)):
                    bx = mid_pt[0] + mtx * off
                    by = mid_pt[1] + mty * off
                    self._add_line(
                        f"delay-e{ei + 1}-{bi + 1}",
                        bx - mnx * bar_half,
                        by - mny * bar_half,
                        bx + mnx * bar_half,
                        by + mny * bar_half,
                        ecolor,
                        sw=2.8,
                        order=ord_edge,
                    )

            # Optional edge short label near midpoint
            if e["label"]:
                mid_pt = quad_bezier(p0, p1, p2, 0.48)
                mtx, mty = quad_bezier_tangent(p0, p1, p2, 0.48)
                lnx, lny = (-mty, mtx) if bend_px >= 0 else (mty, -mtx)
                lw = est_text_w(e["label"], 14)
                lh = est_text_h(e["label"], 14)
                lcx, lcy = self._place_non_overlapping(
                    mid_pt[0] + lnx * 24.0,
                    mid_pt[1] + lny * 24.0,
                    lw + 6,
                    lh + 4,
                    occupied_boxes,
                    prefer_dir=(lnx, lny),
                )
                self._add_text_centered(e["label"], lcx, lcy, 14, "#475569", order=ord_edge)
                occupied_boxes.append((lcx - lw / 2, lcy - lh / 2, lcx + lw / 2, lcy + lh / 2))

        # 5. Render Loop Badges (R-1 / B-1 + Functional Phrase, order=4)
        for li, lp in enumerate(self.loops):
            lcx, lcy = loop_centroids[li]
            lst = LOOP_STYLES[lp["type"]]
            lid_txt = lp["id"]
            lname_txt = sanitize_excalidraw_text(lp["name"]) if lp["name"] else ("增強迴路" if lp["type"] == "R" else "調節迴路")
            ring_w = max(84.0, est_text_w(lname_txt, 14) + 28.0, est_text_w(lid_txt, 17) + 32.0)
            ring_h = max(68.0, 56.0 + (est_text_h(lname_txt, 14) - 18.0))
            bcx, bcy = self._place_non_overlapping(lcx, lcy, ring_w, ring_h, occupied_boxes, prefer_dir=(0.0, -1.0))

            self.elements.append(
                self._base_el(
                    f"loop-ring-{li + 1}",
                    "ellipse",
                    bcx - ring_w / 2.0,
                    bcy - ring_h / 2.0,
                    ring_w,
                    ring_h,
                    lst["stroke"],
                    bg=lst["bg"],
                    sw=2.2,
                    style="dashed",
                    roughness=0,
                    order=4,
                )
            )
            self._add_text_centered(lid_txt, bcx, bcy - 11.0, 17, lst["text"], order=4)
            self._add_text_centered(lname_txt, bcx, bcy + 12.0, 14, lst["text"], order=4)
            occupied_boxes.append((bcx - ring_w / 2.0, bcy - ring_h / 2.0, bcx + ring_w / 2.0, bcy + ring_h / 2.0))

        # 6. Bottom Narrative, Archetype, Leverage & Legend Panel (order=5)
        max_el_y = max((el["y"] + el["height"] for el in self.elements), default=graph_max_y)
        panel_top = max_el_y + 46.0
        panel_w = max(760.0, min(1080.0, graph_max_x - graph_min_x + 120.0))
        panel_x = graph_cx - panel_w / 2.0

        meta_lines = []
        if self.spec.get("narrative"):
            meta_lines.append(f"系統敘事：{self.spec['narrative']}")
        if self.spec.get("archetype"):
            meta_lines.append(f"辨識基模：{self.spec['archetype']}")
        if self.spec.get("leverage"):
            meta_lines.append(f"非參數層槓桿方向：{self.spec['leverage']}")

        if meta_lines:
            wrapped = "\n".join(wrap_text_lines(sanitize_excalidraw_text(ln), panel_w - 48.0, 15) for ln in meta_lines)
            txt_h = est_text_h(wrapped, 15)
            box_h = txt_h + 28.0
            self.elements.append(
                self._base_el(
                    "narrative-panel",
                    "rectangle",
                    panel_x,
                    panel_top,
                    panel_w,
                    box_h,
                    "#cbd5e1",
                    bg="#f8fafc",
                    sw=1.5,
                    roundness={"type": 3},
                    roughness=0,
                    order=5,
                )
            )
            self._add_text_centered(wrapped, panel_x + 24.0, panel_top + box_h / 2.0, 15, "#334155", align="left", order=5)
            legend_y = panel_top + box_h + 28.0
        else:
            legend_y = panel_top + 10.0

        legend = "圖例：圓角灰框 變數｜藍色雙框 存量｜黃色虛線 平衡目標｜綠色框 對策介入｜＋ 同向｜− 反向｜// 時間延遲｜R 增強迴路｜B 調節迴路"
        self._add_text_centered(legend, graph_cx, legend_y, 14, "#64748b", order=5)

        source_url = (
            "https://github.com/zsviczian/obsidian-excalidraw-plugin/releases/tag/2.20.4"
            if self.mode == "obsidian"
            else "https://excalidraw.com"
        )
        return {
            "type": "excalidraw",
            "version": 2,
            "source": source_url,
            "elements": self.elements,
            "appState": {
                "gridSize": None,
                "viewBackgroundColor": "#ffffff",
            },
            "files": {},
        }

    def _place_non_overlapping(self, cx: float, cy: float, w: float, h: float, occupied: list, prefer_dir=(0.0, -1.0)):
        """Spiral-nudge a small label/badge away from existing occupied bounding boxes."""
        def collides(tx, ty):
            cand = (tx - w / 2.0, ty - h / 2.0, tx + w / 2.0, ty + h / 2.0)
            return any(boxes_overlap(cand, ob, pad=5.0) for ob in occupied)

        if not collides(cx, cy):
            return cx, cy

        # First try stepping along preferred normal direction
        px, py = prefer_dir
        pL = math.hypot(px, py) or 1.0
        px, py = px / pL, py / pL
        for r in (14.0, 26.0, 38.0, 52.0):
            if not collides(cx + px * r, cy + py * r):
                return cx + px * r, cy + py * r
            if not collides(cx - px * r, cy - py * r):
                return cx - px * r, cy - py * r

        # Radial spiral fallback
        for r in (20.0, 36.0, 54.0, 74.0, 96.0):
            for deg in range(0, 360, 30):
                rad = math.radians(deg)
                tx, ty = cx + r * math.cos(rad), cy + r * math.sin(rad)
                if not collides(tx, ty):
                    return tx, ty
        return cx, cy


# =============================================================================
# 6. Automated Rule, Polarity Parity & Geometric Verification
# =============================================================================

def verify_systems_map(data: dict, builder: SystemsMapBuilder) -> dict:
    elements = data["elements"]
    text_els = [e for e in elements if e["type"] == "text"]
    node_els = [e for e in elements if e["id"].startswith("node-")]

    # 1. Strict 8-char alphanumeric ID check for all text elements
    bad_ids = [e["id"] for e in text_els if not re.fullmatch(r"[A-Za-z0-9]{8}", e["id"])]

    # 2. Node-to-node overlap check
    node_overlaps = []
    for i in range(len(node_els)):
        a = node_els[i]
        ba = (a["x"], a["y"], a["x"] + a["width"], a["y"] + a["height"])
        for j in range(i + 1, len(node_els)):
            b = node_els[j]
            bb = (b["x"], b["y"], b["x"] + b["width"], b["y"] + b["height"])
            if boxes_overlap(ba, bb, pad=10.0):
                node_overlaps.append((a["id"], b["id"]))

    # 3. Text-to-text overlap check
    text_overlaps = []
    for i in range(len(text_els)):
        a = text_els[i]
        ba = (a["x"], a["y"], a["x"] + a["width"], a["y"] + a["height"])
        for j in range(i + 1, len(text_els)):
            b = text_els[j]
            bb = (b["x"], b["y"], b["x"] + b["width"], b["y"] + b["height"])
            if boxes_overlap(ba, bb, pad=1.0):
                text_overlaps.append((a["text"], b["text"]))

    # 4. Mathematical R/B negative-link parity verification & closed-loop edge check
    edge_lookup = {}
    for e in builder.edges:
        edge_lookup.setdefault((e["from"], e["to"]), []).append(e)

    missing_loop_edges = []
    loop_polarity_mismatches = []
    for lp in builder.loops:
        lnodes = lp["nodes"]
        if len(lnodes) < 2:
            continue
        neg_cnt = 0
        ok = True
        for k in range(len(lnodes)):
            u = lnodes[k]
            v = lnodes[(k + 1) % len(lnodes)]
            if (u, v) not in edge_lookup:
                missing_loop_edges.append((lp["id"], f"{u} -> {v}"))
                ok = False
            else:
                # Use first matching edge polarity
                if edge_lookup[(u, v)][0]["polarity"] == "-":
                    neg_cnt += 1
        if ok:
            expected = "R" if (neg_cnt % 2 == 0) else "B"
            if lp["type"] != expected:
                loop_polarity_mismatches.append({
                    "loop": lp["id"],
                    "declared": lp["type"],
                    "expected": expected,
                    "negative_edges": neg_cnt,
                })

    # 5. CLD best-practice soft notices (non-fatal)
    action_variables = []
    var_count = 0
    for nd in builder.nodes:
        if nd["type"] == "variable":
            var_count += 1
            if nd["label"].startswith(ACTION_PREFIXES):
                action_variables.append(nd["label"])

    complexity_notices = []
    if var_count > 15:
        complexity_notices.append(f"變數數量 {var_count} > 15（建議精簡以避免分析癱瘓）")
    if len(builder.loops) > 5:
        complexity_notices.append(f"迴路數量 {len(builder.loops)} > 5（建議拆圖或聚焦核心迴路）")

    return {
        "total_elements": len(elements),
        "node_count": len(builder.nodes),
        "edge_count": len(builder.edges),
        "loop_count": len(builder.loops),
        "text_count": len(text_els),
        "bad_text_ids": bad_ids,
        "node_overlaps": node_overlaps,
        "text_overlaps": text_overlaps,
        "missing_loop_edges": missing_loop_edges,
        "loop_polarity_mismatches": loop_polarity_mismatches,
        "action_variable_notices": action_variables,
        "complexity_notices": complexity_notices,
    }


# =============================================================================
# 7. Output Serializers & CLI Entry Point
# =============================================================================

def format_obsidian_md(data: dict, compress: bool = True) -> str:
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
        "%%"
    )


def main():
    parser = argparse.ArgumentParser(
        description="Generate Excalidraw Systems Maps / Causal Loop Diagrams (CLD) with R/B parity & collision verification."
    )
    parser.add_argument("input", help="Input file (.md DSL or .json spec, or '-' for JSON stdin)")
    parser.add_argument("-o", "--output", help="Output file path (auto-named if omitted)")
    parser.add_argument(
        "--mode",
        choices=["obsidian", "standard", "animated"],
        default="obsidian",
        help="Output mode: obsidian (.systems-map.excalidraw.md), standard (.excalidraw), or animated (.animate.excalidraw)",
    )
    parser.add_argument("--uncompressed", action="store_true", help="Write plain json instead of compressed-json in obsidian mode")
    parser.add_argument("--seed", type=int, default=20261217, help="Random seed for deterministic IDs/layout")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero if any geometric or R/B parity check fails")
    args = parser.parse_args()

    if args.input == "-":
        raw = sys.stdin.read()
        spec = json.loads(raw)
        stem = "systems-map"
    else:
        with open(args.input, "r", encoding="utf-8") as f:
            raw = f.read()
        stem = os.path.splitext(os.path.basename(args.input))[0]
        stem = re.sub(r"[-_.]?(?:systems[-_]?map|cld)$", "", stem, flags=re.I) or stem
        if args.input.lower().endswith(".json"):
            spec = json.loads(raw)
        else:
            spec = parse_markdown_systems_map(raw, fallback_title=stem)

    builder = SystemsMapBuilder(spec, mode=args.mode, seed=args.seed)
    data = builder.build()
    report = verify_systems_map(data, builder)

    if args.output:
        out_path = args.output
    else:
        ext = (
            ".systems-map.excalidraw.md"
            if args.mode == "obsidian"
            else (".animate.excalidraw" if args.mode == "animated" else ".systems-map.excalidraw")
        )
        out_dir = os.path.dirname(os.path.abspath(args.input)) if args.input != "-" else os.getcwd()
        out_path = os.path.join(out_dir, f"{stem}{ext}")

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    if args.mode == "obsidian":
        content = format_obsidian_md(data, compress=not args.uncompressed)
    else:
        content = json.dumps(data, ensure_ascii=False, indent=2)

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(content)

    print(f"Saved: {out_path}")
    print(
        f"Elements: {report['total_elements']} | Nodes: {report['node_count']} | "
        f"Edges: {report['edge_count']} | Loops: {report['loop_count']} | Texts: {report['text_count']}"
    )
    print(
        f"Checks -> bad_text_ids={len(report['bad_text_ids'])}, "
        f"node_overlaps={len(report['node_overlaps'])}, "
        f"text_overlaps={len(report['text_overlaps'])}, "
        f"missing_loop_edges={len(report['missing_loop_edges'])}, "
        f"loop_polarity_mismatches={len(report['loop_polarity_mismatches'])}"
    )
    if report["action_variable_notices"]:
        print(f"[NOTICE] Action-like variable names (consider neutral noun or type='intervention'): {report['action_variable_notices']}")
    if report["complexity_notices"]:
        print(f"[NOTICE] Complexity: {report['complexity_notices']}")

    has_err = any([
        report["bad_text_ids"],
        report["node_overlaps"],
        report["text_overlaps"],
        report["missing_loop_edges"],
        report["loop_polarity_mismatches"],
    ])
    if has_err:
        print(f"[ERROR] Verification details: {json.dumps(report, ensure_ascii=False)}", file=sys.stderr)
        if args.strict:
            sys.exit(1)


if __name__ == "__main__":
    main()
