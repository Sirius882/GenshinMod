# 3DMigoto offline shader assembler

Upstream: https://github.com/bo3b/3Dmigoto, release 1.3.16, asset `cmd_Decompiler-1.3.16.zip`.
The archive digest is recorded in `SOURCE.json`. These tools are not deployed into GIMI.

Run `cmd_Decompiler.exe -a fixture.asm` from a task directory under the project root `.cache`.
It writes the assembled `.shdr` beside the input. This validates DXBC assembly; it does not establish that a game shader matches a patch.
