"""
src/parser.py — VB6 line-by-line lexer/parser.

Entry points:
  parse_file(filepath: str) -> list[dict]   — reads a .bas file, returns AST nodes
  parse_line(line: str, context: dict) -> dict — parses one line given parser state

Each node is a dict with at minimum {"type": "...", "raw": "original line", ...}.
Unknown lines become {"type": "unknown", ...} — nothing is silently dropped.
"""

import re

# ── Type mapping tables ──────────────────────────────────────────────────────

VB6_TYPE_MAP = {
    'integer': 'int',   'long': 'int',    'byte': 'int',
    'single':  'float', 'double': 'float','currency': 'float',
    'string':  'str',   'boolean': 'bool',
    'variant': 'Any',   'object': 'object', 'date': 'str',
}

VB6_DEFAULT_MAP = {
    'integer': '0',    'long': '0',    'byte': '0',
    'single':  '0.0',  'double': '0.0','currency': '0.0',
    'string':  '""',   'boolean': 'False',
    'variant': 'None', 'object': 'None', 'date': '""',
}

# ── Compiled regex patterns (all case-insensitive) ───────────────────────────

_F = re.IGNORECASE

_PAT_BLANK       = re.compile(r'^\s*$')
_PAT_COMMENT     = re.compile(r"^\s*(?:'|Rem\s)", _F)
_PAT_LINE_NUM    = re.compile(r'^\d+\s+')           # strip old-style line numbers

_PAT_SUB_END     = re.compile(r'^\s*End\s+Sub\s*$', _F)
_PAT_FUNC_END    = re.compile(r'^\s*End\s+Function\s*$', _F)
_PAT_TYPE_END    = re.compile(r'^\s*End\s+Type\s*$', _F)
_PAT_END_IF      = re.compile(r'^\s*End\s+If\s*$', _F)
_PAT_END_SELECT  = re.compile(r'^\s*End\s+Select\s*$', _F)

_PAT_TYPE_START  = re.compile(r'^\s*Type\s+(\w+)\s*$', _F)
_PAT_TYPE_FIELD  = re.compile(r'^\s*(\w+)(?:\(([^)]*)\))?\s+As\s+(\w+)\s*$', _F)

_PAT_SUB_START   = re.compile(
    r'^\s*(?:Public\s+|Private\s+|Static\s+)?Sub\s+(\w+)\s*\(([^)]*)\)\s*$', _F)
_PAT_FUNC_START  = re.compile(
    r'^\s*(?:Public\s+|Private\s+|Static\s+)?Function\s+(\w+)\s*\(([^)]*)\)\s*(?:As\s+(\w+))?\s*$', _F)

_PAT_CONST       = re.compile(r'^\s*Const\s+(\w+)\s*(?:As\s+\w+\s*)?=\s*(.+)$', _F)
_PAT_REDIM       = re.compile(r'^\s*ReDim\s+(?:Preserve\s+)?(\w+)\(([^)]*)\)\s*$', _F)
_PAT_DIM         = re.compile(r'^\s*Dim\s+(\w+)(?:\(([^)]*)\))?\s+As\s+(\w+)\s*$', _F)

_PAT_IF          = re.compile(r'^\s*If\s+(.+?)\s+Then\s*$', _F)
_PAT_ELSEIF      = re.compile(r'^\s*ElseIf\s+(.+?)\s+Then\s*$', _F)
_PAT_ELSE        = re.compile(r'^\s*Else\s*$', _F)

_PAT_FOR         = re.compile(
    r'^\s*For\s+(\w+)\s*=\s*(.+?)\s+To\s+(.+?)(?:\s+Step\s+(.+))?\s*$', _F)
_PAT_FOR_END     = re.compile(r'^\s*Next(?:\s+\w+)?\s*$', _F)

_PAT_DO_WHILE    = re.compile(r'^\s*Do\s+While\s+(.+)\s*$', _F)
_PAT_LOOP_WHILE  = re.compile(r'^\s*Loop\s+While\s+(.+)\s*$', _F)
_PAT_LOOP        = re.compile(r'^\s*Loop\s*$', _F)
_PAT_DO          = re.compile(r'^\s*Do\s*$', _F)

