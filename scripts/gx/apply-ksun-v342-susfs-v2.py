#!/usr/bin/env python3
"""Port SuSFS v2.2.0 + Linux 4.14 compatibility onto official KernelSU-Next legacy (v3.4.2, UAPI v5).

Targets KernelSU-Next/KernelSU-Next branch `legacy` @ 465490a26667ba4cf00b3be975a7e28e53978829,
which exposes KERNEL_SU_UAPI_VERSION=5 (exact match for KSUN Manager v3.4.2) while preserving
our full SuSFS v2.2.0 feature set and manual-hook ABI on Linux 4.14.
"""
from pathlib import Path
import sys


KSU_ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("KernelSU-Next")
MARKER_DONE = "/* [N45] KSUN v3.4.2 + SUSFS v2.2.0 adapter applied */"


def replace_once(path: Path, old: str, new: str, desc: str) -> None:
    text = path.read_text()
    count = text.count(old)
    if count != 1:
        raise SystemExit(
            f"[N45][KSUN-342-SUSFS] {path}: expected 1 anchor for {desc}, found {count}"
        )
    path.write_text(text.replace(old, new, 1))


def apply_linux414_compat(kdir: Path) -> None:
    # 1. Kbuild: -iquote avoids shadowing Linux kernel headers, and pin v3.4.2 version tag.
    kbuild = kdir / "Kbuild"
    replace_once(
        kbuild,
        "ccflags-y += -I$(KSU_KERNEL_DIR) -I$(KSU_KERNEL_DIR)/include\n",
        "ccflags-y += -I$(KSU_KERNEL_DIR) -iquote $(KSU_KERNEL_DIR)/include\n",
        "Kbuild -iquote include",
    )
    replace_once(
        kbuild,
        "ifdef KSU_VERSION_TAG_OVERRIDE\nKSU_VERSION_TAG := $(KSU_VERSION_TAG_OVERRIDE)\nendif\n",
        "KSU_VERSION_TAG_OVERRIDE ?= v3.4.2-legacy-susfs-v2\n"
        "ifdef KSU_VERSION_TAG_OVERRIDE\nKSU_VERSION_TAG := $(KSU_VERSION_TAG_OVERRIDE)\nendif\n",
        "Kbuild version tag override",
    )

    # 2. compat/kernel_compat.h: kvcalloc() was added in Linux 4.18.
    compat_h = kdir / "compat/kernel_compat.h"
    if "define kvcalloc(" not in compat_h.read_text():
        replace_once(
            compat_h,
            "#define kvmalloc ksu_kvmalloc\n#define kvfree ksu_kvfree\n#endif\n",
            "#define kvmalloc ksu_kvmalloc\n#define kvfree ksu_kvfree\n#endif\n\n"
            "#if LINUX_VERSION_CODE < KERNEL_VERSION(4, 18, 0)\n"
            "#ifndef kvcalloc\n"
            "#define kvcalloc(n, size, flags) kzalloc((n) * (size), flags)\n"
            "#endif\n"
            "#endif\n",
            "kernel_compat.h kvcalloc fallback",
        )

    # 3. Ensure compat/kernel_compat.h is included where kvcalloc/compat helpers are used.
    for rel, anchor, inc in [
        ("infra/symbol_resolver.c", "#include <linux/kallsyms.h>\n", '#include <linux/kallsyms.h>\n#include "compat/kernel_compat.h"\n'),
        ("manager/apk_sign.c", '#include "util.h"\n', '#include "util.h"\n#include "compat/kernel_compat.h"\n'),
        ("supercall/dispatch.c", "#include <linux/capability.h>\n", '#include <linux/capability.h>\n#include "compat/kernel_compat.h"\n#include <linux/kallsyms.h>\n'),
    ]:
        p = kdir / rel
        if '#include "compat/kernel_compat.h"' not in p.read_text():
            replace_once(p, anchor, inc, f"{rel} kernel_compat include")

    # 4. selinux/sepolicy.c: flex_array.h is needed on Linux < 5.1.
    sepolicy_c = kdir / "selinux/sepolicy.c"
    if "<linux/flex_array.h>" not in sepolicy_c.read_text():
        replace_once(
            sepolicy_c,
            "#include <linux/version.h>\n",
            "#include <linux/version.h>\n"
            "#if LINUX_VERSION_CODE < KERNEL_VERSION(5, 1, 0)\n"
            "#include <linux/flex_array.h>\n"
            "#endif\n",
            "sepolicy.c flex_array include",
        )


