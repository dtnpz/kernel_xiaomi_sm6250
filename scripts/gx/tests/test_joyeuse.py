import gzip
import itertools
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipfile


ROOT = Path(__file__).resolve().parents[3]
QCOM = ROOT / 'arch/arm64/boot/dts/qcom'


def run(*args, **kwargs):
    result = subprocess.run(args, capture_output=True, **kwargs)
    if result.returncode:
        raise AssertionError(f'{args[0]} exited {result.returncode}\n{result.stderr.decode()}')
    return result.stdout


class JoyeuseRegressionTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix='gx-test-')
        self.addCleanup(directory.cleanup)
        self.work = Path(directory.name)

    def compile_and_run(self, source, *args):
        executable = self.work / 'check'
        run('cc', '-std=c11', '-Wall', '-Wextra', '-Werror', '-iquote', ROOT / 'include/uapi',
            '-x', 'c', '-o', executable, '-', input=source.encode())
        run(executable, *args)

    def test_fpc_selection_ignores_bootloader_hints(self):
        source = (ROOT / 'init/main.c').read_text()
        start = 'pr_notice("Kernel command line: %s\\n", boot_command_line);'
        selection = source.split(start, 1)[1].split('/* parameters may set', 1)[0]
        hints = ['androidboot.fpsensor=' + value for value in ('', 'fpc', 'gdx', 'goodix', 'unknown')]
        cmdlines = (' '.join(parts) for length in range(3)
                    for parts in itertools.product(hints, repeat=length))
        self.compile_and_run('''
            #include <assert.h>
            #include <string.h>
            #define printk(...) ((void)0)
            static int fpsensor;
            static void boot(const char *command_line) {
                char *p = 0;
                (void)command_line;
        ''' + selection + '''
            }
            int main(int argc, char **argv) {
                for (int i = 1; i < argc; ++i) {
                    fpsensor = 1;
                    boot(argv[i]);
                    assert(fpsensor == 1);
                }
            }
        ''', *cmdlines)

    def test_fpc_cmdline_rewrite_replaces_gdx_and_goodix(self):
        source = (ROOT / 'init/main.c').read_text()
        start = source.index('static void __init gx_fix_fpsensor_cmdline(char *cmd)')
        end = source.index('\n}\n', start) + 3
        func = source[start:end].replace('__init ', '')
        self.compile_and_run('''
            #include <assert.h>
            #include <string.h>
        ''' + func + '''
            int main(void) {
                char a[128] = "foo androidboot.fpsensor=gdx androidboot.lcmtype=tianma";
                gx_fix_fpsensor_cmdline(a);
                assert(strcmp(a, "foo androidboot.fpsensor=fpc androidboot.lcmtype=tianma") == 0);

                char b[128] = "androidboot.fpsensor=goodix bar=1";
                gx_fix_fpsensor_cmdline(b);
                assert(strcmp(b, "androidboot.fpsensor=fpc    bar=1") == 0);

                char c[128] = "androidboot.fpsensor=fpc bar=1";
                gx_fix_fpsensor_cmdline(c);
                assert(strcmp(c, "androidboot.fpsensor=fpc bar=1") == 0);

                gx_fix_fpsensor_cmdline(NULL);
                return 0;
            }
        ''')

    def test_selinux_hide_mutate_token_type(self):
        source = (ROOT / 'scripts/gx/patch-selinux-hide-tail.py').read_text()
        start = source.index('static void ksu_mutate_token_type(')
        end = source.index('\n}}"""', start)
        func = source[start:end].replace('{{', '{').replace('}}', '}').replace('\\\\', '\\') + '\n}\n'
        self.compile_and_run('''
            #include <assert.h>
            #include <stdbool.h>
            #include <string.h>
        ''' + func + '''
            int main(void) {
                char ksu[64] = "u:r:ksu:s0";
                size_t len = strlen(ksu);
                ksu_mutate_token_type(ksu, false);
                assert(strcmp(ksu, "u:r:ksu:s0") == 0);
                ksu_mutate_token_type(ksu, true);
                assert(strlen(ksu) == len);
                assert(strcmp(ksu, "u:r:qqu:s0") == 0);

                char kfile[64] = "u:object_r:ksu_file:s0 u:r:app_zygote:s0 2";
                ksu_mutate_token_type(kfile, true);
                assert(strcmp(kfile, "u:object_r:qqu_file:s0 u:r:app_zygote:s0 2") == 0);

                char qtype[64] = "u:r:qqq:s0";
                ksu_mutate_token_type(qtype, true);
                assert(strcmp(qtype, "u:r:zzq:s0") == 0);
                return 0;
            }
        ''')

    def test_bpf_load_attach_types_match_android_abi(self):
        source = (ROOT / 'kernel/bpf/syscall.c').read_text()
        start = source.index('static int\nbpf_prog_load_check_attach_type')
        end = source.index('\n}', start)
        check = source[start:end + 2]
        self.compile_and_run('''
            #include <assert.h>
            #include <errno.h>
            #include <limits.h>
            #include "linux/bpf.h"
            _Static_assert(BPF_PROG_TYPE_CGROUP_SOCK_ADDR == 18, "sock addr ABI");
            _Static_assert(BPF_PROG_TYPE_CGROUP_SOCKOPT == 25, "sock opt ABI");
            _Static_assert(BPF_CGROUP_UDP4_SENDMSG == 14 && BPF_CGROUP_UDP6_SENDMSG == 15,
                           "sendmsg ABI");
            _Static_assert(BPF_CGROUP_UDP4_RECVMSG == 19 && BPF_CGROUP_UDP6_RECVMSG == 20,
                           "recvmsg ABI");
            _Static_assert(BPF_CGROUP_GETSOCKOPT == 21 && BPF_CGROUP_SETSOCKOPT == 22,
                           "sockopt attach ABI");
        ''' + check + '''
            int main(void) {
                for (int t = -1; t <= MAX_BPF_ATTACH_TYPE; ++t) {
                    const int addr = (t >= 8 && t <= 11) || t == 14 || t == 15 || t == 19 || t == 20;
                    const int opt = t == 21 || t == 22;
                    assert(bpf_prog_load_check_attach_type(18, t) == (addr ? 0 : -EINVAL));
                    assert(bpf_prog_load_check_attach_type(25, t) == (opt ? 0 : -EINVAL));
                }
                assert(bpf_prog_load_check_attach_type(18, INT_MAX) == -EINVAL);
                assert(bpf_prog_load_check_attach_type(25, INT_MAX) == -EINVAL);
            }
        ''')

    def test_generated_ram_configuration(self):
        run('make', '-s', f'O={self.work}', 'ARCH=arm64', 'vendor/miatoll-perf_defconfig', cwd=ROOT)
        config = (self.work / '.config').read_text().splitlines()
        for option in ('PSI', 'MEMCG', 'MEMCG_SWAP', 'ZRAM_DEDUP'):
            self.assertIn('CONFIG_' + option + '=y', config)
        self.assertNotIn('CONFIG_ANDROID_SIMPLE_LMK=y', config)

    def test_miatoll_overlays_omit_false_esd_interrupt(self):
        panels = ('dsi_nt36675_tianma_video', 'dsi_ft8756_huaxing_video')
        for device in ('joyeuse', 'curtana', 'excalibur', 'gram'):
            with self.subTest(device=device):
                overlay = self.work / f'{device}.dtbo'
                source = run('cc', '-E', '-nostdinc', '-undef', '-D__DTS__', '-x',
                             'assembler-with-cpp', '-I', ROOT / 'include',
                             QCOM / f'{device}-atoll-ab-idp-overlay.dts')
                run('dtc', '-q', '-@', '-I', 'dts', '-O', 'dtb', '-o', overlay, input=source)
                for panel in panels:
                    path = run('fdtget', overlay, '/__symbols__', panel).decode().strip()
                    props = run('fdtget', '-p', overlay, path).decode().splitlines()
                    self.assertNotIn('qcom,esd-err-int-gpio', props, (device, panel))

    def test_installer_accepts_supported_android_major_versions(self):
        installer = (ROOT / 'AnyKernel3/META-INF/com/google/android/update-binary').read_text()
        version_check = 'int2ver() {' + installer.split('int2ver() {', 1)[1].split('do_levelcheck() {', 1)[0]
        harness = '''
            file_getprop() {
                case "$2" in
                  supported.versions) sed -n 's/^supported.versions=//p' "$1" ;;
                  ro.build.version.release) printf '%s\\n' "$VERSION" ;;
                esac
            }
            host_applets() { "$@"; }
            BB=host_applets
            ui_print() { :; }
            abort() { exit 42; }
        ''' + version_check + '\n do_versioncheck\n'
        for major, minor in itertools.product(range(9, 20), ('', '.0', '.0.0')):
            with self.subTest(major=major, minor=minor):
                result = subprocess.run(['bash', '-c', harness], capture_output=True,
                                        cwd=ROOT / 'AnyKernel3',
                                        env={**os.environ, 'VERSION': f'{major}{minor}'})
                self.assertEqual(result.returncode, 0 if 11 <= major <= 17 else 42, result.stderr)

    def test_packaging_replaces_stale_zip_and_preserves_payload_bytes(self):
        script = (ROOT / 'scripts/gx/build-n45.sh').read_text()
        start = 'if [[ "$GX_ZIP" != *"4.14.357"* ]]; then'
        package = start + script.split(start, 1)[1]
        assets = {'Image.gz': gzip.compress(b'kernel' * 64), 'dtb': b'dtb', 'dtbo.img': b'dtbo'}
        for name, data in assets.items():
            (self.work / name).write_bytes(data)
        for directory in ('artifacts', 'AnyKernel3/tools', 'AnyKernel3/META-INF/com/google/android'):
            (self.work / directory).mkdir(parents=True)
        installer_entries = ('anykernel.sh', 'tools/ak3-core.sh', 'tools/busybox', 'tools/magiskboot',
                             'META-INF/com/google/android/update-binary',
                             'META-INF/com/google/android/updater-script')
        for name in installer_entries:
            (self.work / 'AnyKernel3' / name).write_bytes(name.encode())
        name = 'fixture-4.14.357.zip'
        path = self.work / 'artifacts' / name
        with zipfile.ZipFile(path, 'w') as stale:
            stale.writestr('obsolete', b'stale payload')
        env = {**os.environ, 'GX_ZIP': name, 'ARTIFACT_DIR': str(path.parent),
               'IMAGE': 'Image.gz', 'DTB': 'dtb', 'DTBO': 'dtbo.img'}

        run('bash', '-ec', package, cwd=self.work, env=env)
        with zipfile.ZipFile(path) as archive:
            self.assertIsNone(archive.testzip())
            self.assertNotIn('obsolete', archive.namelist())
            self.assertEqual(archive.getinfo('Image.gz').compress_type, zipfile.ZIP_STORED)
            for member, expected in assets.items():
                self.assertEqual(archive.read(member), expected)
        for tool, suffix in (('sha256sum', '.sha256'), ('md5sum', '.md5')):
            run(tool, '-c', str(path) + suffix, cwd=self.work)
        published = {item: item.read_bytes() for item in path.parent.glob(name + '*')}
        for member in installer_entries:
            entry = self.work / 'AnyKernel3' / member
            for empty in (False, True):
                with self.subTest(member=member, empty=empty):
                    if empty:
                        entry.write_bytes(b'')
                    else:
                        entry.unlink()
                    result = subprocess.run(['bash', '-ec', package], capture_output=True,
                                            cwd=self.work, env=env)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(member.encode(), result.stderr)
                    for item, expected in published.items():
                        self.assertEqual(item.read_bytes(), expected)
                    entry.write_bytes(member.encode())

    def test_selinux_hide_dirty_access_deny_mask_is_surgical(self):
        script = (ROOT / 'scripts/gx/patch-selinux-hide-tail.py').read_text()
        body = script.split('NEW_DIRTY_LOGIC = """', 1)[1].split('"""', 1)[0]
        body = body.replace("\\\\0", "\\0")
        harness = f'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

