#!/usr/bin/env python3
"""
Excalidraw Mind Map Engine (底線節點 × 零過衝單調曲線 × 自動碰撞驗證)

Strictly implements the Mind Map Rules:
  - Built-in Specification: ../references/mindmap-rules.md
  - Optional Workspace Override: .agents/rules/mindmap-rules.md

Features:
  - Pure Python 3 standard library (zero external dependencies)
  - Supports both Markdown outlines (.md) and structured JSON specs (.json)
  - Supports Obsidian (.excalidraw.md with compressed-json), Standard (.excalidraw),
    and Animated (.animate.excalidraw) output modes
  - Clockwise main branches (1 o'clock -> 11 o'clock) with Six Thinking Hats colors
  - Underline-only branch nodes (center topic retains frame)
  - 9-point Smoothstep monotonic S-curves (zero Catmull-Rom overshoot / zero loops)
  - Hierarchical font sizing: Center 1.2x (24px), Main 1.0x (20px),
    Sub 0.8x (16px), Level 3+ 0.7x (14px)
  - Summary brackets & rounded pill boxes (single node, sibling ranges, and
    recursive child branches off summaries)
  - Optional explicit branch side (right/left) for asymmetric balanced layouts
  - Standalone floating topics (detached starburst/rounded mini-mindmaps)
  - Topic note ≡ vector badges + Obsidian native ## Element Links
  - Smart direct & outer-perimeter routing for cross-hierarchy dashed curved links
  - Strict 8-char alphanumeric IDs for all text elements (Obsidian parser safe)
  - Automated geometric verification (overshoot, curve intersections, text overlaps)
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
    elif next_val == 2:
        return ""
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
# 2. Six Thinking Hats Color Palette & Text Utilities
# =============================================================================

HATS = {
    "yellow": {"line": "#d97706", "text": "#92400e", "fill": "#fff3bf", "zh": "黃"},
    "green":  {"line": "#2f9e44", "text": "#166534", "fill": "#b2f2bb", "zh": "綠"},
    "blue":   {"line": "#1971c2", "text": "#1e40af", "fill": "#a5d8ff", "zh": "藍"},
    "red":    {"line": "#e03131", "text": "#991b1b", "fill": "#ffc9c9", "zh": "紅"},
    "black":  {"line": "#1f2937", "text": "#111827", "fill": "#e5e7eb", "zh": "黑"},
    "white":  {"line": "#64748b", "text": "#1e293b", "fill": "#f8f9fa", "zh": "白"},
}

DEFAULT_HAT_CYCLE = ["yellow", "green", "blue", "red", "black", "white"]


def sanitize_excalidraw_text(text: str) -> str:
    """Apply SKILL.md typography rules: replace ASCII quotes/parens with fullwidth."""
    text = text.strip()
    # Replace pairs of "..." with 『...』
    text = re.sub(r'"([^"]*)"', r"『\1』", text)
    text = text.replace('"', "『")
    # Replace (...) with 「...」
    text = text.replace("(", "「").replace(")", "」")
    return text


def clean_markdown_label(raw: str):
    """Strip markdown formatting and extract optional inline icon hints."""
    icon = None
    s = raw.strip()

    # Check inline icon tags: [dot], [diamond], [concentric], [entangle], [split], [star]
    m_tag = re.search(r"\s*\[(dot|diamond|concentric|entangle|split|star)\]\s*$", s, re.I)
    if m_tag:
        icon = m_tag.group(1).lower()
        s = s[: m_tag.start()].strip()

    # Highlight ==text== or leading ★/⭐/🔥 -> focus icon
    if re.search(r"==(.+?)==", s):
        s = re.sub(r"==(.+?)==", r"\1", s)
        icon = icon or "diamond"
    if s.startswith(("★", "⭐", "✦", "◆")):
        s = s.lstrip("★⭐✦◆ ").strip()
        icon = icon or "diamond"
    if s.startswith(("●", "◉", "•")):
        s = s.lstrip("●◉• ").strip()
        icon = icon or "dot"

    # Strip bold / italic / inline code
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    s = re.sub(r"__(.+?)__", r"\1", s)
    s = re.sub(r"`([^`]+)`", r"\1", s)

    # Convert [[path|alias]] or [[page]] -> alias/page
    s = re.sub(r"\[\[[^\]|]+\|([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"\[\[([^\]]+)\]\]", r"\1", s)

    # Convert [text](url) -> text
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)

    s = sanitize_excalidraw_text(s)
    return s, icon


def count_cjk(text: str) -> int:
    return sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")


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


# =============================================================================
# 3. Markdown Outline Parser (.md -> Mind Map Spec)
# =============================================================================

def parse_markdown_outline(md_text: str, fallback_title: str = "心智圖") -> dict:
    """Parse any Markdown outline (headings and/or nested lists) into a Mind Map spec."""
    # Strip YAML frontmatter
    if md_text.startswith("---"):
        parts = md_text.split("---", 2)
        if len(parts) >= 3:
            md_text = parts[2]

    lines = md_text.splitlines()

    # Detect heading structure
    headings = []
    for idx, line in enumerate(lines):
        m = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
        if m:
            headings.append((idx, len(m.group(1)), m.group(2)))

    h1_count = sum(1 for _, lvl, _ in headings if lvl == 1)
    center_label = fallback_title
    center_subtitle = ""
    first_h1_idx = None

    if headings:
        # First H1 is the center title if it's the first heading
        if headings[0][1] == 1:
            first_h1_idx = headings[0][0]
            center_label, _ = clean_markdown_label(headings[0][2])

    # Build hierarchical tree
    # Stack entries: (rank_tuple, node_dict)
    # Heading level h -> rank = (0, h)
    # List indent d   -> rank = (1, d) relative to current heading parent
    root = {"label": center_label, "children": []}
    stack = [((-1, -1), root)]
    last_heading_stack_len = 1
    cross_links = []
    source_note = fallback_title

    for idx, line in enumerate(lines):
        if idx == first_h1_idx:
            continue
        stripped = line.strip()
        if not stripped:
            continue

        # Parse explicit center subtitle summary: > 中心摘要：... or > 副標：...
        m_csub = re.match(r"^>\s*(?:中心摘要|中心副標|副標|subtitle)[：:]\s*(.+?)\s*$", stripped, re.I)
        if m_csub and not center_subtitle:
            center_subtitle = clean_markdown_label(m_csub.group(1))[0]
            continue

        # Parse floating-topic marker right beneath a main heading: > （浮動主題）
        if re.match(r"^>\s*[（(]?(?:浮動主題|floating(?:\s+topic)?)[）)]?\s*$", stripped, re.I):
            if len(stack) >= 2 and stack[-1][0][0] == 0:
                stack[-1][1]["_is_floating"] = True
            continue

        # Parse cross-hierarchy link metadata: > 關連線：A ↔ B（標籤）
        m_rel = re.match(
            r"^>\s*(?:關連線|relation)[：:]\s*(.+?)\s*(?:↔|<->|->)\s*(.+?)(?:\s*[（(]([^）)]+)[）)])?\s*$",
            stripped,
            re.I,
        )
        if m_rel:
            cl = {"from": m_rel.group(1).strip(), "to": m_rel.group(2).strip()}
            if m_rel.group(3):
                cl["label"] = m_rel.group(3).strip()
            cross_links.append(cl)
            continue

        # Skip other blockquotes, horizontal rules, hyperlink metadata lines, pure URLs
        if stripped.startswith((">", "---", "***", "```", "Hyperlink:")):
            continue
        if re.match(r"^https?://\S+$", stripped):
            continue

        m_h = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
        if m_h:
            h_lvl = len(m_h.group(1))
            label, icon = clean_markdown_label(m_h.group(2))
            if not label:
                continue
            # Stop parsing outline when reaching the Topic Notes appendix section
            if h_lvl == 2 and label in ("節點附註", "Topic Notes", "附註"):
                break
            # If there are multiple H1s after the first H1 (like Mindomo exports),
            # treat subsequent H1s as main branches (level 1), and H2s under first H1
            # also as main branches if no parent H1 branch exists.
            eff_rank = (0, h_lvl)
            if h1_count > 1 and h_lvl == 1:
                eff_rank = (0, 1)
            elif h1_count <= 1 and h_lvl == 2:
                eff_rank = (0, 1)

            while len(stack) > 1 and stack[-1][0] >= eff_rank:
                stack.pop()
            node = {"label": label, "children": []}
            if icon:
                node["icon"] = icon
            stack[-1][1]["children"].append(node)
            stack.append((eff_rank, node))
            last_heading_stack_len = len(stack)
            continue

        m_li = re.match(r"^(\s*)[-*+]\s+(.+?)\s*$", line)
        if m_li:
            raw_indent = m_li.group(1)
            # Normalize tabs as 2 spaces, compute indent depth
            indent = len(raw_indent.replace("\t", "  "))
            raw_item = m_li.group(2).strip()

            # Extract inline Obsidian heading/note anchor link: [[#Heading|📝]] or [[Note#Heading|📝]]
            node_link = None
            m_nlink = re.search(r"\s*\[\[([^\]|]+?)(?:\|📝|\|note|\|附註)\s*\]\]\s*", raw_item, re.I)
            if m_nlink:
                target_ref = m_nlink.group(1).strip()
                if target_ref.startswith("#"):
                    node_link = f"[[{source_note}{target_ref}]]"
                else:
                    node_link = f"[[{target_ref}]]"
                raw_item = (raw_item[: m_nlink.start()] + " " + raw_item[m_nlink.end() :]).strip()

            rank = (1, indent)
            while len(stack) > last_heading_stack_len and stack[-1][0] >= rank:
                stack.pop()
            parent = stack[-1][1]

            # Summary list item:
            #   - [摘要] 文字
            #   - [摘要:2] 文字      (last 2 preceding siblings)
            #   - [摘要:1-3] 文字    (1-based sibling range 1..3)
            #   - [summary] 文字
            m_sum = re.match(
                r"^\[(?:摘要|summary)(?::(\d+)(?:-(\d+))?)?\]\s*(.+?)\s*$",
                raw_item,
                re.I,
            )
            if m_sum:
                g1, g2, sum_raw = m_sum.group(1), m_sum.group(2), m_sum.group(3)
                s_label, s_icon = clean_markdown_label(sum_raw)
                if not s_label:
                    continue
                sum_node = {"label": s_label, "children": []}
                if s_icon:
                    sum_node["icon"] = s_icon
                if node_link:
                    sum_node["link"] = node_link

                n_ch = len(parent["children"])
                if n_ch == 0:
                    # Indented under a leaf node -> single-node summary
                    parent["summary"] = sum_node
                else:
                    if g1 and g2:
                        s_idx = max(0, min(n_ch - 1, int(g1) - 1))
                        e_idx = max(0, min(n_ch - 1, int(g2) - 1))
                        if s_idx > e_idx:
                            s_idx, e_idx = e_idx, s_idx
                    elif g1:
                        cnt = max(1, int(g1))
                        e_idx = n_ch - 1
                        s_idx = max(0, n_ch - cnt)
                    else:
                        prev_end = max(
                            (s["range"][1] for s in parent.get("summaries", []) if "range" in s),
                            default=-1,
                        )
                        s_idx = prev_end + 1 if prev_end + 1 < n_ch else 0
                        e_idx = n_ch - 1
                    sum_node["range"] = [s_idx, e_idx]
                    parent.setdefault("summaries", []).append(sum_node)

                stack.append((rank, sum_node))
                continue

            # Inline leaf summary shorthand: "節點文字 => [摘要] 摘要文字"
            inline_sum = None
            m_inline = re.split(r"\s*(?:=>|->)\s*\[(?:摘要|summary)\]\s*", raw_item, maxsplit=1, flags=re.I)
            if len(m_inline) == 2 and m_inline[1].strip():
                raw_item = m_inline[0].strip()
                is_lbl, is_ico = clean_markdown_label(m_inline[1].strip())
                if is_lbl:
                    inline_sum = {"label": is_lbl, "children": []}
                    if is_ico:
                        inline_sum["icon"] = is_ico

            label, icon = clean_markdown_label(raw_item)
            if not label:
                continue
            node = {"label": label, "children": []}
            if icon:
                node["icon"] = icon
            if node_link:
                node["link"] = node_link
            if inline_sum:
                node["summary"] = inline_sum
            parent["children"].append(node)
            stack.append((rank, node))
            continue

    branches = []
    floating_topics = []
    for ch in root["children"]:
        if ch.pop("_is_floating", False):
            floating_topics.append({
                "label": ch["label"],
                "side": "left",
                "shape": "starburst",
                "link": f"[[{source_note}#{ch['label']}]]",
                "branches": ch.get("children") or [],
            })
        else:
            branches.append(ch)

    if not center_subtitle and branches:
        # Auto-synthesize an ultra-concise 1-glance center summary from main branches (<= ~16 chars)
        picked = []
        acc_len = 0
        for br in branches[:4]:
            tok = br["label"].split("\n")[0].strip()[:4]
            if not tok:
                continue
            add_len = len(tok) + (1 if picked else 0)
            if picked and acc_len + add_len > 16:
                break
            picked.append(tok)
            acc_len += add_len
        center_subtitle = "・".join(picked)

    return {
        "title": f"{center_label}・心智圖",
        "subtitle": "",
        "center": {"label": center_label, "subtitle": center_subtitle},
        "branches": branches,
        "floating_topics": floating_topics,
        "cross_links": cross_links,
    }


# =============================================================================
# 4. Mind Map Layout & Excalidraw Generation Engine
# =============================================================================

class MindMapBuilder:
    def __init__(self, spec: dict, mode: str = "obsidian", base_font: int = 20, seed: int = 20261216):
        self.spec = spec
        self.mode = mode
        self.base_font = base_font
        self.rng = random.Random(seed)
        self.used_ids = set()
        self.elements = []
        self.anchors = {}  # label -> list of (outer_x, inner_x, y, side, level)
        self.anim_order = 1

        # Summary geometry constants (matching curved bracket + pill capsule design)
        self.sum_bracket_color = "#103c4e"
        self.sum_bracket_gap = 16.0
        self.sum_stem_len = 12.0
        self.sum_box_gap = 12.0

        # Font hierarchy strictly following Mind Map Rules:
        # Center: 1.2x, Main: 1.0x, Sub: 0.8x, Level 3+: 0.7x
        self.fs_center = int(round(base_font * 1.2))  # 24
        self.fs_main = int(round(base_font * 1.0))    # 20
        self.fs_sub = int(round(base_font * 0.8))     # 16
        self.fs_leaf = max(14, int(round(base_font * 0.7)))  # 14

    def _gen_id8(self) -> str:
        chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
        while True:
            s = "".join(self.rng.choice(chars) for _ in range(8))
            if s not in self.used_ids:
                self.used_ids.add(s)
                return s

    def _gen_seed(self) -> int:
        return self.rng.randint(100000, 999999999)

    def _fs_for_level(self, level: int) -> int:
        if level == 1:
            return self.fs_main
        if level == 2:
            return self.fs_sub
        return self.fs_leaf

    def _sw_for_level(self, level: int) -> float:
        if level == 1:
            return 3.5
        if level == 2:
            return 2.2
        if level == 3:
            return 1.5
        return 1.3

    def _gap_for_level(self, level: int) -> float:
        if level == 1:
            return 120.0
        if level == 2:
            return 78.0
        if level == 3:
            return 70.0
        return 62.0

    def _node_width(self, node: dict, level: int) -> float:
        fs = self._fs_for_level(level)
        tw = est_text_w(node["label"], fs)
        icon_pad = 20.0 if node.get("icon") else 0.0
        note_pad = 18.0 if node.get("link") else 0.0
        pad = 24.0 if level == 1 else (18.0 if level == 2 else 14.0)
        min_w = 96.0 if level == 1 else (76.0 if level == 2 else 48.0)
        return max(min_w, tw + pad + icon_pad + note_pad)

    def _summary_box_size(self, summary: dict, target_level: int):
        s_fs = min(self.fs_sub, self._fs_for_level(target_level))
        clean = sanitize_excalidraw_text(summary["label"])
        tw = est_text_w(clean, s_fs)
        th = est_text_h(clean, s_fs)
        icon_pad = 18.0 if summary.get("icon") else 0.0
        box_w = max(72.0, tw + 30.0 + icon_pad)
        box_h = max(32.0, th + 14.0)
        return box_w, box_h, s_fs

    def _normalize_summaries(self, node: dict):
        """Normalize node['summary'] and node['summaries'] into node['_summaries'] recursively."""
        children = node.get("children") or []
        norm = []

        def parse_item(raw_item, is_single_shorthand: bool):
            if isinstance(raw_item, str):
                lbl = sanitize_excalidraw_text(raw_item)
                if not lbl:
                    return None
                item = {"label": lbl, "children": []}
            elif isinstance(raw_item, dict):
                lbl = sanitize_excalidraw_text(raw_item.get("label") or "")
                if not lbl:
                    return None
                item = {
                    "label": lbl,
                    "icon": raw_item.get("icon"),
                    "children": raw_item.get("children") or [],
                    "range": raw_item.get("range"),
                    "from": raw_item.get("from"),
                    "to": raw_item.get("to"),
                }
            else:
                return None

            if not children:
                item["self_summary"] = True
                item["range"] = None
            else:
                n_ch = len(children)
                item["self_summary"] = False
                if item.get("range") is not None:
                    r0, r1 = int(item["range"][0]), int(item["range"][1])
                    r0 = max(0, min(n_ch - 1, r0))
                    r1 = max(0, min(n_ch - 1, r1))
                    if r0 > r1:
                        r0, r1 = r1, r0
                    item["range"] = (r0, r1)
                elif item.get("from") is not None or item.get("to") is not None:
                    child_lbls = [sanitize_excalidraw_text(c.get("label") or "") for c in children]
                    f_lbl = sanitize_excalidraw_text(item.get("from") or "")
                    t_lbl = sanitize_excalidraw_text(item.get("to") or "")
                    i0 = child_lbls.index(f_lbl) if f_lbl in child_lbls else None
                    i1 = child_lbls.index(t_lbl) if t_lbl in child_lbls else None
                    if i0 is not None and i1 is not None:
                        item["range"] = (min(i0, i1), max(i0, i1))
                    elif i0 is not None:
                        item["range"] = (i0, i0)
                    elif i1 is not None:
                        item["range"] = (i1, i1)
                    else:
                        print(f"[WARN] Summary range target not found under '{node.get('label')}': {f_lbl}..{t_lbl}", file=sys.stderr)
                        item["range"] = (0, n_ch - 1)
                else:
                    item["range"] = (0, n_ch - 1)

            for sch in item["children"]:
                self._normalize_summaries(sch)
            return item

        if node.get("summary") is not None:
            parsed = parse_item(node["summary"], is_single_shorthand=True)
            if parsed:
                norm.append(parsed)

        for raw_s in node.get("summaries") or []:
            parsed = parse_item(raw_s, is_single_shorthand=False)
            if parsed:
                norm.append(parsed)

        # Render inner/narrower sibling ranges before outer/wider ones so nested summaries stack cleanly
        norm.sort(key=lambda s: (0 if s["self_summary"] else (s["range"][1] - s["range"][0] + 1), 0 if s["self_summary"] else s["range"][0]))
        node["_summaries"] = norm

        for ch in children:
            self._normalize_summaries(ch)

    def _base_el(self, eid, etype, x, y, w, h, stroke, bg="transparent", sw=2, style="solid", roundness=None, roughness=1, order=None):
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
            "opacity": 100,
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
                    "order": order if order is not None else self.anim_order,
                    "duration": 450,
                }
            }
        return el

    def _add_text(self, text: str, cx: float, bottom_y: float, fs: int, color: str, align: str = "center", order=None, link: str | None = None):
        clean = sanitize_excalidraw_text(text)
        w = est_text_w(clean, fs)
        h = est_text_h(clean, fs)
        x = cx - w / 2 if align == "center" else (cx if align == "left" else cx - w)
        y = bottom_y - h
        el = self._base_el(self._gen_id8(), "text", x, y, w, h, color, bg="transparent", sw=1, roundness=None, roughness=1, order=order)
        if link:
            el["link"] = link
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

    def _add_text_centered(self, text: str, cx: float, cy: float, fs: int, color: str, align: str = "center", order=None, link: str | None = None):
        clean = sanitize_excalidraw_text(text)
        h = est_text_h(clean, fs)
        return self._add_text(clean, cx, cy + h / 2.0, fs, color, align=align, order=order, link=link)

    def _add_summary_bracket(self, eid_prefix: str, tip_x: float, y_top: float, y_bot: float, side: int, order=None):
        """Draw a smooth concave-inward parabolic bracket arc with a short horizontal center stem."""
        span_h = y_bot - y_top
        if span_h < 28.0:
            mid = (y_top + y_bot) / 2.0
            y_top = mid - 14.0
            y_bot = mid + 14.0
            span_h = 28.0
        y_mid = (y_top + y_bot) / 2.0
        bulge = min(13.0, max(6.0, span_h * 0.11))
        apex_x = tip_x + side * bulge

        steps = 8
        pts_abs = []
        for i in range(steps + 1):
            u = -1.0 + 2.0 * i / steps  # -1 (top) -> 0 (mid/apex) -> +1 (bottom)
            px = apex_x - side * bulge * (u * u)
            py = y_mid + (span_h / 2.0) * u
            pts_abs.append((px, py))

        x0, y0 = pts_abs[0]
        rel_pts = [[round(px - x0, 1), round(py - y0, 1)] for px, py in pts_abs]
        xs = [p[0] for p in rel_pts]
        ys = [p[1] for p in rel_pts]
        arc_el = self._base_el(
            f"sum-brk-{eid_prefix}",
            "line",
            x0,
            y0,
            max(xs) - min(xs),
            max(ys) - min(ys),
            self.sum_bracket_color,
            sw=2.5,
            style="solid",
            roundness={"type": 2},
            roughness=0,
            order=order,
        )
        arc_el.update({
            "points": rel_pts,
            "lastCommittedPoint": None,
            "startBinding": None,
            "endBinding": None,
            "startArrowhead": None,
            "endArrowhead": None,
        })
        self.elements.append(arc_el)

        # Short horizontal center stem pointing outward toward the summary capsule
        stem_end_x = apex_x + side * self.sum_stem_len
        self._add_line(
            f"sum-stem-{eid_prefix}",
            apex_x,
            y_mid,
            stem_end_x,
            y_mid,
            self.sum_bracket_color,
            sw=2.5,
            order=order,
        )
        return stem_end_x, y_mid, y_top, y_bot

    def _add_line(self, eid: str, x1: float, y1: float, x2: float, y2: float, stroke: str, sw: float = 2, style: str = "solid", order=None):
        dx, dy = x2 - x1, y2 - y1
        el = self._base_el(eid, "line", x1, y1, abs(dx), abs(dy), stroke, sw=sw, style=style, roundness=None, roughness=0, order=order)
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

    def _add_scurve(self, eid: str, x1: float, y1: float, x2: float, y2: float, stroke: str, sw: float = 2, steps: int = 8, order=None):
        """9-point strictly monotonic Smoothstep S-curve (zero Catmull-Rom overshoot)."""
        dx, dy = x2 - x1, y2 - y1
        pts = []
        for i in range(steps + 1):
            t = i / steps
            px = dx * t
            py = dy * (3 * t * t - 2 * t * t * t)
            pts.append([round(px, 1), round(py, 1)])
        el = self._base_el(eid, "line", x1, y1, abs(dx), abs(dy), stroke, sw=sw, style="solid", roundness={"type": 2}, roughness=0, order=order)
        el.update({
            "points": pts,
            "lastCommittedPoint": None,
            "startBinding": None,
            "endBinding": None,
            "startArrowhead": None,
            "endArrowhead": None,
        })
        self.elements.append(el)
        return el

    def _add_dashed_arc(self, eid: str, p0, c1, c2, p3, stroke: str = "#64748b", sw: float = 1.5, steps: int = 10, order=None):
        pts_abs = []
        for i in range(steps + 1):
            t = i / steps
            mt = 1.0 - t
            px = mt**3 * p0[0] + 3 * mt**2 * t * c1[0] + 3 * mt * t**2 * c2[0] + t**3 * p3[0]
            py = mt**3 * p0[1] + 3 * mt**2 * t * c1[1] + 3 * mt * t**2 * c2[1] + t**3 * p3[1]
            pts_abs.append((px, py))
        x0, y0 = pts_abs[0]
        pts = [[round(px - x0, 1), round(py - y0, 1)] for px, py in pts_abs]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        el = self._base_el(eid, "arrow", x0, y0, max(xs) - min(xs), max(ys) - min(ys), stroke, sw=sw, style="dashed", roundness={"type": 2}, roughness=0, order=order)
        el.update({
            "points": pts,
            "lastCommittedPoint": None,
            "startBinding": None,
            "endBinding": None,
            "startArrowhead": "arrow",
            "endArrowhead": "arrow",
        })
        self.elements.append(el)
        return el

    def _add_icon(self, kind: str, eid: str, cx: float, cy: float, stroke: str, fill: str, order=None):
        if kind == "concentric":
            self.elements.append(self._base_el(eid + "-o", "ellipse", cx - 6.5, cy - 6.5, 13, 13, stroke, bg=fill, sw=1.5, order=order))
            self.elements.append(self._base_el(eid + "-i", "ellipse", cx - 2.5, cy - 2.5, 5, 5, stroke, bg=stroke, sw=1.5, order=order))
        elif kind == "diamond":
            self.elements.append(self._base_el(eid, "diamond", cx - 6, cy - 6, 12, 12, stroke, bg=fill, sw=1.5, order=order))
        elif kind == "dot":
            self.elements.append(self._base_el(eid, "ellipse", cx - 5, cy - 5, 10, 10, stroke, bg=stroke, sw=1.5, order=order))
        elif kind == "entangle":
            self.elements.append(self._base_el(eid + "-a", "ellipse", cx - 7.5, cy - 4.5, 9, 9, stroke, bg=fill, sw=1.5, order=order))
            self.elements.append(self._base_el(eid + "-b", "ellipse", cx - 1.5, cy - 4.5, 9, 9, stroke, bg=fill, sw=1.5, order=order))
        elif kind == "split":
            self.elements.append(self._base_el(eid + "-a", "ellipse", cx - 8.5, cy - 4.5, 8.5, 8.5, stroke, bg=fill, sw=1.5, order=order))
            self.elements.append(self._base_el(eid + "-b", "ellipse", cx + 1.0, cy - 4.5, 8.5, 8.5, stroke, bg=stroke, sw=1.5, order=order))
        elif kind == "star":
            # 4-point crisp vector star polygon
            pts = [[0, -7], [2.2, -2.2], [7, 0], [2.2, 2.2], [0, 7], [-2.2, 2.2], [-7, 0], [-2.2, -2.2], [0, -7]]
            el = self._base_el(eid, "line", cx, cy, 14, 14, stroke, bg=fill, sw=1.5, roundness=None, roughness=0, order=order)
            el.update({"points": pts, "lastCommittedPoint": None, "startBinding": None, "endBinding": None, "startArrowhead": None, "endArrowhead": None})
            self.elements.append(el)
        elif kind == "note":
            # Crisp 3-line document/note badge (≡) matching Mindomo's topic note indicator
            for idx_ln, dy_ln in enumerate((-3.5, 0.0, 3.5)):
                w_ln = 10.0 if idx_ln < 2 else 7.0
                self._add_line(f"{eid}-l{idx_ln}", cx - 5.0, cy + dy_ln, cx - 5.0 + w_ln, cy + dy_ln, "#475569", sw=1.5, order=order)

    def _add_starburst(self, eid: str, cx: float, cy: float, rx: float, ry: float, stroke: str = "#0ea5e9", bg: str = "#ffffff", order=None):
        """Draw a crisp 10-point spiky starburst polygon for floating topic badges."""
        n_spikes = 10
        pts_abs = []
        for i in range(n_spikes * 2 + 1):
            ang = -math.pi / 2.0 + i * math.pi / n_spikes
            scale = 1.0 if i % 2 == 0 else 0.78
            pts_abs.append((cx + math.cos(ang) * rx * scale, cy + math.sin(ang) * ry * scale))
        x0, y0 = pts_abs[0]
        rel = [[round(px - x0, 1), round(py - y0, 1)] for px, py in pts_abs]
        xs = [p[0] for p in rel]
        ys = [p[1] for p in rel]
        el = self._base_el(eid, "line", x0, y0, max(xs) - min(xs), max(ys) - min(ys), stroke, bg=bg, sw=2.5, roundness=None, roughness=0, order=order)
        el.update({
            "points": rel,
            "lastCommittedPoint": None,
            "startBinding": None,
            "endBinding": None,
            "startArrowhead": None,
            "endArrowhead": None,
        })
        self.elements.append(el)
        return el

    def _shift_subtree_y(self, node: dict, dy: float):
        if abs(dy) < 1e-9:
            return
        if "_y" in node:
            node["_y"] += dy
        for ch in node.get("children") or []:
            self._shift_subtree_y(ch, dy)
        for s in node.get("_summaries") or []:
            for sch in s.get("children") or []:
                self._shift_subtree_y(sch, dy)

    def _assign_tree_ys(self, branches, top_y: float, leaf_step: float = 40.0, sub_gap: float = 18.0, branch_gap: float = 44.0) -> float:
        cur_y = top_y

        def walk(node, level):
            nonlocal cur_y
            children = node.get("children") or []
            summaries = node.get("_summaries") or []

            if not children:
                # Leaf node: check if a self-summary has child branches or tall multi-line box
                self_sums_with_ch = [s for s in summaries if s.get("self_summary") and s.get("children")]
                if self_sums_with_ch:
                    s_ys = []
                    for s in self_sums_with_ch:
                        for sch in s["children"]:
                            s_ys.append(walk(sch, level + 1))
                    node["_y"] = (s_ys[0] + s_ys[-1]) / 2.0
                    return node["_y"]

                node_h = est_text_h(node["label"], self._fs_for_level(level))
                step = max(leaf_step, node_h + 24.0)
                for s in summaries:
                    if s.get("self_summary"):
                        _, box_h, _ = self._summary_box_size(s, level)
                        step = max(step, box_h + 8.0)
                node["_y"] = cur_y
                cur_y += step
                return node["_y"]

            ch_starts = []
            ch_ends = []
            c_ys = []
            for idx, ch in enumerate(children):
                if idx > 0 and level == 1:
                    cur_y += sub_gap
                ch_starts.append(cur_y)
                c_ys.append(walk(ch, level + 1))
                ch_ends.append(cur_y)

            # Allocate / align child branches hanging off any sibling-range summary
            for s in summaries:
                if s.get("self_summary") or not s.get("children"):
                    continue
                r0, r1 = s["range"]
                saved_cur_y = cur_y
                cur_y = 0.0
                sum_ys = [walk(sch, level + 2) for sch in s["children"]]
                sum_total_h = cur_y
                cur_y = saved_cur_y

                band_start = ch_starts[r0]
                band_end = ch_ends[r1]
                band_h = band_end - band_start
                targets_mid = (c_ys[r0] + c_ys[r1]) / 2.0
                sum_mid_rel = (sum_ys[0] + sum_ys[-1]) / 2.0

                if sum_total_h <= band_h:
                    shift = targets_mid - sum_mid_rel
                    for sch in s["children"]:
                        self._shift_subtree_y(sch, shift)
                else:
                    extra = sum_total_h - band_h
                    new_mid = band_start + sum_mid_rel
                    target_shift = new_mid - targets_mid
                    for k in range(r0, r1 + 1):
                        self._shift_subtree_y(children[k], target_shift)
                        c_ys[k] += target_shift
                        ch_starts[k] += target_shift
                        ch_ends[k] += target_shift
                    for k in range(r1 + 1, len(children)):
                        self._shift_subtree_y(children[k], extra)
                        c_ys[k] += extra
                        ch_starts[k] += extra
                        ch_ends[k] += extra
                    cur_y += extra
                    for sch in s["children"]:
                        self._shift_subtree_y(sch, band_start)

            node["_y"] = (c_ys[0] + c_ys[-1]) / 2.0
            return node["_y"]

        for bi, br in enumerate(branches):
            if bi > 0:
                cur_y += branch_gap
            walk(br, 1)
        return max(top_y, cur_y - leaf_step)

    def _rescale_side(self, branches, top_y: float, old_bottom: float, new_bottom: float):
        if old_bottom <= top_y or new_bottom <= old_bottom:
            return
        scale = (new_bottom - top_y) / (old_bottom - top_y)

        def stretch(node):
            node["_y"] = top_y + (node["_y"] - top_y) * scale
            for ch in node.get("children") or []:
                stretch(ch)
            for s in node.get("_summaries") or []:
                for sch in s.get("children") or []:
                    stretch(sch)

        def recenter(node):
            for s in node.get("_summaries") or []:
                for sch in s.get("children") or []:
                    recenter(sch)
            children = node.get("children") or []
            if children:
                ys = [recenter(ch) for ch in children]
                node["_y"] = (ys[0] + ys[-1]) / 2.0
            else:
                s_ys = []
                for s in node.get("_summaries") or []:
                    if s.get("self_summary") and s.get("children"):
                        s_ys.extend(sch["_y"] for sch in s["children"])
                if s_ys:
                    node["_y"] = (s_ys[0] + s_ys[-1]) / 2.0
            return node["_y"]

        for br in branches:
            stretch(br)
            recenter(br)

    def build(self) -> dict:
        branches = self.spec.get("branches") or []
        if not branches:
            raise ValueError("Input mind map has no branches.")

        # Assign Six Thinking Hats colors cleanly if not provided & normalize summaries
        for idx, br in enumerate(branches):
            hat = (br.get("hat") or "").lower()
            if hat not in HATS:
                br["hat"] = DEFAULT_HAT_CYCLE[idx % len(DEFAULT_HAT_CYCLE)]
            self._normalize_summaries(br)

        # Clockwise split:
        # If branches explicitly specify side ("right" | "left"), honor it (keeping
        # clockwise order: right top->bottom, left bottom->top -> reversed for layout).
        # Otherwise default to first ceil(N/2) on Right, remaining reversed on Left.
        if any(br.get("side") in ("right", "left") for br in branches):
            right_branches = [br for br in branches if br.get("side", "right") == "right"]
            left_branches = list(reversed([br for br in branches if br.get("side") == "left"]))
        else:
            n = len(branches)
            split_idx = math.ceil(n / 2)
            right_branches = branches[:split_idx]
            left_branches = list(reversed(branches[split_idx:]))

        top_y = 205.0
        r_bottom = self._assign_tree_ys(right_branches, top_y) if right_branches else top_y
        l_bottom = self._assign_tree_ys(left_branches, top_y) if left_branches else top_y

        if left_branches and right_branches:
            if l_bottom < r_bottom:
                self._rescale_side(left_branches, top_y, l_bottom, r_bottom)
                l_bottom = r_bottom
            elif r_bottom < l_bottom:
                self._rescale_side(right_branches, top_y, r_bottom, l_bottom)
                r_bottom = l_bottom

        bottom_y = max(r_bottom, l_bottom)

        # Estimate horizontal reach of left side (including summary brackets, pills & summary children)
        def max_depth_reach(br_list):
            def dfs(node, lvl, acc) -> float:
                reach = acc + self._gap_for_level(lvl) + self._node_width(node, lvl)
                sub_reach = reach
                child_reaches = []
                for ch in node.get("children") or []:
                    cr = dfs(ch, lvl + 1, reach)
                    child_reaches.append(cr)
                    sub_reach = max(sub_reach, cr)

                for s in node.get("_summaries") or []:
                    if s["self_summary"]:
                        base_r = reach
                        t_lvl = lvl
                    else:
                        r0, r1 = s["range"]
                        base_r = max(child_reaches[r0 : r1 + 1]) if child_reaches else reach
                        t_lvl = lvl + 1
                    box_w, _, _ = self._summary_box_size(s, t_lvl)
                    sum_out = base_r + self.sum_bracket_gap + 13.0 + self.sum_stem_len + self.sum_box_gap + box_w
                    s_reach = sum_out
                    for sch in s.get("children") or []:
                        s_reach = max(s_reach, dfs(sch, t_lvl + 1, sum_out))
                    if not s["self_summary"]:
                        r0, r1 = s["range"]
                        for k in range(r0, r1 + 1):
                            if k < len(child_reaches):
                                child_reaches[k] = max(child_reaches[k], s_reach)
                    sub_reach = max(sub_reach, s_reach)
                return sub_reach

            return max((dfs(b, 1, 0.0) for b in br_list), default=0.0)

        center_cfg = self.spec.get("center") or {}
        center_label = sanitize_excalidraw_text(center_cfg.get("label") or self.spec.get("title") or "中心主題")
        center_sub = sanitize_excalidraw_text(center_cfg.get("subtitle") or "")

        label_h = est_text_h(center_label, self.fs_center)
        sub_w_req = (est_text_w(center_sub, self.fs_leaf) + 48.0) if center_sub else 0.0
        cw = max(210.0, est_text_w(center_label, self.fs_center) + 64.0, sub_w_req)
        if center_sub:
            sub_h = est_text_h(center_sub, self.fs_leaf)
            ch = max(92.0, label_h + sub_h + 44.0)
        else:
            ch = max(66.0, label_h + 36.0)

        left_reach = max_depth_reach(left_branches) if left_branches else 180.0
        cx = round(max(600.0, left_reach + cw / 2 + 220.0), 1)
        cy = round((top_y + bottom_y) / 2.0, 1)

        # === Title & Subtitle ===
        title = sanitize_excalidraw_text(self.spec.get("title") or f"{center_label.replace(chr(10), '')}・心智圖")
        subtitle = sanitize_excalidraw_text(
            self.spec.get("subtitle")
            or f"順時鐘展開｜底線節點 × 曲線分支 × 分級字號「{self.fs_center}/{self.fs_main}/{self.fs_sub}/{self.fs_leaf}px」"
        )
        self._add_text(title, cx, 66, 28, "#1e293b", order=1)
        if subtitle:
            self._add_text(subtitle, cx, 98, 15, "#475569", order=1)

        # === Central Topic (1.2x bold anchor) ===
        self.elements.append(
            self._base_el("center-topic", "rectangle", cx - cw / 2, cy - ch / 2, cw, ch, "#1e293b", bg="#f8fafc", sw=3, roundness={"type": 3}, order=2)
        )
        accent_half = min(cw / 2 - 24, est_text_w(center_label, self.fs_center) / 2 + 6)
        if center_sub:
            sub_h = est_text_h(center_sub, self.fs_leaf)
            block_h = label_h + 14.0 + sub_h
            block_top = cy - block_h / 2.0
            label_bot = block_top + label_h
            self._add_text(center_label, cx, label_bot, self.fs_center, "#0f172a", order=2)
            self._add_line("center-accent", cx - accent_half, label_bot + 4.0, cx + accent_half, label_bot + 4.0, "#334155", sw=2.5, order=2)
            self._add_text(center_sub, cx, block_top + block_h, self.fs_leaf, "#475569", order=2)
        else:
            self._add_text_centered(center_label, cx, cy - 2.0, self.fs_center, "#0f172a", order=2)
            accent_y = cy - 2.0 + label_h / 2.0 + 4.0
            self._add_line("center-accent", cx - accent_half, accent_y, cx + accent_half, accent_y, "#334155", sw=2.5, order=2)

        # === Render Branches (Clockwise animation order) ===
        counter = [0]
        sum_counter = [0]

        def render_side(br_list, side: int, order_map: dict):
            center_edge_x = cx + side * (cw / 2.0)
            m = len(br_list)

            def draw_node(node, level, parent_out_x, parent_y, bkey, pal, base_ord):
                counter[0] += 1
                uid = f"{bkey}-n{counter[0]}"
                fs = self._fs_for_level(level)
                sw = self._sw_for_level(level)
                gap = self._gap_for_level(level)
                nw = self._node_width(node, level)
                in_x = parent_out_x + side * gap
                out_x = in_x + side * nw
                ny = node["_y"]
                ord_val = base_ord + level - 1

                self._add_scurve(f"curve-{uid}", parent_out_x, parent_y, in_x, ny, pal["line"], sw=sw, order=ord_val)
                self._add_line(f"ul-{uid}", in_x, ny, out_x, ny, pal["line"], sw=sw, order=ord_val)

                tw = est_text_w(node["label"], fs)
                th = est_text_h(node["label"], fs)
                y_gap = 5 if level == 1 else 4
                icon = node.get("icon")
                link = node.get("link")
                if icon or link:
                    icon_cy = ny - y_gap - min(11.0, th / 2.0)
                    if side == 1:
                        text_cx = in_x + 7.0 + tw / 2.0
                        cursor_x = out_x - 9.0
                        if link:
                            self._add_icon("note", f"note-{uid}", cursor_x, icon_cy, pal["line"], pal["fill"], order=ord_val)
                            cursor_x -= 17.0
                        if icon:
                            self._add_icon(icon, f"ico-{uid}", cursor_x, icon_cy, pal["line"], pal["fill"], order=ord_val)
                    else:
                        text_cx = in_x - 7.0 - tw / 2.0
                        cursor_x = out_x + 9.0
                        if link:
                            self._add_icon("note", f"note-{uid}", cursor_x, icon_cy, pal["line"], pal["fill"], order=ord_val)
                            cursor_x += 17.0
                        if icon:
                            self._add_icon(icon, f"ico-{uid}", cursor_x, icon_cy, pal["line"], pal["fill"], order=ord_val)
                    self._add_text(node["label"], text_cx, ny - y_gap, fs, pal["text"], order=ord_val, link=link)
                else:
                    self._add_text(node["label"], (in_x + out_x) / 2.0, ny - y_gap, fs, pal["text"], order=ord_val, link=link)

                self.anchors.setdefault(node["label"], []).append((out_x, in_x, ny, side, level))

                node_top = ny - y_gap - th
                node_bot = ny + 2.0
                sub_top, sub_bot, sub_far = node_top, node_bot, out_x

                child_bounds = []
                for ch in node.get("children") or []:
                    cb = draw_node(ch, level + 1, out_x, ny, bkey, pal, base_ord)
                    child_bounds.append(cb)
                    sub_top = min(sub_top, cb[0])
                    sub_bot = max(sub_bot, cb[1])
                    sub_far = max(sub_far, cb[2]) if side == 1 else min(sub_far, cb[2])

                # Render any attached summaries (bracket + rounded pill box + optional summary children)
                for s in node.get("_summaries") or []:
                    sum_counter[0] += 1
                    suid = f"{bkey}-s{sum_counter[0]}"
                    if s["self_summary"]:
                        t_top, t_bot, t_far = node_top, node_bot, out_x
                        t_lvl = level
                    else:
                        r0, r1 = s["range"]
                        t_top = min(child_bounds[k][0] for k in range(r0, r1 + 1))
                        t_bot = max(child_bounds[k][1] for k in range(r0, r1 + 1))
                        t_far = (
                            max(child_bounds[k][2] for k in range(r0, r1 + 1))
                            if side == 1
                            else min(child_bounds[k][2] for k in range(r0, r1 + 1))
                        )
                        t_lvl = level + 1

                    sum_ord = base_ord + t_lvl
                    tip_x = t_far + side * self.sum_bracket_gap
                    stem_end_x, y_mid, b_top, b_bot = self._add_summary_bracket(suid, tip_x, t_top, t_bot, side, order=sum_ord)

                    box_w, box_h, s_fs = self._summary_box_size(s, t_lvl)
                    box_in_x = stem_end_x + side * self.sum_box_gap
                    box_out_x = box_in_x + side * box_w
                    box_x = box_in_x if side == 1 else box_out_x
                    box_y = y_mid - box_h / 2.0

                    self.elements.append(
                        self._base_el(
                            f"sum-box-{suid}",
                            "rectangle",
                            box_x,
                            box_y,
                            box_w,
                            box_h,
                            pal["line"],
                            bg="#ffffff",
                            sw=2.2,
                            roundness={"type": 3},
                            roughness=0,
                            order=sum_ord,
                        )
                    )

                    s_icon = s.get("icon")
                    s_tw = est_text_w(s["label"], s_fs)
                    if s_icon:
                        if side == 1:
                            st_cx = box_x + 14.0 + s_tw / 2.0
                            si_cx = box_x + box_w - 13.0
                        else:
                            st_cx = box_x + box_w - 14.0 - s_tw / 2.0
                            si_cx = box_x + 13.0
                        self._add_text_centered(s["label"], st_cx, y_mid, s_fs, pal["text"], order=sum_ord)
                        self._add_icon(s_icon, f"ico-{suid}", si_cx, y_mid, pal["line"], pal["fill"], order=sum_ord)
                    else:
                        self._add_text_centered(s["label"], box_x + box_w / 2.0, y_mid, s_fs, pal["text"], order=sum_ord)

                    self.anchors.setdefault(s["label"], []).append((box_out_x, box_in_x, y_mid, side, t_lvl))

                    s_top = min(b_top, box_y)
                    s_bot = max(b_bot, box_y + box_h)
                    s_far = box_out_x

                    for sch in s.get("children") or []:
                        scb = draw_node(sch, t_lvl + 1, box_out_x, y_mid, bkey, pal, base_ord + 1)
                        s_top = min(s_top, scb[0])
                        s_bot = max(s_bot, scb[1])
                        s_far = max(s_far, scb[2]) if side == 1 else min(s_far, scb[2])

                    if not s["self_summary"]:
                        r0, r1 = s["range"]
                        for k in range(r0, r1 + 1):
                            old = child_bounds[k]
                            child_bounds[k] = (
                                min(old[0], s_top),
                                max(old[1], s_bot),
                                max(old[2], s_far) if side == 1 else min(old[2], s_far),
                            )

                    sub_top = min(sub_top, s_top)
                    sub_bot = max(sub_bot, s_bot)
                    sub_far = max(sub_far, s_far) if side == 1 else min(sub_far, s_far)

                return (sub_top, sub_bot, sub_far)

            # Stagger center exit points vertically (>= 18px apart) to avoid crowding
            step_y = min(24.0, (ch - 20.0) / max(1, m - 1)) if m > 1 else 0.0
            for bi, br in enumerate(br_list):
                bkey = br.get("key") or f"b{order_map[id(br)]}"
                pal = HATS[br["hat"]]
                start_y = cy + (bi - (m - 1) / 2.0) * step_y
                base_ord = 3 + (order_map[id(br)] - 1) * 4
                draw_node(br, 1, center_edge_x, start_y, bkey, pal, base_ord)

        order_map = {id(br): idx + 1 for idx, br in enumerate(branches)}
        render_side(right_branches, +1, order_map)
        render_side(left_branches, -1, order_map)

        # === Standalone Floating Topics (e.g., Mindomo detached mini-mindmaps) ===
        floating_topics = self.spec.get("floating_topics") or []
        ft_ord = 3 + len(branches) * 4 + 2
        for fi, ft in enumerate(floating_topics):
            ft_branches = ft.get("branches") or []
            for idx_b, fbr in enumerate(ft_branches):
                hat = (fbr.get("hat") or "").lower()
                if hat not in HATS:
                    fbr["hat"] = DEFAULT_HAT_CYCLE[idx_b % len(DEFAULT_HAT_CYCLE)]
                self._normalize_summaries(fbr)

            if any(b.get("side") in ("right", "left") for b in ft_branches):
                ft_right = [b for b in ft_branches if b.get("side", "right") == "right"]
                ft_left = list(reversed([b for b in ft_branches if b.get("side") == "left"]))
            else:
                fn = len(ft_branches)
                f_split = math.ceil(fn / 2)
                ft_right = ft_branches[:f_split]
                ft_left = list(reversed(ft_branches[f_split:]))

            ft_label = sanitize_excalidraw_text(ft.get("label") or "浮動主題")
            ft_fs = self.fs_main  # 20px (subordinate to main 24px center)
            ft_w = max(96.0, est_text_w(ft_label, ft_fs) + 42.0)
            ft_h = max(56.0, est_text_h(ft_label, ft_fs) + 28.0)

            ft_top_y = 0.0
            fr_bot = self._assign_tree_ys(ft_right, ft_top_y, leaf_step=46.0, branch_gap=26.0) if ft_right else ft_top_y
            fl_bot = self._assign_tree_ys(ft_left, ft_top_y, leaf_step=46.0, branch_gap=26.0) if ft_left else ft_top_y
            if ft_left and ft_right:
                if fl_bot < fr_bot:
                    self._rescale_side(ft_left, ft_top_y, fl_bot, fr_bot)
                    fl_bot = fr_bot
                elif fr_bot < fl_bot:
                    self._rescale_side(ft_right, ft_top_y, fr_bot, fl_bot)
                    fr_bot = fl_bot
            ft_span_h = max(fr_bot, fl_bot) - ft_top_y

            # Target Y aligned to requested vertical ratio of the main mind map
            y_ratio = float(ft.get("y_ratio", 0.36 + fi * 0.28))
            ft_cy = round(top_y + (bottom_y - top_y) * y_ratio, 1)
            dy_shift = ft_cy - (ft_top_y + ft_span_h / 2.0)
            for b in ft_right + ft_left:
                self._shift_subtree_y(b, dy_shift)

            # Compute left/right horizontal reach of this floating mini-mindmap
            def ft_reach(br_list):
                def _dfs(nd, lvl, acc):
                    g = 72.0 if lvl == 2 else self._gap_for_level(lvl)
                    r = acc + g + self._node_width(nd, lvl)
                    best = r
                    for ch in nd.get("children") or []:
                        best = max(best, _dfs(ch, lvl + 1, r))
                    return best
                return max((_dfs(b, 2, 0.0) for b in br_list), default=0.0)

            ft_r_reach = ft_reach(ft_right)
            ft_l_reach = ft_reach(ft_left)

            # Position floating topic cleanly outside the main mind map without overlap
            def _el_bounds_x(el):
                pts = el.get("points")
                if pts:
                    xs = [el["x"] + p[0] for p in pts]
                    return min(xs), max(xs)
                return el["x"], el["x"] + el["width"]

            cur_min_x = min((_el_bounds_x(el)[0] for el in self.elements), default=0.0)
            cur_max_x = max((_el_bounds_x(el)[1] for el in self.elements), default=cx + 400.0)
            ft_side = (ft.get("side") or "left").lower()
            if ft_side == "right":
                ft_cx = round(cur_max_x + 120.0 + ft_l_reach + ft_w / 2.0, 1)
            else:
                ft_cx = round(cur_min_x - 120.0 - ft_r_reach - ft_w / 2.0, 1)

            ft_shape = (ft.get("shape") or "starburst").lower()
            if ft_shape == "starburst":
                self._add_starburst(f"ft-center-{fi+1}", ft_cx, ft_cy, ft_w / 2.0 + 10.0, ft_h / 2.0 + 10.0, stroke="#0ea5e9", bg="#ffffff", order=ft_ord)
            else:
                self.elements.append(
                    self._base_el(f"ft-center-{fi+1}", "rectangle", ft_cx - ft_w / 2.0, ft_cy - ft_h / 2.0, ft_w, ft_h, "#0ea5e9", bg="#f8fafc", sw=2.5, roundness={"type": 3}, order=ft_ord)
                )
            self._add_text_centered(ft_label, ft_cx, ft_cy, ft_fs, "#0f172a", order=ft_ord, link=ft.get("link"))

            # Render floating topic branches (level 2 styling so main center stays visually dominant)
            def render_ft_side(br_list, side: int):
                edge_x = ft_cx + side * (ft_w / 2.0)
                m_ft = len(br_list)
                step_y_ft = min(18.0, (ft_h - 18.0) / max(1, m_ft - 1)) if m_ft > 1 else 0.0

                def draw_ft_node(nd, lvl, px, py, bkey, pal):
                    counter[0] += 1
                    uid = f"{bkey}-n{counter[0]}"
                    fs = self._fs_for_level(lvl)
                    sw = 2.6 if lvl == 2 else self._sw_for_level(lvl)
                    gap = 72.0 if lvl == 2 else self._gap_for_level(lvl)
                    nw = self._node_width(nd, lvl)
                    in_x = px + side * gap
                    out_x = in_x + side * nw
                    ny = nd["_y"]
                    self._add_scurve(f"curve-{uid}", px, py, in_x, ny, pal["line"], sw=sw, order=ft_ord + 1)
                    self._add_line(f"ul-{uid}", in_x, ny, out_x, ny, pal["line"], sw=sw, order=ft_ord + 1)
                    self._add_text(nd["label"], (in_x + out_x) / 2.0, ny - 4, fs, pal["text"], order=ft_ord + 1, link=nd.get("link"))
                    for ch in nd.get("children") or []:
                        draw_ft_node(ch, lvl + 1, out_x, ny, bkey, pal)

                for bi_ft, br_ft in enumerate(br_list):
                    pal = HATS[br_ft["hat"]]
                    sy_ft = ft_cy + (bi_ft - (m_ft - 1) / 2.0) * step_y_ft
                    draw_ft_node(br_ft, 2, edge_x, sy_ft, f"ft{fi+1}-b{bi_ft+1}", pal)

            render_ft_side(ft_right, +1)
            render_ft_side(ft_left, -1)

        # === Cross-hierarchy Dashed Curved Links (Smart Perimeter Routing) ===
        cross_links = self.spec.get("cross_links") or []
        max_el_bottom = max((el["y"] + el["height"] for el in self.elements), default=bottom_y)
        max_arch_bottom = max(bottom_y, max_el_bottom)
        xref_ord = 3 + len(branches) * 4 + 1

        # Collect all rendered horizontal intervals per y for perimeter clearance (texts + summary boxes)
        all_node_boxes = []
        for te in self.elements:
            if te["type"] == "text" or te["id"].startswith("sum-box-"):
                all_node_boxes.append((te["x"], te["x"] + te["width"], te["y"], te["y"] + te["height"]))

        def clear_x_for_band(side: int, y_lo: float, y_hi: float, pad: float = 68.0) -> float:
            xs = []
            for x1, x2, y1, y2 in all_node_boxes:
                if y2 >= y_lo - 12 and y1 <= y_hi + 12:
                    xs.append(x2 if side == 1 else x1)
            if not xs:
                return cx + side * 400
            return (max(xs) + pad) if side == 1 else (min(xs) - pad)

        top_arch_idx = 0
        bot_arch_idx = 0

        for xi, link in enumerate(cross_links):
            src_lbl = sanitize_excalidraw_text(link["from"])
            dst_lbl = sanitize_excalidraw_text(link["to"])
            lbl = sanitize_excalidraw_text(link.get("label") or "")
            if src_lbl not in self.anchors or dst_lbl not in self.anchors:
                print(f"[WARN] Cross-link skipped (node not found): {src_lbl} <-> {dst_lbl}", file=sys.stderr)
                continue

            a_out, a_in, a_y, a_side, _ = self.anchors[src_lbl][0]
            b_out, b_in, b_y, b_side, _ = self.anchors[dst_lbl][0]
            eid = f"xref-{xi + 1}"

            if a_side == b_side:
                y_lo, y_hi = min(a_y, b_y), max(a_y, b_y)
                outer_x = clear_x_for_band(a_side, y_lo, y_hi, pad=66.0)
                outer_dist = abs(outer_x - (max(a_out, b_out) if a_side == 1 else min(a_out, b_out)))
                use_direct = link.get("route") == "direct" or (link.get("route") != "outer" and outer_dist > 140.0)
                if use_direct:
                    # Local clean curve between facing vertical edges (avoids crossing child subtrees)
                    if a_y <= b_y:
                        t_in, t_out, t_y = a_in, a_out, a_y
                        b_in2, b_out2, b_y2 = b_in, b_out, b_y
                    else:
                        t_in, t_out, t_y = b_in, b_out, b_y
                        b_in2, b_out2, b_y2 = a_in, a_out, a_y
                    p0 = ((t_in + t_out) / 2.0, t_y + 8.0)
                    p3 = ((b_in2 + b_out2) / 2.0, b_y2 - 26.0)
                    dy_loc = p3[1] - p0[1]
                    if abs(p0[0] - p3[0]) < 24.0:
                        bow = a_side * 24.0
                        c1 = (p0[0] + bow, p0[1] + dy_loc * 0.30)
                        c2 = (p3[0] + bow, p3[1] - dy_loc * 0.30)
                    else:
                        c1 = (p0[0], p0[1] + dy_loc * 0.45)
                        c2 = (p3[0], p3[1] - dy_loc * 0.45)
                    self._add_dashed_arc(eid, p0, c1, c2, p3, stroke="#2563eb", order=xref_ord)
                    if lbl:
                        mid_x = (p0[0] + p3[0]) / 2.0 + a_side * 28.0
                        self._add_text(lbl, mid_x, (p0[1] + p3[1]) / 2.0 + 4, self.fs_leaf, "#475569", order=xref_ord)
                else:
                    # Same side outer perimeter arc
                    p0 = (a_out + a_side * 10, a_y - 4)
                    p3 = (b_out + b_side * 10, b_y - 4)
                    c1 = (outer_x, a_y + (16 if b_y > a_y else -16))
                    c2 = (outer_x, b_y + (-16 if b_y > a_y else 16))
                    self._add_dashed_arc(eid, p0, c1, c2, p3, order=xref_ord)
                    if lbl:
                        lbl_w = est_text_w(lbl, self.fs_leaf)
                        lbl_cx = outer_x + a_side * (lbl_w / 2 + 12)
                        self._add_text(lbl, lbl_cx, (a_y + b_y) / 2 + 4, self.fs_leaf, "#475569", order=xref_ord)
            else:
                # Across Left <-> Right: route via top arch or bottom arch
                avg_y = (a_y + b_y) / 2.0
                if avg_y <= cy:
                    arch_y = 132.0 - top_arch_idx * 26.0
                    top_arch_idx += 1
                    p0 = ((a_out + a_in) / 2, a_y - 24)
                    p3 = ((b_out + b_in) / 2, b_y - 24)
                    if p0[0] > p3[0]:
                        p0, p3 = p3, p0
                    c1 = (cx - 320, arch_y)
                    c2 = (cx + 320, arch_y)
                    self._add_dashed_arc(eid, p0, c1, c2, p3, order=xref_ord)
                    if lbl:
                        self._add_text(lbl, cx, arch_y + 4, self.fs_leaf, "#475569", order=xref_ord)
                else:
                    arch_y = bottom_y + 62.0 + bot_arch_idx * 34.0
                    bot_arch_idx += 1
                    max_arch_bottom = max(max_arch_bottom, arch_y + 24.0)
                    p0 = ((a_out + a_in) / 2, a_y + 12)
                    p3 = ((b_out + b_in) / 2, b_y + 12)
                    if p0[0] > p3[0]:
                        p0, p3 = p3, p0
                    c1 = (cx - 320, arch_y)
                    c2 = (cx + 320, arch_y)
                    self._add_dashed_arc(eid, p0, c1, c2, p3, order=xref_ord)
                    if lbl:
                        self._add_text(lbl, cx, arch_y + 20, self.fs_leaf, "#475569", order=xref_ord)

        # === Footer legend ===
        hat_summary = "・".join(f"{HATS[br['hat']]['zh']}{br['label'][:2]}" for br in branches)
        footer = sanitize_excalidraw_text(
            self.spec.get("footer")
            or f"順時鐘主幹「1點→11點」｜六頂思考帽：{hat_summary}｜底線節點 × 曲線分支｜字號 {self.fs_center}/{self.fs_main}/{self.fs_sub}/{self.fs_leaf}px"
        )
        self._add_text(footer, cx, max_arch_bottom + 54.0, self.fs_leaf, "#475569", order=xref_ord + 1)

        # Normalize canvas coordinates so all elements stay comfortably positive (min_x >= 60)
        def _el_min_x(el):
            pts = el.get("points")
            if pts:
                return el["x"] + min(p[0] for p in pts)
            return el["x"]

        all_min_x = min((_el_min_x(el) for el in self.elements), default=60.0)
        if all_min_x < 60.0:
            shift_x = round(60.0 - all_min_x, 1)
            for el in self.elements:
                el["x"] = round(el["x"] + shift_x, 1)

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


# =============================================================================
# 5. Automated Geometric & Rule Verification
# =============================================================================

def _eval_catmull_rom(el, substeps=8):
    ox, oy = el["x"], el["y"]
    pts = [(ox + p[0], oy + p[1]) for p in el["points"]]
    out = []
    n = len(pts)
    for i in range(n - 1):
        p0 = pts[max(0, i - 1)]
        p1 = pts[i]
        p2 = pts[i + 1]
        p3 = pts[min(n - 1, i + 2)]
        cp1x = p1[0] + (p2[0] - p0[0]) / 6.0
        cp1y = p1[1] + (p2[1] - p0[1]) / 6.0
        cp2x = p2[0] - (p3[0] - p1[0]) / 6.0
        cp2y = p2[1] - (p3[1] - p1[1]) / 6.0
        for s in range(substeps):
            t = s / substeps
            mt = 1.0 - t
            x = mt**3 * p1[0] + 3 * mt**2 * t * cp1x + 3 * mt * t**2 * cp2x + t**3 * p2[0]
            y = mt**3 * p1[1] + 3 * mt**2 * t * cp1y + 3 * mt * t**2 * cp2y + t**3 * p2[1]
            out.append((x, y))
    out.append(pts[-1])
    return out


def _seg_intersect(a1, a2, b1, b2):
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    d1 = cross(b1, b2, a1)
    d2 = cross(b1, b2, a2)
    d3 = cross(a1, a2, b1)
    d4 = cross(a1, a2, b2)
    return (d1 * d2 < -1e-6) and (d3 * d4 < -1e-6)


def verify_diagram(data: dict) -> dict:
    elements = data["elements"]
    text_els = [e for e in elements if e["type"] == "text"]

    # 1. Strict 8-char alphanumeric ID check for all text elements
    bad_ids = [e["id"] for e in text_els if not re.fullmatch(r"[A-Za-z0-9]{8}", e["id"])]

    # 2. Text-to-text overlap check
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

    # 3. Catmull-Rom overshoot & curve intersection check
    curve_els = [e for e in elements if e["id"].startswith("curve-")]
    overshoots = []
    curve_polys = []
    for ce in curve_els:
        poly = _eval_catmull_rom(ce, substeps=8)
        y0, y1 = poly[0][1], poly[-1][1]
        lo, hi = min(y0, y1), max(y0, y1)
        min_y = min(p[1] for p in poly)
        max_y = max(p[1] for p in poly)
        if min_y < lo - 0.15 or max_y > hi + 0.15:
            overshoots.append((ce["id"], round(min_y, 1), round(max_y, 1), round(lo, 1), round(hi, 1)))
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        curve_polys.append((ce["id"], poly, (min(xs), min(ys), max(xs), max(ys))))

    intersections = []
    for i in range(len(curve_polys)):
        id1, p1, bb1 = curve_polys[i]
        for j in range(i + 1, len(curve_polys)):
            id2, p2, bb2 = curve_polys[j]
            if bb1[0] > bb2[2] or bb1[2] < bb2[0] or bb1[1] > bb2[3] or bb1[3] < bb2[1]:
                continue
            hit = False
            for a in range(1, len(p1) - 2):
                for b in range(1, len(p2) - 2):
                    if _seg_intersect(p1[a], p1[a + 1], p2[b], p2[b + 1]):
                        hit = True
                        break
                if hit:
                    break
            if hit:
                intersections.append((id1, id2))

    # 4. Summary box overlap check & identify summary texts
    sum_boxes = [e for e in elements if e["id"].startswith("sum-box-")]
    sum_box_overlaps = []
    for i in range(len(sum_boxes)):
        a = sum_boxes[i]
        for j in range(i + 1, len(sum_boxes)):
            b = sum_boxes[j]
            if (
                a["x"] < b["x"] + b["width"] + 2
                and a["x"] + a["width"] + 2 > b["x"]
                and a["y"] < b["y"] + b["height"] + 2
                and a["y"] + a["height"] + 2 > b["y"]
            ):
                sum_box_overlaps.append((a["id"], b["id"]))

    summary_text_ids = set()
    for te in text_els:
        tcx = te["x"] + te["width"] / 2.0
        tcy = te["y"] + te["height"] / 2.0
        for sb in sum_boxes:
            if sb["x"] <= tcx <= sb["x"] + sb["width"] and sb["y"] <= tcy <= sb["y"] + sb["height"]:
                summary_text_ids.add(te["id"])
                break
            elif (
                sb["x"] < te["x"] + te["width"] + 2
                and sb["x"] + sb["width"] + 2 > te["x"]
                and sb["y"] < te["y"] + te["height"] + 2
                and sb["y"] + sb["height"] + 2 > te["y"]
            ):
                sum_box_overlaps.append((sb["id"], te["text"]))

    # 5. Keyword length audit (> 9 CJK chars on regular branch nodes; excludes summary capsules)
    long_nodes = []
    for te in text_els:
        if te["id"] in summary_text_ids:
            continue
        if te["fontSize"] in (20, 16, 14) and "｜" not in te["text"] and "・" not in te["text"]:
            cjk = count_cjk(te["text"])
            if cjk > 9:
                long_nodes.append((te["text"], cjk))

    return {
        "total_elements": len(elements),
        "text_count": len(text_els),
        "curve_count": len(curve_els),
        "summary_count": len(sum_boxes),
        "bad_text_ids": bad_ids,
        "text_overlaps": text_overlaps,
        "summary_box_overlaps": sum_box_overlaps,
        "curve_overshoots": overshoots,
        "curve_intersections": intersections,
        "long_nodes_gt9": long_nodes,
    }


# =============================================================================
# 6. Output Serializers & CLI Entry Point
# =============================================================================

def format_obsidian_md(data: dict, compress: bool = True) -> str:
    text_els = [e for e in data["elements"] if e["type"] == "text" and not e.get("isDeleted")]
    text_section = "\n\n".join(f"{e['text']} ^{e['id']}" for e in text_els)
    linked_els = [e for e in data["elements"] if e.get("link") and not e.get("isDeleted")]
    links_block = ""
    if linked_els:
        links_body = "\n\n".join(f"{e['id']}: {e['link']}" for e in linked_els)
        links_block = f"\n\n## Element Links\n{links_body}"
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
        f"{text_section}{links_block}\n\n"
        "%%\n"
        "## Drawing\n"
        f"{drawing_block}\n"
        "%%"
    )


def main():
    parser = argparse.ArgumentParser(
        description="Generate Excalidraw Mind Maps (underline nodes + zero-overshoot Smoothstep curves + auto collision check)."
    )
    parser.add_argument("input", help="Input file (.md outline or .json spec, or '-' for JSON stdin)")
    parser.add_argument("-o", "--output", help="Output file path (auto-named if omitted)")
    parser.add_argument(
        "--mode",
        choices=["obsidian", "standard", "animated"],
        default="obsidian",
        help="Output mode: obsidian (.mindmap.excalidraw.md), standard (.excalidraw), or animated (.animate.excalidraw)",
    )
    parser.add_argument("--base-font", type=int, default=20, help="Base font size (default: 20 -> 24/20/16/14px)")
    parser.add_argument("--uncompressed", action="store_true", help="Write plain json instead of compressed-json in obsidian mode")
    parser.add_argument("--seed", type=int, default=20261216, help="Random seed for deterministic IDs/seeds")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero if any geometric check fails")
    args = parser.parse_args()

    # Load input
    if args.input == "-":
        raw = sys.stdin.read()
        spec = json.loads(raw)
        stem = "mindmap"
    else:
        with open(args.input, "r", encoding="utf-8") as f:
            raw = f.read()
        stem = os.path.splitext(os.path.basename(args.input))[0]
        stem = re.sub(r"[-_.]?mindmap$", "", stem, flags=re.I) or stem
        if args.input.lower().endswith(".json"):
            spec = json.loads(raw)
        else:
            spec = parse_markdown_outline(raw, fallback_title=stem)

    # Build & verify
    builder = MindMapBuilder(spec, mode=args.mode, base_font=args.base_font, seed=args.seed)
    data = builder.build()
    report = verify_diagram(data)

    # Determine output path
    if args.output:
        out_path = args.output
    else:
        ext = (
            ".mindmap.excalidraw.md"
            if args.mode == "obsidian"
            else (".animate.excalidraw" if args.mode == "animated" else ".mindmap.excalidraw")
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

    # Print audit summary
    print(f"Saved: {out_path}")
    print(
        f"Elements: {report['total_elements']} | Texts: {report['text_count']} | "
        f"Curves: {report['curve_count']} | Summaries: {report['summary_count']}"
    )
    print(
        f"Checks -> bad_text_ids={len(report['bad_text_ids'])}, "
        f"text_overlaps={len(report['text_overlaps'])}, "
        f"summary_box_overlaps={len(report['summary_box_overlaps'])}, "
        f"curve_overshoots={len(report['curve_overshoots'])}, "
        f"curve_intersections={len(report['curve_intersections'])}"
    )
    if report["long_nodes_gt9"]:
        print(f"[NOTICE] Nodes > 9 CJK chars (check exceptions): {report['long_nodes_gt9']}")

    has_err = any([
        report["bad_text_ids"],
        report["text_overlaps"],
        report["summary_box_overlaps"],
        report["curve_overshoots"],
        report["curve_intersections"],
    ])
    if has_err:
        print(f"[ERROR] Verification details: {json.dumps(report, ensure_ascii=False)}", file=sys.stderr)
        if args.strict:
            sys.exit(1)


if __name__ == "__main__":
    main()
