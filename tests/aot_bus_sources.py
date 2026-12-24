"""Build C fixture headers and extract source code for AOT bus tests."""
import re


def _fixture_array(name, values, *, element_type='const uint8_t'):
    items = ','.join(map(str, values))
    return f'static {element_type} {name}[] = {{{items}}};\n'


def fixture_header(spec, *, code=None, defines=None, table=None, mask=None):
    """Use the fixture entry point even when the probe replaces or extends its code."""
    header = f'#define CODE_BANK {spec.bank:#x}\n#define CODE_PC {spec.pc:#x}\n'
    if defines:
        header += ''.join(f'#define {name} {value}\n' for name, value in defines.items())
    header += _fixture_array('code', spec.code if code is None else code)
    if table is not None:
        header += _fixture_array('table_bytes', table)
    if mask is not None:
        header += _fixture_array('mask_bytes', mask)
    return header


def coordinate_guard_header(code, *, pc, y, dbs):
    """The coordinate harness supplies its own entry point and uses mutable code."""
    return (f'#define EXPECTED_GUARD_PC {pc}\n#define GUARD_Y {y}\n' +
            _fixture_array('guard_dbs', dbs, element_type='const unsigned') +
            _fixture_array('code', code, element_type='uint8_t'))


# Keep source offsets intact while ignoring C comments and quoted literals.
_C_NON_CODE = re.compile(r"""
    //(?:\\\n|[^\n])*
  | /\*.*?(?:\*/|\Z)
  | "(?:\\(?:.|\Z)|[^"\\])*(?:"|\Z)
  | '(?:\\(?:.|\Z)|[^'\\])*(?:'|\Z)
""", re.VERBOSE | re.DOTALL)


def _mask_non_code(source):
    return _C_NON_CODE.sub(lambda match: ' ' * len(match[0]), source)


def _unique_match(code, pattern, label):
    matches = list(re.finditer(pattern, code, re.MULTILINE))
    if len(matches) != 1:
        raise ValueError(f'{label}: expected one match, found {len(matches)}')
    return matches[0]


def extract_functions(source, signature, names):
    """Copy the requested definitions from the pinned C sources in probe order."""
    code = _mask_non_code(source)
    parts = []
    for name in names:
        pattern = rf'^[ \t]*({signature}\s+{re.escape(name)})\s*' r'\([^;{}]*\)\s*\{'
        match = _unique_match(code, pattern, name)
        depth = 1
        for i in range(match.end(), len(code)):
            depth += (code[i] == '{') - (code[i] == '}')
            if depth == 0:
                parts.append(source[match.start(1):i + 1] + '\n')
                break
        else:
            raise ValueError(f'{name}: unterminated function body')
    return ''.join(parts)


def legacy_palette_source(source):
    """Redirect the synthetic palette probe and its trace labels to the legacy control."""
    entry = 'Probe_M1X1'
    helpers = {
        'M1AotPaletteWrite8': 'LegacyPaletteWrite8',
        'M1AotPaletteWriteSupported': 'LegacyPaletteWriteSupported',
    }
    probe = extract_functions(source, 'RecompReturn', (entry,))
    code = re.sub(r'\bextern\b[^;{}]*;', '', _mask_non_code(probe))
    # Each of the three stores (index, low byte, high byte) needs both calls.
    for name in helpers:
        calls = len(re.findall(rf'\b{name}\s*\(', code))
        if calls != 3:
            raise ValueError(f'{name}: expected 3 calls, found {calls}')
    renames = {entry: 'LegacyProbe_M1X1', **helpers}
    pattern = r'\b(?:' + '|'.join(renames) + r')\b'
    return re.sub(pattern, lambda match: renames[match[0]], source)


def extract_opcode_clocks(source):
    """Copy the bridge's post-op clock updates up to cartridge/APU scheduling."""
    code = _mask_non_code(source)
    start = _unique_match(code, r'^[ \t]*unsigned\s+_internal\s*=\s*'
                          r'\(unsigned\)\s*_cyc\s*>\s*s_interp_bus_cycles\b',
                          'post-op clock start').start()
    # The pinned updates are straight-line code. Never borrow a later block's guard.
    block = re.split(r'[{}]', code[start:], maxsplit=1)[0]
    end = _unique_match(block, r'^[ \t]*if\s*\(\s*g_snes\s*&&\s*g_snes\s*->\s*cart\s*\)',
                        'post-op cartridge guard').start()
    return source[start:start + end]
