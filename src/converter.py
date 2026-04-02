"""
src/converter.py — VB6 AST → Python 3 code generator.

Entry point:
  convert_file(source_path, output_path=None) -> str

Walks the node list from src/parser.parse_file(), tracks indentation depth,
and emits idiomatic Python 3. Unknown constructs are preserved as comments so
nothing is silently dropped.
"""

import re
from pathlib import Path
from src.parser import parse_file, VB6_DEFAULT_MAP

HEADER = "# Auto-generated Python 3 code — migrated from VB6 by vb6-to-python-migrator"
_F = re.IGNORECASE


# ── Expression-level helpers ─────────────────────────────────────────────────

def _balanced_sub(func_name: str, transform, text: str) -> str:
    """
    Replace every occurrence of func_name(args) in text using transform(args).
    Skips matches inside string literals. Handles nested parentheses.
    """
    pat = re.compile(rf'\b{re.escape(func_name)}\s*\(', re.IGNORECASE)
    out = []
    pos = 0
    in_str = False

    while pos < len(text):
        ch = text[pos]

        # Track string state
        if ch == '"':
            in_str = not in_str
            out.append(ch)
            pos += 1
            continue

        if in_str:
            out.append(ch)
            pos += 1
            continue

        # Outside a string — check for func_name( at this position
        m = pat.match(text, pos)
        if m:
            depth, i, inner_str = 1, m.end(), False
            while i < len(text) and depth > 0:
                c = text[i]
                if c == '"':
                    inner_str = not inner_str
                elif not inner_str:
                    depth += (c == '(') - (c == ')')
                i += 1
            inner = text[m.end():i - 1]
            out.append(transform(inner))
            pos = i
        else:
            out.append(ch)
            pos += 1

    return ''.join(out)


def _split_args(inner: str) -> list:
    """Split comma-separated function args, respecting nested parens and strings."""
    args, depth, in_str, cur = [], 0, False, []
    for ch in inner:
        if ch == '"' and not in_str:
            in_str = True; cur.append(ch)
        elif ch == '"' and in_str:
            in_str = False; cur.append(ch)
        elif in_str:
            cur.append(ch)
        elif ch == '(' :
            depth += 1; cur.append(ch)
        elif ch == ')':
            depth -= 1; cur.append(ch)
        elif ch == ',' and depth == 0:
            args.append(''.join(cur)); cur = []
        else:
            cur.append(ch)
    if cur:
        args.append(''.join(cur))
    return args