typedef uint16_t u16;
typedef uint32_t u32;
#define ARRAY_SIZE(a) (sizeof(a) / sizeof((a)[0]))
#define SIMPLE_TRANSACTION_LIMIT 4095
#define KSU_HAS_SELINUX_STATE 1
#define scnprintf snprintf

struct simple_transaction_argresp {{
    size_t size;
    char data[256];
}};
struct policydb {{ int dummy; }};
struct selinux_ss {{ int policy_rwlock; struct policydb policydb; }};
struct selinux_state {{ bool initialized; struct selinux_ss *ss; }};
static struct selinux_ss mock_ss = {{ 0, {{ 0 }} }};
static struct selinux_state selinux_state = {{ true, &mock_ss }};
static void read_lock(int *l) {{ (void)l; }}
static void read_unlock(int *l) {{ (void)l; }}
static u16 string_to_security_class(struct policydb *p, const char *name) {{
    (void)p;
    if (!strcmp(name, "process")) return 2;
    if (!strcmp(name, "file")) return 6;
    if (!strcmp(name, "filesystem")) return 3;
    if (!strcmp(name, "fifo_file")) return 13;
    return 0;
}}
static u32 string_to_av_perm(struct policydb *p, u16 cls, const char *name) {{
    (void)p;
    if (cls == 2 && !strcmp(name, "execmem")) return 1U << 25;
    if (cls == 6 && !strcmp(name, "execute")) return 1U << 14;
    if (cls == 6 && !strcmp(name, "execute_no_trans")) return 1U << 25;
    if (cls == 6 && !strcmp(name, "execmod")) return 1U << 22;
    if (cls == 3 && !strcmp(name, "associate")) return 1U << 7;
    if (cls == 13 && !strcmp(name, "open")) return 1U << 17;
    return 0;
}}