_PAT_SELECT      = re.compile(r'^\s*Select\s+Case\s+(.+)\s*$', _F)
_PAT_CASE_ELSE   = re.compile(r'^\s*Case\s+Else\s*$', _F)
_PAT_CASE        = re.compile(r'^\s*Case\s+(.+)\s*$', _F)

_PAT_ON_ERROR    = re.compile(r'^\s*On\s+Error\s+(GoTo\s+\w+|Resume\s+Next)\s*$', _F)
_PAT_RESUME_NEXT = re.compile(r'^\s*Resume\s+Next\s*$', _F)

_PAT_MSGBOX      = re.compile(r'^\s*MsgBox\s+(.+)$', _F)
_PAT_OPEN_FILE   = re.compile(
    r'^\s*Open\s+(.+?)\s+For\s+(Input|Output|Append)\s+As\s+#?(\w+)\s*$', _F)
_PAT_CLOSE_FILE  = re.compile(r'^\s*Close\s+#?(\w+)\s*$', _F)
_PAT_PRINT_FILE  = re.compile(r'^\s*Print\s+#?(\w+),\s*(.+)$', _F)
_PAT_LINE_INPUT  = re.compile(r'^\s*Line\s+Input\s+#?(\w+),\s*(\w+)\s*$', _F)

_PAT_EXIT_SUB    = re.compile(r'^\s*Exit\s+Sub\s*$', _F)
_PAT_EXIT_FUNC   = re.compile(r'^\s*Exit\s+Function\s*$', _F)
_PAT_LABEL       = re.compile(r'^\s*(\w+):\s*$', _F)

_PAT_ASSIGNMENT  = re.compile(r'^\s*(\w+(?:\.\w+)*(?:\([^)]*\))?)\s*=\s*(.+)$', _F)
_PAT_CALL_PAR    = re.compile(r'^\s*(?:Call\s+)?(\w+)\s*\(([^)]*)\)\s*$', _F)
_PAT_CALL_NOPAR  = re.compile(r'^\s*(?:Call\s+)?([A-Za-z]\w*)\s+([^=].*)$', _F)


# ── Helpers ──────────────────────────────────────────────────────────────────

def _strip_inline_comment(line: str) -> str:
    """Remove trailing VB6 ' comment without breaking string literals."""
    in_str = False
    for i, ch in enumerate(line):
        if ch == '"':
            in_str = not in_str
        elif ch == "'" and not in_str:
            return line[:i].rstrip()
    return line


def _parse_params(params_str: str) -> list:
    """Parse 'ByVal a As Integer, ByRef b As String, ...' into list of dicts."""
    if not params_str.strip():
        return []
    result = []
    for part in params_str.split(','):
        part = part.strip()
        if not part:
            continue
        passing = 'byval'
        lo = part.lower()
        if lo.startswith('byref '):
            passing, part = 'byref', part[6:].strip()
        elif lo.startswith('byval '):
            part = part[6:].strip()
        m = re.match(r'(\w+)(?:\s+As\s+(\w+))?', part, re.IGNORECASE)
        if m:
            vb_t = (m.group(2) or 'Variant').lower()
            result.append({
                'name':    m.group(1),
                'vb_type': m.group(2) or 'Variant',
                'py_type': VB6_TYPE_MAP.get(vb_t, 'Any'),
                'passing': passing,
            })
    return result


# ── Core parser ──────────────────────────────────────────────────────────────