def convert_expression(expr: str, is_condition: bool = False) -> str:
    """
    Best-effort translation of a VB6 expression to Python 3 syntax.
    Pass is_condition=True for If/While/For conditions so bare = becomes ==.
    """
    if not expr:
        return expr
    e = expr.strip()

    # ── Method-chain style (must use balanced-paren matching for nesting) ──
    e = _balanced_sub('UCase',  lambda x: f'{x}.upper()', e)
    e = _balanced_sub('LCase',  lambda x: f'{x}.lower()', e)
    e = _balanced_sub('Trim',   lambda x: f'{x}.strip()', e)
    e = _balanced_sub('LTrim',  lambda x: f'{x}.lstrip()', e)
    e = _balanced_sub('RTrim',  lambda x: f'{x}.rstrip()', e)

    def _left(inner):
        p = _split_args(inner)
        return f'{p[0].strip()}[:{p[1].strip()}]' if len(p) >= 2 else inner

    def _right(inner):
        p = _split_args(inner)
        return f'{p[0].strip()}[-{p[1].strip()}:]' if len(p) >= 2 else inner

    def _mid(inner):
        p = [x.strip() for x in _split_args(inner)]
        if len(p) == 3:
            return f'{p[0]}[{p[1]}-1:{p[1]}-1+{p[2]}]'
        if len(p) == 2:
            return f'{p[0]}[{p[1]}-1:]'
        return inner

    e = _balanced_sub('Left',  _left,  e)
    e = _balanced_sub('Right', _right, e)
    e = _balanced_sub('Mid',   _mid,   e)
    e = _balanced_sub('Len',   lambda x: f'len({x})', e)

    # ── Math / type-conversion functions ──────────────────────────────────────
    e = _balanced_sub('Sqr',   lambda x: f'math.sqrt({x})', e)
    e = _balanced_sub('Int',   lambda x: f'int({x})',        e)
    e = _balanced_sub('Abs',   lambda x: f'abs({x})',        e)
    e = _balanced_sub('Chr',   lambda x: f'chr({x})',        e)
    e = _balanced_sub('CInt',  lambda x: f'int({x})',        e)
    e = _balanced_sub('CDbl',  lambda x: f'float({x})',      e)
    e = _balanced_sub('CSng',  lambda x: f'float({x})',      e)
    e = _balanced_sub('CStr',  lambda x: f'str({x})',        e)
    e = _balanced_sub('CBool', lambda x: f'bool({x})',       e)
    e = _balanced_sub('Str',   lambda x: f'str({x})',        e)

    # ── I/O functions ─────────────────────────────────────────────────────────
    def _inputbox(inner):
        p = _split_args(inner)
        return f'input({p[0].strip()})' if p else 'input()'

    # MsgBox in expression context (return value used) → input() + TODO note
    def _msgbox_expr(inner):
        p = _split_args(inner)
        msg = p[0].strip() if p else '""'
        return f'input({msg})  # TODO: was MsgBox — handle response'

    e = _balanced_sub('InputBox', _inputbox,    e)
    e = _balanced_sub('MsgBox',   _msgbox_expr, e)

    # ── VB6 error object properties ───────────────────────────────────────────
    e = re.sub(r'\bErr\.Number\b',      'type(e).__name__', e, flags=_F)
    e = re.sub(r'\bErr\.Description\b', 'str(e)',           e, flags=_F)

    # ── Boolean / null literals ───────────────────────────────────────────────
    e = re.sub(r'\bTrue\b',    'True',  e, flags=_F)
    e = re.sub(r'\bFalse\b',   'False', e, flags=_F)
    e = re.sub(r'\bNothing\b', 'None',  e, flags=_F)

    # ── Logical operators ─────────────────────────────────────────────────────
    e = re.sub(r'\bNot\s+', 'not ', e, flags=_F)
    e = re.sub(r'\bAnd\b',  'and',  e, flags=_F)
    e = re.sub(r'\bOr\b',   'or',   e, flags=_F)

    # ── VB6 dialog constants → numeric equivalents ────────────────────────────
    for name, val in [
        ('vbYesNo', '4'), ('vbYes', '6'), ('vbNo', '7'),
        ('vbOK', '1'),    ('vbCancel', '2'), ('vbOKCancel', '1'),
        ('vbInformation', '64'), ('vbExclamation', '48'),
        ('vbCritical', '16'),    ('vbQuestion', '32'),
    ]:
        e = re.sub(rf'\b{name}\b', val, e, flags=_F)

    # ── String concatenation & → + (lossy: may need str() casts) ─────────────
    e = re.sub(r'\s*&\s*', ' + ', e)

    # ── Arithmetic ────────────────────────────────────────────────────────────
    e = re.sub(r'\s+Mod\s+', ' % ', e, flags=_F)
    e = e.replace('^', '**')
    # Integer division: \ but not \\ (escaped backslash)
    e = re.sub(r'(?<![\\])\\(?![\\])', ' // ', e)

    # ── Comparison ────────────────────────────────────────────────────────────
    e = re.sub(r'\s*<>\s*', ' != ', e)

    # ── File I/O stubs ────────────────────────────────────────────────────────
    e = re.sub(r'\bEOF\s*\((\w+)\)',  r'_is_eof(\1)',  e, flags=_F)
    e = re.sub(r'\bFreeFile\b',       '_free_file()',  e, flags=_F)

    # ── Condition-only: bare = → == ───────────────────────────────────────────
    if is_condition:
        # Replace = not preceded by <, >, !, = and not followed by =
        e = re.sub(r'(?<![<>!=])=(?!=)', '==', e)
        e = re.sub(r'===', '==', e)   # clean up any triple-= artifact

    return e


# ── Parameter formatting ─────────────────────────────────────────────────────

def _fmt_params(params: list) -> str:
    return ', '.join(f"{p['name']}: {p['py_type']}" for p in params)


# ── For-loop range builder ────────────────────────────────────────────────────

def _for_range(var: str, start: str, stop: str, step) -> str:
    """Build a Python for/range statement from VB6 For loop components."""
    s = convert_expression(start)
    e = convert_expression(stop)

    if not step:                        # no Step clause → step=1
        try:
            return f'for {var} in range({s}, {int(e) + 1}):'
        except ValueError:
            return f'for {var} in range({s}, {e} + 1):'

    st = convert_expression(step)
    try:
        sv = int(st)
        if sv < 0:
            adj = str(int(e) - 1) if e.lstrip('-').isdigit() else f'{e} - 1'
        else:
            adj = str(int(e) + 1) if e.lstrip('-').isdigit() else f'{e} + 1'
        return f'for {var} in range({s}, {adj}, {st}):'
    except ValueError:
        return f'for {var} in range({s}, {e} + 1, {st}):  # TODO: verify step direction'


# ── Main converter ────────────────────────────────────────────────────────────