def apply_susfs_glue(kdir: Path) -> None:
    # 1. Kconfig: add KernelSU - SUSFS menu before final endmenu.
    kconfig = kdir / "Kconfig"
    susfs_kconfig = '''
menu "KernelSU - SUSFS"
config KSU_SUSFS
    bool "KernelSU addon - SUSFS"
    depends on KSU
    depends on THREAD_INFO_IN_TASK
    default y
    help
        Patch and Enable SUSFS to kernel with KernelSU.

config KSU_SUSFS_SUS_PATH
    bool "Enable to hide suspicious path (NOT recommended)"
    depends on KSU_SUSFS
    default y
    help
        - Allow hiding the user-defined path and all its sub-paths from various system calls.

config KSU_SUSFS_SUS_MOUNT
    bool "Enable to hide suspicious mounts"
    depends on KSU_SUSFS
    default y
    help
        - Allow hiding the user-defined mount paths from /proc/self/[mounts|mountinfo|mountstat].

config KSU_SUSFS_SUS_KSTAT
    bool "Enable to spoof suspicious kstat"
    depends on KSU_SUSFS
    default y
    help
        - Allow spoofing the kstat of user-defined file/directory.

config KSU_SUSFS_TRY_UMOUNT
    bool "Enable to use ksu's try_umount"
    depends on KSU_SUSFS
    default y
    help
        - Allow using try_umount to umount other user-defined mount paths prior to ksu's default umount paths.

config KSU_SUSFS_SPOOF_UNAME
    bool "Enable to spoof uname"
    depends on KSU_SUSFS
    default y
    help
        - Allow spoofing the string returned by uname syscall to user-defined string.

config KSU_SUSFS_ENABLE_LOG
    bool "Enable logging susfs log to kernel"
    depends on KSU_SUSFS
    default y
    help
        - Allow logging susfs log to kernel, uncheck it to completely disable all susfs log.

config KSU_SUSFS_HIDE_KSU_SUSFS_SYMBOLS
    bool "Enable to automatically hide ksu and susfs symbols from /proc/kallsyms"
    depends on KSU_SUSFS
    default y
    help
        - Automatically hide ksu and susfs symbols from '/proc/kallsyms'.

config KSU_SUSFS_SPOOF_CMDLINE_OR_BOOTCONFIG
    bool "Enable to spoof /proc/bootconfig (gki) or /proc/cmdline (non-gki)"
    depends on KSU_SUSFS
    default y
    help
        - Spoof the output of /proc/bootconfig (gki) or /proc/cmdline (non-gki) with a user-defined file.

config KSU_SUSFS_OPEN_REDIRECT
    bool "Enable to redirect a path to be opened with another path (experimental)"
    depends on KSU_SUSFS
    default y
    help
        - Allow redirecting a target path to be opened with another user-defined path.

config KSU_SUSFS_SUS_MAP
    bool "Enable to hide some mmapped real file from different proc maps interfaces"
    depends on KSU_SUSFS
    default y
    help
        - Allow hiding mmapped real file from /proc/<pid>/[maps|smaps|smaps_rollup|map_files|mem|pagemap].

config KSU_SUSFS_SUS_MEMFD
    bool "Enable to hide or spoof suspicious memfd (experimental)"
    depends on KSU_SUSFS
    default n
    help
        - Allow preventing the user-defined memfd name from being created.

endmenu
'''
    replace_once(
        kconfig,
        "endchoice\n\nendmenu\n",
        "endchoice\n" + susfs_kconfig + "\nendmenu\n",
        "Kconfig SUSFS menu",
    )

    # 2. Kbuild: report SUSFS version during build.
    kbuild = kdir / "Kbuild"
    susfs_kbuild = '''
## For susfs stuff ##
ifeq ($(shell test -e $(srctree)/fs/susfs.c; echo $$?),0)
$(eval SUSFS_VERSION=$(shell cat $(srctree)/include/linux/susfs.h | grep -E '^#define SUSFS_VERSION' | cut -d' ' -f3 | sed 's/"//g'))
$(info )
$(info -- SUSFS_VERSION: $(SUSFS_VERSION))
else
$(info -- You have not integrated susfs in your kernel yet.)
$(info -- Read: https://gitlab.com/simonpunk/susfs4ksu)
endif
'''
    replace_once(
        kbuild,
        "# Keep a new line here!! Because someone may append config",
        susfs_kbuild + "\n# Keep a new line here!! Because someone may append config",
        "Kbuild SUSFS banner",
    )

    # 3. core/init.c: include <linux/susfs.h> and call susfs_init().
    init_c = kdir / "core/init.c"
    replace_once(
        init_c,
        '#include "selinux/selinux.h"\n',
        '#ifdef CONFIG_KSU_SUSFS\n#include <linux/susfs.h>\n#endif\n#include "selinux/selinux.h"\n',
        "core/init.c susfs.h include",
    )
    replace_once(
        init_c,
        "\t\tksu_throne_tracker_init();\n\n\t\tksu_ksud_init();\n",
        "\t\tksu_throne_tracker_init();\n\n"
        "#ifdef CONFIG_KSU_SUSFS\n"
        "\t\tsusfs_init();\n"
        "#endif\n\n"
        "\t\tksu_ksud_init();\n",
        "core/init.c susfs_init() call",
    )

    # 4. feature/kernel_umount.h & .c: export ksu_kernel_umount_enabled and try_umount() for fs/susfs.c.
    umount_h = kdir / "feature/kernel_umount.h"
    replace_once(
        umount_h,
        "// Handler function to be called from setresuid hook\nint ksu_handle_umount(uid_t old_uid, uid_t new_uid);\n",
        "#if !defined(CONFIG_KSU_SUSFS) || !defined(CONFIG_KSU_SUSFS_TRY_UMOUNT)\n"
        "// Handler function to be called from setresuid hook\n"
        "int ksu_handle_umount(uid_t old_uid, uid_t new_uid);\n"
        "#endif\n",
        "kernel_umount.h SUSFS guard",
    )

    umount_c = kdir / "feature/kernel_umount.c"
    replace_once(
        umount_c,
        "static bool ksu_kernel_umount_enabled = true;\n",
        "#ifndef CONFIG_KSU_SUSFS\n"
        "static bool ksu_kernel_umount_enabled = true;\n"
        "#else\n"
        "bool ksu_kernel_umount_enabled = true;\n"
        "#endif\n",
        "kernel_umount.c export ksu_kernel_umount_enabled",
    )
    replace_once(
        umount_c,
        "static void try_umount(const char *mnt, int flags)\n",
        "#if !defined(CONFIG_KSU_SUSFS) || !defined(CONFIG_KSU_SUSFS_TRY_UMOUNT)\n"
        "static void try_umount(const char *mnt, int flags)\n"
        "#else\n"
        "void try_umount(const char *mnt, int flags)\n"
        "#endif\n",
        "kernel_umount.c export try_umount",
    )
    replace_once(
        umount_c,
        "static void umount_tw_func(struct callback_head *cb)\n",
        "#if !defined(CONFIG_KSU_SUSFS) || !defined(CONFIG_KSU_SUSFS_TRY_UMOUNT)\n"
        "static void umount_tw_func(struct callback_head *cb)\n",
        "kernel_umount.c guard umount_tw_func start",
    )
    replace_once(
        umount_c,
        "void __init ksu_kernel_umount_init(void)\n",
        "#endif /* !CONFIG_KSU_SUSFS || !CONFIG_KSU_SUSFS_TRY_UMOUNT */\n\n"
        "void __init ksu_kernel_umount_init(void)\n",
        "kernel_umount.c guard umount_tw_func end",
    )

    # 5. selinux/selinux.h & selinux.c: add susfs_*_sid helpers used by fs/susfs.c & setuid_hook.c.
    selinux_h = kdir / "selinux/selinux.h"
    replace_once(
        selinux_h,
        "extern u32 ksu_file_sid;\n\n#endif\n",
        "extern u32 ksu_file_sid;\n\n"
        "#ifdef CONFIG_KSU_SUSFS\n"
        "bool susfs_is_sid_equal(const struct cred *cred, u32 sid2);\n"
        "u32 susfs_get_sid_from_name(const char *secctx_name);\n"
        "u32 susfs_get_current_sid(void);\n"
        "void susfs_set_zygote_sid(void);\n"
        "bool susfs_is_current_zygote_domain(void);\n"
        "void susfs_set_ksu_sid(void);\n"
        "bool susfs_is_current_ksu_domain(void);\n"
        "void susfs_set_init_sid(void);\n"
        "bool susfs_is_current_init_domain(void);\n"
        "void susfs_set_priv_app_sid(void);\n"
        "#endif\n\n#endif\n",
        "selinux.h SUSFS declarations",
    )

    selinux_c = kdir / "selinux/selinux.c"
    susfs_selinux_c = '''
#ifdef CONFIG_KSU_SUSFS
#define KERNEL_INIT_DOMAIN "u:r:init:s0"
#define KERNEL_ZYGOTE_DOMAIN "u:r:zygote:s0"
#define KERNEL_PRIV_APP_DOMAIN "u:r:priv_app:s0:c512,c768"

u32 susfs_ksu_sid = 0;
u32 susfs_init_sid = 0;
u32 susfs_zygote_sid = 0;
u32 susfs_priv_app_sid = 0;

static inline void susfs_set_sid(const char *secctx_name, u32 *out_sid)
{
	int err;

	if (!secctx_name || !out_sid) {
		pr_err("secctx_name || out_sid is NULL\\n");
		return;
	}

	err = security_secctx_to_secid(secctx_name, strlen(secctx_name), out_sid);
	if (err) {
		pr_err("failed setting sid for '%s', err: %d\\n", secctx_name, err);
		return;
	}
	pr_info("sid '%u' is set for secctx_name '%s'\\n", *out_sid, secctx_name);
}

bool susfs_is_sid_equal(const struct cred *cred, u32 sid2)
{
#if LINUX_VERSION_CODE < KERNEL_VERSION(6, 18, 0)
	const struct task_security_struct *tsec = selinux_cred(cred);
#else
	const struct cred_security_struct *tsec = selinux_cred(cred);
#endif
	if (!tsec)
		return false;
	return tsec->sid == sid2;
}

u32 susfs_get_sid_from_name(const char *secctx_name)
{
	u32 out_sid = 0;
	int err;

	if (!secctx_name) {
		pr_err("secctx_name is NULL\\n");
		return 0;
	}
	err = security_secctx_to_secid(secctx_name, strlen(secctx_name), &out_sid);
	if (err) {
		pr_err("failed getting sid from secctx_name: %s, err: %d\\n", secctx_name, err);
		return 0;
	}
	return out_sid;
}

u32 susfs_get_current_sid(void)
{
	return current_sid();
}

void susfs_set_zygote_sid(void)
{
	susfs_set_sid(KERNEL_ZYGOTE_DOMAIN, &susfs_zygote_sid);
}

bool susfs_is_current_zygote_domain(void)
{
	return unlikely(current_sid() == susfs_zygote_sid);
}

void susfs_set_ksu_sid(void)
{
	susfs_set_sid(KERNEL_SU_CONTEXT, &susfs_ksu_sid);
}

bool susfs_is_current_ksu_domain(void)
{
	return unlikely(current_sid() == susfs_ksu_sid);
}

void susfs_set_init_sid(void)
{
	susfs_set_sid(KERNEL_INIT_DOMAIN, &susfs_init_sid);
}

bool susfs_is_current_init_domain(void)
{
	return unlikely(current_sid() == susfs_init_sid);
}

void susfs_set_priv_app_sid(void)
{
	susfs_set_sid(KERNEL_PRIV_APP_DOMAIN, &susfs_priv_app_sid);
}
#endif /* CONFIG_KSU_SUSFS */

'''
    replace_once(
        selinux_c,
        "void escape_to_root_for_adb_root(void)\n",
        susfs_selinux_c + "void escape_to_root_for_adb_root(void)\n",
        "selinux.c SUSFS helpers",
    )

    # 6. selinux/rules.c: initialize susfs SIDs after apply_kernelsu_rules() flushes AVC.
    rules_c = kdir / "selinux/rules.c"
    replace_once(
        rules_c,
        "out_reset_avc:\n\tsmp_mb();\n\treset_avc_cache();\n#endif\n}\n",
        "out_reset_avc:\n\tsmp_mb();\n\treset_avc_cache();\n"
        "#ifdef CONFIG_KSU_SUSFS\n"
        "\tsusfs_set_priv_app_sid();\n"
        "\tsusfs_set_init_sid();\n"
        "\tsusfs_set_ksu_sid();\n"
        "\tsusfs_set_zygote_sid();\n"
        "#endif\n"
        "#endif\n}\n",
        "rules.c susfs_set_*_sid calls",
    )

    # 7. hook/setuid_hook.c: integrate SuSFS umount + zygote-isolated handling with 2-arg setresuid.
    setuid_c = kdir / "hook/setuid_hook.c"
    susfs_setuid_c = f'''{MARKER_DONE}
#include <linux/compiler.h>
#include <linux/version.h>
#if LINUX_VERSION_CODE >= KERNEL_VERSION(4, 11, 0)
#include <linux/sched/signal.h>
#endif
#include <linux/slab.h>
#include <linux/task_work.h>
#include <linux/thread_info.h>
#include <linux/seccomp.h>
#include <linux/printk.h>
#include <linux/sched.h>
#include <linux/string.h>
#include <linux/types.h>
#include <linux/uaccess.h>
#include <linux/uidgid.h>

#include "policy/app_profile.h"
#include "policy/allowlist.h"
#include "hook/setuid_hook.h"
#include "klog.h" // IWYU pragma: keep
#include "manager/manager_identity.h"
#include "selinux/selinux.h"
#include "infra/seccomp_cache.h"
#include "supercall/supercall.h"
#include "hook/hook_manager.h"
#include "feature/kernel_umount.h"
#include "compat/kernel_compat.h"
#ifdef CONFIG_KSU_SUSFS
#include <linux/susfs_def.h>
#endif

#ifdef CONFIG_KSU_SUSFS
static inline bool is_zygote_isolated_service_uid(uid_t uid)
{{
	uid %= 100000;
	return (uid >= 99000 && uid < 100000);
}}

static inline bool is_zygote_normal_app_uid(uid_t uid)
{{
	uid %= 100000;
	return (uid >= 10000 && uid < 19999);
}}

extern u32 susfs_zygote_sid;
extern struct cred *ksu_cred;
extern struct work_struct susfs_extra_works;

struct susfs_handle_setuid_tw {{
	struct callback_head cb;
}};

static void susfs_handle_setuid_tw_func(struct callback_head *cb)
{{
	struct susfs_handle_setuid_tw *tw =
		container_of(cb, struct susfs_handle_setuid_tw, cb);
	const struct cred *saved = override_creds(ksu_cred);

	revert_creds(saved);
	kfree(tw);
}}

static void ksu_handle_extra_susfs_work(void)
{{
	struct susfs_handle_setuid_tw *tw;
	int err;

	if (work_pending(&susfs_extra_works))
		return;

	schedule_work(&susfs_extra_works);

	tw = kzalloc(sizeof(*tw), GFP_ATOMIC);
	if (!tw) {{
		pr_err("susfs: No enough memory\\n");
		return;
	}}

	tw->cb.func = susfs_handle_setuid_tw_func;

	err = task_work_add(current, &tw->cb, TWA_RESUME);
	if (err) {{
		kfree(tw);
		pr_err("susfs: Failed adding task_work 'susfs_handle_setuid_tw', err: %d\\n",
		       err);
	}}
}}

#ifdef CONFIG_KSU_SUSFS_TRY_UMOUNT
extern void susfs_try_umount(uid_t uid);
#endif
#endif /* CONFIG_KSU_SUSFS */

int ksu_handle_setresuid(uid_t old_uid, uid_t new_uid)
{{
	// we rely on the fact that zygote always call setresuid(3) with same uids

#ifdef CONFIG_KSU_SUSFS
	// We are only interested in processes spawned by zygote
	if (!susfs_is_sid_equal(current_cred(), susfs_zygote_sid))
		return 0;
#endif

#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT
	// Force umount for zygote isolated services first
	if (is_zygote_isolated_service_uid(new_uid))
		goto do_umount;
#endif

	pr_debug("handle_setresuid from %d to %d\\n", old_uid, new_uid);

	if (unlikely(is_uid_manager(new_uid))) {{
#if LINUX_VERSION_CODE >= KERNEL_VERSION(5, 10, 0)
		if (current->seccomp.mode == SECCOMP_MODE_FILTER &&
		    current->seccomp.filter) {{
			ksu_seccomp_allow_cache(current->seccomp.filter,
						__NR_reboot);
		}}
#else
		disable_seccomp();
#endif

#ifdef KSU_KPROBES_HOOK
		ksu_set_task_tracepoint_flag(current);
#endif

		pr_info("install fd for manager: %d\\n", new_uid);
		ksu_install_fd();
		return 0;
	}}

#ifdef CONFIG_KSU_SUSFS
	// Check if spawned process is a normal user app that needs umount
	if (likely(is_zygote_normal_app_uid(new_uid) &&
		   ksu_uid_should_umount(new_uid)))
		goto do_umount;
#endif

	if (ksu_is_allow_uid_for_current(new_uid)) {{
#if LINUX_VERSION_CODE >= KERNEL_VERSION(5, 10, 0)
		if (current->seccomp.mode == SECCOMP_MODE_FILTER &&
		    current->seccomp.filter) {{
			ksu_seccomp_allow_cache(current->seccomp.filter,
						__NR_reboot);
		}}
#else
		disable_seccomp();
#endif

#ifdef KSU_KPROBES_HOOK
		ksu_set_task_tracepoint_flag(current);
#endif
	}} else {{
#ifdef KSU_KPROBES_HOOK
		ksu_clear_task_tracepoint_flag_if_needed(current);
#endif
	}}

#ifndef CONFIG_KSU_SUSFS
	ksu_handle_umount(old_uid, new_uid);
#endif
	return 0;

#ifdef CONFIG_KSU_SUSFS
do_umount:
#ifndef CONFIG_KSU_SUSFS_TRY_UMOUNT
	ksu_handle_umount(old_uid, new_uid);
#else
	susfs_try_umount(new_uid);
#endif
	ksu_handle_extra_susfs_work();
	susfs_set_current_proc_umounted();
	return 0;
#endif
}}

void __init ksu_setuid_hook_init(void)
{{
	ksu_kernel_umount_init();
}}

void __exit ksu_setuid_hook_exit(void)
{{
	pr_info("ksu_core_exit\\n");
	ksu_kernel_umount_exit();
}}
'''
    if "int ksu_handle_setresuid(uid_t old_uid, uid_t new_uid)" not in setuid_c.read_text():
        raise SystemExit("[N45][KSUN-342-SUSFS] unexpected setuid_hook.c signature")
    setuid_c.write_text(susfs_setuid_c)

    # 8. supercall/dispatch.c: include <linux/susfs_def.h> & KSU_MARK_* SUSFS hooks.
    dispatch_c = kdir / "supercall/dispatch.c"
    replace_once(
        dispatch_c,
        '#include "supercall/supercall.h"\n',
        '#include "supercall/supercall.h"\n'
        "#ifdef CONFIG_KSU_SUSFS\n"
        "#include <linux/susfs_def.h>\n"
        "#endif\n",
        "dispatch.c susfs_def.h include",
    )
    replace_once(
        dispatch_c,
        "\tcase KSU_MARK_GET: {\n"
        "\t\t// Get task mark status\n"
        "\t\tret = ksu_get_task_mark(cmd.pid);\n"
        "\t\tif (ret < 0) {\n"
        '\t\t\tpr_err("manage_mark: get failed for pid %d: %d\\n", cmd.pid, ret);\n'
        "\t\t\treturn ret;\n"
        "\t\t}\n"
        "\t\tcmd.result = (u32)ret;\n"
        "\t\tbreak;\n"
        "\t}\n",
        "\tcase KSU_MARK_GET: {\n"
        "#ifndef CONFIG_KSU_SUSFS\n"
        "\t\t// Get task mark status\n"
        "\t\tret = ksu_get_task_mark(cmd.pid);\n"
        "\t\tif (ret < 0) {\n"
        '\t\t\tpr_err("manage_mark: get failed for pid %d: %d\\n", cmd.pid, ret);\n'
        "\t\t\treturn ret;\n"
        "\t\t}\n"
        "\t\tcmd.result = (u32)ret;\n"
        "#else\n"
        "\t\tret = susfs_is_current_proc_umounted() ? 0 : 1;\n"
        "\t\tcmd.result = (u32)ret;\n"
        "#endif\n"
        "\t\tbreak;\n"
        "\t}\n",
        "dispatch.c KSU_MARK_GET SUSFS",
    )

    # 9. supercall/supercall.c: wire CMD_SUSFS_* supercall dispatcher into ksu_handle_sys_reboot.
    supercall_c = kdir / "supercall/supercall.c"
    replace_once(
        supercall_c,
        "#include <linux/utsname.h> // utsname() and uts_sem\n",
        "#include <linux/utsname.h> // utsname() and uts_sem\n"
        "#ifdef CONFIG_KSU_SUSFS\n"
        "#include <linux/namei.h>\n"
        "#include <linux/susfs.h>\n"
        '#include "objsec.h"\n'
        "#endif\n",
        "supercall.c susfs includes",
    )
    susfs_dispatch = '''#ifdef CONFIG_KSU_SUSFS
	// If magic2 is susfs and current process is root
	if (magic2 == SUSFS_MAGIC && current_uid().val == 0) {
#ifdef CONFIG_KSU_SUSFS_SUS_PATH
		if (cmd == CMD_SUSFS_ADD_SUS_PATH) {
			susfs_add_sus_path(arg);
			return 0;
		}
		if (cmd == CMD_SUSFS_ADD_SUS_PATH_LOOP) {
			susfs_add_sus_path_loop(arg);
			return 0;
		}
#endif
#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT
		if (cmd == CMD_SUSFS_HIDE_SUS_MNTS_FOR_NON_SU_PROCS) {
			susfs_set_hide_sus_mnts_for_non_su_procs(arg);
			return 0;
		}
#endif
#ifdef CONFIG_KSU_SUSFS_SUS_KSTAT
		if (cmd == CMD_SUSFS_ADD_SUS_KSTAT) {
			susfs_add_sus_kstat(arg);
			return 0;
		}
		if (cmd == CMD_SUSFS_UPDATE_SUS_KSTAT) {
			susfs_update_sus_kstat(arg);
			return 0;
		}
		if (cmd == CMD_SUSFS_ADD_SUS_KSTAT_STATICALLY) {
			susfs_add_sus_kstat(arg);
			return 0;
		}
#endif
#ifdef CONFIG_KSU_SUSFS_TRY_UMOUNT
		if (cmd == CMD_SUSFS_ADD_TRY_UMOUNT) {
			susfs_add_try_umount(arg);
			return 0;
		}
#endif
#ifdef CONFIG_KSU_SUSFS_SPOOF_UNAME
		if (cmd == CMD_SUSFS_SET_UNAME) {
			susfs_set_uname(arg);
			return 0;
		}
#endif
#ifdef CONFIG_KSU_SUSFS_ENABLE_LOG
		if (cmd == CMD_SUSFS_ENABLE_LOG) {
			susfs_enable_log(arg);
			return 0;
		}
#endif
#ifdef CONFIG_KSU_SUSFS_SPOOF_CMDLINE_OR_BOOTCONFIG
		if (cmd == CMD_SUSFS_SET_CMDLINE_OR_BOOTCONFIG) {
			susfs_set_cmdline_or_bootconfig(arg);
			return 0;
		}
#endif
#ifdef CONFIG_KSU_SUSFS_OPEN_REDIRECT
		if (cmd == CMD_SUSFS_ADD_OPEN_REDIRECT) {
			susfs_add_open_redirect(arg);
			return 0;
		}
#endif
#ifdef CONFIG_KSU_SUSFS_SUS_MAP
		if (cmd == CMD_SUSFS_ADD_SUS_MAP) {
			susfs_add_sus_map(arg);
			return 0;
		}
#endif
#ifdef CONFIG_KSU_SUSFS_SUS_MEMFD
		if (cmd == CMD_SUSFS_ADD_SUS_MEMFD) {
			return susfs_add_sus_memfd(arg);
		}
#endif
		if (cmd == CMD_SUSFS_ENABLE_AVC_LOG_SPOOFING) {
			susfs_set_avc_log_spoofing(arg);
			return 0;
		}
		if (cmd == CMD_SUSFS_SHOW_ENABLED_FEATURES) {
			susfs_get_enabled_features(arg);
			return 0;
		}
		if (cmd == CMD_SUSFS_SHOW_VARIANT) {
			susfs_show_variant(arg);
			return 0;
		}
		if (cmd == CMD_SUSFS_SHOW_VERSION) {
			susfs_show_version(arg);
			return 0;
		}
		return 0;
	}
#endif /* CONFIG_KSU_SUSFS */

	// Check if this is a request to install KSU fd'''
    replace_once(
        supercall_c,
        "\t// Check if this is a request to install KSU fd",
        susfs_dispatch,
        "supercall.c SUSFS_MAGIC dispatcher",
    )


def main() -> None:
    kdir = KSU_ROOT / "kernel"
    if not kdir.is_dir():
        raise SystemExit(f"[N45][KSUN-342-SUSFS] missing kernel dir: {kdir}")

    setuid_c = kdir / "hook/setuid_hook.c"
    if MARKER_DONE in setuid_c.read_text():
        print(f"[N45][KSUN-342-SUSFS] already applied to {KSU_ROOT}")
        return

    uapi_h = KSU_ROOT / "uapi/supercall.h"
    if "#define KERNEL_SU_UAPI_VERSION 5" not in uapi_h.read_text():
        raise SystemExit(f"[N45][KSUN-342-SUSFS] expected KERNEL_SU_UAPI_VERSION 5 in {uapi_h}")

    apply_linux414_compat(kdir)
    apply_susfs_glue(kdir)
    print(f"[N45][KSUN-342-SUSFS] applied Linux 4.14 compat + SUSFS v2.2.0 glue to {KSU_ROOT} (UAPI v5)")


if __name__ == "__main__":
    main()