{body}

int main(void) {{
    struct simple_transaction_argresp ar;
    u32 mask;

    /* 1. system_server -> system_server process: clear ONLY execmem (bit 25) */
    mask = ksu_dirty_access_deny_mask("u:r:system_server:s0", "u:r:system_server:s0", 2);
    assert(mask == (1U << 25));
    strcpy(ar.data, "2257ffd ffffffff 0 ffffffff 6 0");
    ksu_fix_access_response(&ar, mask);
    assert(!strcmp(ar.data, "257ffd ffffffff 0 ffffffff 1 0"));

    /* 2. system_server -> apk_data_file file: clear ONLY execute + execute_no_trans */
    mask = ksu_dirty_access_deny_mask("u:r:system_server:s0", "u:object_r:apk_data_file:s0", 6);
    assert(mask == ((1U << 14) | (1U << 25)));
    strcpy(ar.data, "1147fff ffffffff 0 ffffffff 6 0");
    ksu_fix_access_response(&ar, mask);
    assert(!strcmp(ar.data, "1143fff ffffffff 0 ffffffff 1 0"));

    /* 3. kernel -> adb_data_file: full deny across classes */
    mask = ksu_dirty_access_deny_mask("u:r:kernel:s0", "u:object_r:adb_data_file:s0", 6);
    assert(mask == 0xffffffffU);
    strcpy(ar.data, "ffffffff ffffffff 0 ffffffff 6 0");
    ksu_fix_access_response(&ar, mask);
    assert(!strcmp(ar.data, "0 ffffffff 0 ffffffff 1 0"));

    /* 4. Wrong class on system_server -> system_server must NOT clear bits */
    mask = ksu_dirty_access_deny_mask("u:r:system_server:s0", "u:r:system_server:s0", 6);
    assert(mask == 0);

    /* 5. Legitimate stock control query stays untouched (only seqno -> 1) */
    mask = ksu_dirty_access_deny_mask("u:r:app_zygote:s0", "u:r:app_zygote:s0", 2);
    assert(mask == 0);
    strcpy(ar.data, "12345 ffffffff 0 ffffffff 6 0");
    ksu_fix_access_response(&ar, mask);
    assert(!strcmp(ar.data, "12345 ffffffff 0 ffffffff 1 0"));

    return 0;
}}
'''
        src = self.work / 'dirty_mask.c'
        exe = self.work / 'dirty_mask'
        src.write_text(harness)
        run('cc', '-Wall', '-Wextra', '-Werror', str(src), '-o', str(exe))
        run(str(exe))


if __name__ == '__main__':
    unittest.main()