def parse_line(line: str, context: dict) -> dict:
    """
    Parse a single VB6 source line into an AST node dict.
    context is mutated to track parser state across lines.
    """
    raw = line.rstrip('\n\r')
    stripped = _PAT_LINE_NUM.sub('', raw)   # drop optional line numbers

    # Blank
    if _PAT_BLANK.match(stripped):
        return {'type': 'blank', 'raw': raw}

    # Full-line comment
    if _PAT_COMMENT.match(stripped.strip()):
        text = stripped.strip()
        text = text[3:].strip() if text.lower().startswith('rem') else text.lstrip("'").strip()
        return {'type': 'comment', 'raw': raw, 'text': text}

    # Strip inline comments for matching (keep raw intact for output)
    clean = _strip_inline_comment(stripped).strip()

    # ── Block-enders (check early to avoid mis-matching) ──────────────────────
    if _PAT_SUB_END.match(clean):
        context.update(in_sub=False, current_scope=None)
        return {'type': 'sub_end', 'raw': raw}
    if _PAT_FUNC_END.match(clean):
        context.update(in_function=False, current_scope=None)
        return {'type': 'function_end', 'raw': raw}
    if _PAT_TYPE_END.match(clean):
        context['in_type'] = False
        return {'type': 'type_end', 'raw': raw}
    if _PAT_END_IF.match(clean):
        return {'type': 'end_if', 'raw': raw}
    if _PAT_END_SELECT.match(clean):
        return {'type': 'end_select', 'raw': raw}

    # ── Type block ────────────────────────────────────────────────────────────
    m = _PAT_TYPE_START.match(clean)
    if m:
        context.update(in_type=True, current_type=m.group(1))
        return {'type': 'type_start', 'raw': raw, 'name': m.group(1)}

    if context.get('in_type'):
        m = _PAT_TYPE_FIELD.match(clean)
        if m:
            vb_t = m.group(3).lower()
            return {
                'type': 'type_field', 'raw': raw,
                'name': m.group(1), 'array_size': m.group(2),
                'vb_type': m.group(3),
                'py_type': VB6_TYPE_MAP.get(vb_t, 'Any'),
                'default': VB6_DEFAULT_MAP.get(vb_t, 'None'),
            }
        return {'type': 'unknown', 'raw': raw, 'text': clean}

    # ── Sub / Function headers ────────────────────────────────────────────────
    m = _PAT_SUB_START.match(clean)
    if m:
        context.update(in_sub=True, current_scope=m.group(1))
        return {'type': 'sub_start', 'raw': raw,
                'name': m.group(1), 'params': _parse_params(m.group(2))}

    m = _PAT_FUNC_START.match(clean)
    if m:
        context.update(in_function=True, current_scope=m.group(1))
        ret_vb = (m.group(3) or 'Variant').lower()
        return {
            'type': 'function_start', 'raw': raw, 'name': m.group(1),
            'params': _parse_params(m.group(2)),
            'return_type':    m.group(3) or 'Variant',
            'py_return_type': VB6_TYPE_MAP.get(ret_vb, 'Any'),
        }

    # ── Variable declarations ─────────────────────────────────────────────────
    m = _PAT_CONST.match(clean)
    if m:
        return {'type': 'const', 'raw': raw, 'name': m.group(1), 'value': m.group(2).strip()}

    m = _PAT_REDIM.match(clean)
    if m:
        return {'type': 'redim', 'raw': raw, 'name': m.group(1), 'size': m.group(2).strip()}

    m = _PAT_DIM.match(clean)
    if m:
        vb_t = m.group(3).lower()
        return {
            'type': 'dim', 'raw': raw, 'name': m.group(1),
            'array_size': m.group(2),       # None → scalar; "" → Dim x(); "N" → fixed array
            'vb_type': m.group(3),
            'py_type':  VB6_TYPE_MAP.get(vb_t, 'Any'),
            'default':  VB6_DEFAULT_MAP.get(vb_t, 'None'),
        }

    # ── Control flow ──────────────────────────────────────────────────────────
    m = _PAT_IF.match(clean)
    if m:
        return {'type': 'if', 'raw': raw, 'condition': m.group(1).strip()}

    m = _PAT_ELSEIF.match(clean)
    if m:
        return {'type': 'elseif', 'raw': raw, 'condition': m.group(1).strip()}

    if _PAT_ELSE.match(clean):
        return {'type': 'else', 'raw': raw}

    m = _PAT_FOR.match(clean)
    if m:
        return {
            'type': 'for_start', 'raw': raw, 'var': m.group(1),
            'start': m.group(2).strip(), 'stop': m.group(3).strip(),
            'step':  m.group(4).strip() if m.group(4) else None,
        }

    if _PAT_FOR_END.match(clean):
        return {'type': 'for_end', 'raw': raw}

    m = _PAT_DO_WHILE.match(clean)
    if m:
        return {'type': 'do_while_start', 'raw': raw, 'condition': m.group(1).strip()}

    m = _PAT_LOOP_WHILE.match(clean)
    if m:
        return {'type': 'loop_while', 'raw': raw, 'condition': m.group(1).strip()}

    if _PAT_LOOP.match(clean):
        return {'type': 'do_while_end', 'raw': raw}

    if _PAT_DO.match(clean):
        return {'type': 'do_start', 'raw': raw}

    m = _PAT_SELECT.match(clean)
    if m:
        return {'type': 'select_case', 'raw': raw, 'expr': m.group(1).strip()}

    if _PAT_CASE_ELSE.match(clean):
        return {'type': 'case_else', 'raw': raw}

    m = _PAT_CASE.match(clean)
    if m:
        return {'type': 'case', 'raw': raw, 'values': m.group(1).strip()}

    # ── Error handling ────────────────────────────────────────────────────────
    m = _PAT_ON_ERROR.match(clean)
    if m:
        handler = m.group(1).strip()
        return {
            'type': 'on_error', 'raw': raw,
            'handler': handler,
            'is_resume_next': handler.lower() == 'resume next',
        }

    if _PAT_RESUME_NEXT.match(clean):
        return {'type': 'resume_next', 'raw': raw}

    # ── I/O ───────────────────────────────────────────────────────────────────
    m = _PAT_MSGBOX.match(clean)
    if m:
        return {'type': 'msgbox', 'raw': raw, 'args': m.group(1).strip()}

    m = _PAT_OPEN_FILE.match(clean)
    if m:
        mode_map = {'input': 'r', 'output': 'w', 'append': 'a'}
        return {
            'type': 'open_file', 'raw': raw,
            'path': m.group(1).strip(), 'vb_mode': m.group(2),
            'py_mode': mode_map.get(m.group(2).lower(), 'r'),
            'file_num': m.group(3),
        }

    m = _PAT_CLOSE_FILE.match(clean)
    if m:
        return {'type': 'close_file', 'raw': raw, 'file_num': m.group(1)}

    m = _PAT_PRINT_FILE.match(clean)
    if m:
        return {'type': 'print_file', 'raw': raw, 'file_num': m.group(1), 'data': m.group(2).strip()}

    m = _PAT_LINE_INPUT.match(clean)
    if m:
        return {'type': 'line_input', 'raw': raw, 'file_num': m.group(1), 'var': m.group(2)}

    # ── Exit / Labels ─────────────────────────────────────────────────────────
    if _PAT_EXIT_SUB.match(clean):
        return {'type': 'exit_sub', 'raw': raw}
    if _PAT_EXIT_FUNC.match(clean):
        return {'type': 'exit_function', 'raw': raw}

    m = _PAT_LABEL.match(clean)
    if m:
        return {'type': 'label', 'raw': raw, 'name': m.group(1)}

    # ── Function return: inside a Function, "FuncName = value" is a return ────
    if context.get('in_function') and context.get('current_scope'):
        scope = context['current_scope']
        ret_re = re.compile(rf'^\s*{re.escape(scope)}\s*=\s*(.+)$', re.IGNORECASE)
        m = ret_re.match(clean)
        if m:
            return {'type': 'func_return', 'raw': raw, 'value': m.group(1).strip()}

    # ── Assignment ────────────────────────────────────────────────────────────
    m = _PAT_ASSIGNMENT.match(clean)
    if m:
        return {'type': 'assignment', 'raw': raw, 'lhs': m.group(1).strip(), 'rhs': m.group(2).strip()}

    # ── Call (with or without parens) ─────────────────────────────────────────
    m = _PAT_CALL_PAR.match(clean)
    if m:
        return {'type': 'call', 'raw': raw, 'name': m.group(1), 'args': m.group(2).strip()}

    m = _PAT_CALL_NOPAR.match(clean)
    if m:
        return {'type': 'call', 'raw': raw, 'name': m.group(1), 'args': m.group(2).strip()}

    return {'type': 'unknown', 'raw': raw, 'text': clean}


def parse_file(filepath: str) -> list:
    """
    Parse a VB6 .bas file; returns a list of AST node dicts.
    Never raises on bad input — exceptions per-line become 'unknown' nodes.
    """
    context = {
        'in_sub': False, 'in_function': False, 'in_type': False,
        'current_scope': None, 'current_type': None,
    }
    nodes = []
    with open(filepath, 'r', encoding='utf-8', errors='replace') as fh:
        for line in fh:
            try:
                node = parse_line(line, context)
            except Exception:
                node = {'type': 'unknown', 'raw': line.rstrip(), 'text': line.rstrip()}
            nodes.append(node)
    return nodes