def convert_file(source_path: str, output_path: str = None) -> str:
    """
    Parse a VB6 .bas file and return the equivalent Python 3 source as a string.
    If output_path is provided, also writes the result to disk.
    """
    nodes = parse_file(source_path)

    body: list = []
    depth = 0
    needs_math = False
    needs_dataclass = False
    has_main_sub = False
    in_select = False
    in_case_body = False
    in_do_loop = False
    file_vars: dict = {}        # file_num (str) → Python variable name
    scope_stack: list = []      # depth before each Sub/Function entry

    def emit(text: str, d: int = None):
        body.append('    ' * (depth if d is None else d) + text)

    def blank():
        body.append('')

    for node in nodes:
        t = node['type']

        if t == 'blank':
            blank()

        elif t == 'comment':
            emit(f"# {node['text']}")

        # ── Sub / Function definitions ─────────────────────────────────────
        elif t == 'sub_start':
            name = node['name']
            if name.lower() == 'main':
                has_main_sub = True
            fn = name[0].lower() + name[1:]
            scope_stack.append(depth)
            blank()
            emit(f"def {fn}({_fmt_params(node['params'])}):")
            depth += 1
            for p in node['params']:
                if p.get('passing') == 'byref':
                    emit(f"# NOTE: {p['name']} is ByRef in VB6 — pass a list/object for mutation")

        elif t == 'sub_end':
            depth = scope_stack.pop() if scope_stack else max(0, depth - 1)
            blank()

        elif t == 'function_start':
            name = node['name']
            fn   = name[0].lower() + name[1:]
            ret  = node.get('py_return_type', 'Any')
            scope_stack.append(depth)
            blank()
            emit(f"def {fn}({_fmt_params(node['params'])}) -> {ret}:")
            depth += 1
            for p in node['params']:
                if p.get('passing') == 'byref':
                    emit(f"# NOTE: {p['name']} is ByRef in VB6 — pass a list/object for mutation")

        elif t == 'function_end':
            depth = scope_stack.pop() if scope_stack else max(0, depth - 1)
            blank()

        elif t == 'func_return':
            emit(f"return {convert_expression(node['value'])}")

        elif t in ('exit_sub', 'exit_function'):
            emit('return')

        # ── Variable declarations ──────────────────────────────────────────
        elif t == 'dim':
            name    = node['name']
            py_type = node['py_type']
            default = node['default']
            arr     = node.get('array_size')
            if arr is None:
                emit(f'{name}: {py_type} = {default}')
            elif arr.strip() == '':
                emit(f'{name}: list = []  # VB6: Dim {name}() As {node["vb_type"]}')
            else:
                sz = convert_expression(arr.strip())
                try:
                    n = int(sz)
                    emit(f'{name} = [{default}] * {n + 1}  # VB6 array 0..{n}')
                except ValueError:
                    emit(f'{name} = [{default}] * ({sz} + 1)  # VB6 array 0..{sz}')

        elif t == 'redim':
            sz = convert_expression(node['size'])
            try:
                n = int(sz)
                emit(f"{node['name']} = [0] * {n + 1}  # ReDim 0..{n}")
            except ValueError:
                emit(f"{node['name']} = [0] * ({sz} + 1)  # ReDim 0..{sz}")

        elif t == 'const':
            emit(f"{node['name']} = {convert_expression(node['value'])}  # const")

        elif t == 'assignment':
            # VB6 uses () for array subscripts; convert to [] on the LHS.
            # Safe because a function call can never appear on the LHS in VB6.
            lhs = re.sub(r'^(\w+)\(([^)]*)\)$', r'\1[\2]', node['lhs'].strip())
            emit(f"{lhs} = {convert_expression(node['rhs'])}")

        # ── Control flow ──────────────────────────────────────────────────
        elif t == 'if':
            emit(f"if {convert_expression(node['condition'], is_condition=True)}:")
            depth += 1

        elif t == 'elseif':
            depth = max(0, depth - 1)
            emit(f"elif {convert_expression(node['condition'], is_condition=True)}:")
            depth += 1

        elif t == 'else':
            depth = max(0, depth - 1)
            emit('else:')
            depth += 1

        elif t == 'end_if':
            depth = max(0, depth - 1)

        elif t == 'for_start':
            emit(_for_range(node['var'], node['start'], node['stop'], node.get('step')))
            depth += 1

        elif t == 'for_end':
            depth = max(0, depth - 1)

        elif t == 'do_while_start':
            emit(f"while {convert_expression(node['condition'], is_condition=True)}:")
            depth += 1

        elif t == 'do_start':
            emit('while True:  # VB6 Do / Loop While (post-condition check below)')
            depth += 1
            in_do_loop = True

        elif t == 'loop_while':
            cond = convert_expression(node['condition'], is_condition=True)
            emit(f'if not ({cond}):')
            emit('break', depth + 1)
            depth = max(0, depth - 1)
            in_do_loop = False

        elif t == 'do_while_end':
            depth = max(0, depth - 1)

        # ── Select Case → match/case (Python 3.10+) ───────────────────────
        elif t == 'select_case':
            emit(f"match {convert_expression(node['expr'])}:")
            depth += 1
            in_select, in_case_body = True, False

        elif t in ('case', 'case_else'):
            if in_case_body:
                depth = max(0, depth - 1)     # close previous case body
            if t == 'case_else':
                emit('case _:')
            else:
                parts = [convert_expression(v.strip()) for v in node['values'].split(',')]
                emit(f"case {' | '.join(parts)}:")
            depth += 1
            in_case_body = True

        elif t == 'end_select':
            if in_case_body:
                depth = max(0, depth - 1)
            depth = max(0, depth - 1)
            in_select, in_case_body = False, False

        # ── I/O ───────────────────────────────────────────────────────────
        elif t == 'msgbox':
            parts = _split_args(node['args'])
            msg = convert_expression(parts[0].strip()) if parts else '""'
            emit(f'print({msg})  # VB6 MsgBox')

        elif t == 'open_file':
            fnum = node['file_num']
            # Use the variable name directly when it's a named variable, not a literal
            var = fnum if not fnum.isdigit() else f'_file_{fnum}'
            file_vars[fnum] = var
            path = convert_expression(node['path'])
            emit(f"{var} = open({path}, '{node['py_mode']}')  # TODO: use 'with' block")

        elif t == 'close_file':
            fnum = node['file_num']
            var  = file_vars.get(fnum, fnum if not fnum.isdigit() else f'_file_{fnum}')
            emit(f'{var}.close()')

        elif t == 'print_file':
            fnum = node['file_num']
            var  = file_vars.get(fnum, fnum if not fnum.isdigit() else f'_file_{fnum}')
            data = convert_expression(node['data'])
            emit(f'{var}.write(str({data}) + "\\n")')

        elif t == 'line_input':
            fnum = node['file_num']
            var  = file_vars.get(fnum, fnum if not fnum.isdigit() else f'_file_{fnum}')
            emit(f"{node['var']} = {var}.readline().rstrip('\\n')")

        # ── Error handling ────────────────────────────────────────────────
        elif t == 'on_error':
            if node['is_resume_next']:
                emit("# TODO: VB6 'On Error Resume Next' — add try/except around risky lines")
            elif node['handler'].lower() == 'goto 0':
                emit("# VB6 'On Error GoTo 0' — normal error handling re-enabled")
            else:
                # node['handler'] is already "GoTo LabelName", so don't repeat "GoTo"
                emit(f"# VB6 'On Error {node['handler']}'")
                emit('try:')
                depth += 1

        elif t == 'resume_next':
            emit('pass  # VB6 Resume Next')

        elif t == 'label':
            depth = max(0, depth - 1)
            emit(f"except Exception as e:  # VB6 label: {node['name']}")
            depth += 1

        # ── User-defined types → dataclasses ──────────────────────────────
        elif t == 'type_start':
            needs_dataclass = True
            blank()
            emit('@dataclass')
            emit(f"class {node['name']}:")
            depth += 1

        elif t == 'type_end':
            depth = max(0, depth - 1)
            blank()

        elif t == 'type_field':
            arr = node.get('array_size')
            if arr:
                emit(f"{node['name']}: list = field(default_factory=list)"
                     f"  # VB6: {node['name']}({arr}) As {node['vb_type']}")
            else:
                emit(f"{node['name']}: {node['py_type']} = {node['default']}")

        # ── Generic call ──────────────────────────────────────────────────
        elif t == 'call':
            fn   = node['name'][0].lower() + node['name'][1:]
            args = convert_expression(node.get('args', ''))
            emit(f'{fn}({args})')

        elif t == 'unknown':
            emit(f"# [VB6] {node.get('text', node.get('raw', ''))}")

    # ── Detect needed imports from the generated body ────────────────────────
    body_str = '\n'.join(body)
    if 'math.sqrt' in body_str:
        needs_math = True

    # ── Assemble final output ─────────────────────────────────────────────────
    out = [HEADER, '']

    if needs_dataclass:
        out.append('from dataclasses import dataclass, field')
    if needs_math:
        out.append('import math')
    if needs_dataclass or needs_math:
        out.append('')

    out.extend(body)

    if has_main_sub:
        out.extend(['', '', 'if __name__ == "__main__":'])
        out.append('    main()')

    result = '\n'.join(out) + '\n'

    if output_path:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        Path(output_path).write_text(result, encoding='utf-8')

    return result
