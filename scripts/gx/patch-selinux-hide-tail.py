#!/usr/bin/env python3
"""Fix SELinuxFS /access ignored-tail anomaly in sidex15 selinux_hide.c.

Stock Linux sel_write_access() parses only (scon, tcon, tclass) and ignores any
trailing text. sidex15's ksu_selinux_transaction_write() previously copied a
fixed 127 bytes and ran ksu_should_destroy_context() across the entire buffer,
causing detectors (e.g. Duck Detector's app_zygote probe) that append ':ksu:'
or ':ksu_file:' in the ignored tail to observe an anomalous -EINVAL.

This patch clamps copy_len to min(size, sizeof(kbuf) - 1) and truncates kbuf
right after the second whitespace-delimited token (scon + tcon), preserving all
real /context and /access hiding while matching stock Linux on ignored tails.
"""
from pathlib import Path
import sys


TARGET_DEFAULT = Path("KernelSU-Next/kernel/feature/selinux_hide.c")
MARKER = "/* Truncate ignored tail after scon + tcon */"

OLD_BLOCK = (
    "\tchar kbuf[128] = { 0 };\n"
    "\tif (ksu_copy_from_user_retry(kbuf, buf, 127))\n"
    "\t\tgoto skip_destroy;\n"
    "\n"
    "\tif (!ksu_should_destroy_context(kbuf))\n"
    "\t\tgoto skip_destroy;\n"
    "\n"
    "\t// or copy_to_user? is it writable? or we vm_mmap? or hunt for writable section on start_stack again?\n"
    "\t// NOTE: if this is 'timeable', to equalize, we should call selinux_transaction_write_fn before ret EINVAL\n"
    "\tpr_info(\"selinux_hide: selinux_transaction_write: destroy: %s \\n\", kbuf);\n"
    "\treturn -EINVAL;\n"
)

NEW_BLOCK = (
    "\tsize_t copy_len;\n"
    "\tchar kbuf[128] = { 0 };\n"
    "\tchar *p;\n"
    "\tchar *tx_data;\n"
    "\tu32 tmp_sid = 0;\n"
    "\n"
    "\tcopy_len = (size < sizeof(kbuf) - 1) ? size : (sizeof(kbuf) - 1);\n"
    "\tif (!copy_len)\n"
    "\t\tgoto skip_destroy;\n"
    "\n"
    "\tif (ksu_copy_from_user_retry(kbuf, buf, copy_len))\n"
    "\t\tgoto skip_destroy;\n"
    "\tkbuf[copy_len] = '\\0';\n"
    "\n"
    f"\t{MARKER}\n"
    "\tp = kbuf;\n"
    "\twhile (*p == ' ' || *p == '\\t')\n"
    "\t\tp++;\n"
    "\twhile (*p && *p != ' ' && *p != '\\t' && *p != '\\n' && *p != '\\r')\n"
    "\t\tp++;\n"
    "\twhile (*p == ' ' || *p == '\\t')\n"
    "\t\tp++;\n"
    "\twhile (*p && *p != ' ' && *p != '\\t' && *p != '\\n' && *p != '\\r')\n"
    "\t\tp++;\n"
    "\t*p = '\\0';\n"
    "\n"
    "\tif (!ksu_should_destroy_context(kbuf))\n"
    "\t\tgoto skip_destroy;\n"
    "\n"
    "\t/* Equalize transaction state (simple_transaction_get) and miss-path timing */\n"
    "\ttx_data = simple_transaction_get(file, buf, size);\n"
    "\tif (IS_ERR(tx_data))\n"
    "\t\treturn PTR_ERR(tx_data);\n"
    "\tsecurity_secctx_to_secid(\"u:r:invalid_ksu_probe:s0\",\n"
    "\t\t\t\t sizeof(\"u:r:invalid_ksu_probe:s0\") - 1,\n"
    "\t\t\t\t &tmp_sid);\n"
    "\treturn -EINVAL;\n"
)


def patch_file(path: Path) -> None:
    raw = path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    text = raw.decode("utf-8").replace("\r\n", "\n")

    if MARKER in text:
        print(f"[N45][KSUN-SUSFS] selinux_hide ignored-tail patch already applied: {path}")
        return

    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"[N45][KSUN-SUSFS] expected 1 ksu_selinux_transaction_write anchor in {path}, found {count}"
        )

    patched = text.replace(OLD_BLOCK, NEW_BLOCK, 1)
    # Remove hot-path pr_info() calls that cause ~50-100us timing spikes on KSU probes
    patched = patched.replace(
        '\tpr_info("selinux_hide: setprocattr: destroy: %s\\n", buf);\n',
        '',
    )
    patched = patched.replace(
        '\tpr_info("selinux_hide: sel_open_handle_status: served fake_page\\n");\n',
        '',
    )
    # Mutate the type field (after 2nd ':') in ksu_hide_setprocattr() so SELinux
    # follows the exact same user->role->type-lookup miss path (0 ns timing delta).
    old_setproc = '\tstr[1] = \'1\';\n'
    new_setproc = (
        '\t{\n'
        '\t\tsize_t idx, colons = 0;\n'
        '\t\tfor (idx = 0; idx + 1 < size; idx++) {\n'
        '\t\t\tif (str[idx] == \':\' && ++colons == 2) {\n'
        '\t\t\t\tstr[idx + 1] = \'1\';\n'
        '\t\t\t\tbreak;\n'
        '\t\t\t}\n'
        '\t\t}\n'
        '\t\tif (colons < 2 && size > 1)\n'
        '\t\t\tstr[1] = \'1\';\n'
        '\t}\n'
    )
    if patched.count(old_setproc) != 1:
        raise SystemExit(
            f"[N45][KSUN-SUSFS] expected 1 setprocattr str[1] anchor in {path}, found {patched.count(old_setproc)}"
        )
    patched = patched.replace(old_setproc, new_setproc, 1)
    if eol == "\r\n":
        patched = patched.replace("\n", "\r\n")
    path.write_bytes(patched.encode("utf-8"))
    print(f"[N45][KSUN-SUSFS] applied selinux_hide ignored-tail + timing fix: {path}")


def main() -> None:
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else TARGET_DEFAULT
    patch_file(target)


if __name__ == "__main__":
    main()
