"""Run the generator and C compiler for AOT bus timing probes."""
import os
import subprocess
import sys


def emit_source(root, generator, spec, *, code=None, func_name='Probe', declarations=''):
    """Select the generator in a child process so probes can switch versions."""
    if code is None:
        code = spec.code
    offset = spec.offset
    header = (f'#include "cpu_state.h"\n{declarations}'
              '#include "common_cpu_infra.h"\n#include "cpu_trace.h"\n')
    script = ('from snes65816 import set_rom_image_size\n'
              'from v2.emit_function import emit_function\n'
              f'rom=bytearray(0x100000);rom[{offset}:{offset}+{len(code)}]={code!r}\n'
              'set_rom_image_size(len(rom))\n'
              f'print({header!r} + emit_function(bytes(rom),{spec.bank},{spec.pc},'
              f'{spec.m},{spec.x},func_name={func_name!r}))\n')
    env = os.environ.copy()
    env['PYTHONPATH'] = str(generator / 'recompiler')
    return subprocess.run([sys.executable, '-c', script], cwd=root, env=env,
                          capture_output=True, text=True)


def compile_probe(harness, *sources, root, include, workdir, binary,
                  defines=(), fixture_headers=True):
    """Compile one harness against the pinned interpreter and paced accessors."""
    snes = include / 'snes'
    command = ['cc', *(f'-D{define}=1' for define in defines), '-std=c11', '-O2',
               '-DSNESRECOMP_TRACE=0', '-DSNESRECOMP_REVERSE_DEBUG=0',
               f'-I{include}', f'-I{snes}']
    if fixture_headers:
        command.append(f'-I{workdir}')
    command.extend([root / 'tests' / harness, *sources, workdir / 'paced.c',
                    root / 'recomp/aot_timing.c', snes / 'interp816.c', '-o', binary])
    return subprocess.run(list(map(str, command)), capture_output=True, text=True)
