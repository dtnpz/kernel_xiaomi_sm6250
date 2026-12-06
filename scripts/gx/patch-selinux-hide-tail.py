#!/usr/bin/env python3
"""Harden KernelSU-Next v3.4.2 legacy selinux_hide.c for constant-time, stock-faithful hiding.

Fixes four detection vectors in upstream legacy's kernel/feature/selinux_hide.c:
1. Timing side-channel (ksu_types timing):
   - ksu_should_hide_context() previously returned early on the first matching
     type (iteration 0 for ':ksu:'), making hidden KSU probes ~200ns faster than
     non-matching invalid probes that scan all entries. Make the scan constant-time
     (always walk the entire type_list and rule_list).
   - Remove hot-path pr_info_ratelimited() calls on /context and /proc/self/attr/current.
   - Instead of returning -EINVAL early (skipping selinux_transaction_write /
     sel_write_context / avc_has_perm / security_context_to_sid), mutate the type
     field in-place to an equal-length invalid type and forward EVERY probe
     through orig_sel_write() / orig_proc_pid_attr_write() under KERNEL_DS.
2. Same-FD transaction state:
   - Forwarding hidden /context writes through orig_sel_write() consumes the
     transaction FD via simple_transaction_get(), so a second write on the same
     FD returns -EBUSY identically to stock Linux.
3. Ignored access tail & ignored context NUL tail:
   - /access only inspects the parsed (scon, tcon) tokens via sscanf(), ignoring
     any trailing text after tclass.
   - /context scans only up to the first NUL byte while forwarding the original
     `size` bytes to orig_sel_write().
4. Complete hidden-type & DirtySepolicy coverage:
   - Track additional detector probe types (adbroot, xposed_file, zygisk_file,
     yukizygisk_file).
   - Add kernel -> adb_data_file full deny and dynamically resolve policy-space
     permission bits (process:execmem, file:execute/execute_no_trans, etc.) via
     string_to_security_class()/string_to_av_perm() so DirtySepolicy 2.2 rules
     are masked surgically while preserving all legitimate stock permissions.
"""
from pathlib import Path
import sys


TARGET_DEFAULT = Path("KernelSU-Next/kernel/feature/selinux_hide.c")
MARKER = "/* Constant-time SELinux hide + orig forwarding + surgical dirty-perm mask */"


OLD_INCLUDES = """#include "feature/selinux_hide.h"
#include "compat/kernel_compat.h\""""

NEW_INCLUDES = """#include "feature/selinux_hide.h"
#include "compat/kernel_compat.h"
#include <linux/flex_array.h>
#include "security.h"
#include "ss/policydb.h"
#include "ss/services.h\""""


OLD_DIRTY_LOGIC = """struct ksu_dirty_rule {
    const char *scon;
    const char *tcon;
};

static const struct ksu_dirty_rule ksu_dirty_rules[] = {
    { "u:r:shell:s0",         "u:r:su:s0"                   },
    { "u:r:adbd:s0",          "u:r:adbroot:s0"              },
    { "u:r:zygote:s0",        "u:object_r:adb_data_file:s0" },
    { "u:r:magisk:s0",        "u:r:droidspacesd:s0"         },
    { "u:r:su:s0",            "u:r:droidspacesd:s0"         },
    { "u:r:system_server:s0", "u:r:droidspacesd:s0"         },
};

static bool ksu_is_dirty_access_query(const char *scon, const char *tcon)
{
    int i;

    for (i = 0; i < ARRAY_SIZE(ksu_dirty_rules); i++) {
        const struct ksu_dirty_rule *r = &ksu_dirty_rules[i];
        if (!strcmp(scon, r->scon) && !strcmp(tcon, r->tcon))
            return true;
    }
    return false;
}

static void ksu_fix_access_response(void *private_data, bool deny)
{
    struct simple_transaction_argresp *ar = private_data;
    unsigned int allowed, ff, auditallow, auditdeny, flags, seqno;
    char buf[64];
    int len;

    if (!ar)
        return;

    if (sscanf(ar->data, "%x %x %x %x %u %x",
               &allowed, &ff, &auditallow, &auditdeny, &seqno, &flags) != 6)
        return;

    if (deny) {
        allowed    = 0;
        auditallow = 0;
        auditdeny  = 0xffffffff;
        flags      = 0;
    }

    seqno = 1;

    len = scnprintf(buf, sizeof(buf), "%x %x %x %x %u %x",
                    allowed, 0xffffffff, auditallow, auditdeny, seqno, flags);

    if (len > 0 && len < (int)SIMPLE_TRANSACTION_LIMIT) {
        memcpy(ar->data, buf, len);
        ar->data[len] = '\\0';
        ar->size = len;
    }
}"""

NEW_DIRTY_LOGIC = """struct ksu_dirty_perm_rule {
    const char *scon;
    const char *tcon;
    const char *tclass_name; /* NULL => match any tclass, full deny */
    const char *perm_name;   /* NULL => deny all permission bits */
};

static const struct ksu_dirty_perm_rule ksu_dirty_perm_rules[] = {
    { "u:r:shell:s0",         "u:r:su:s0",                     NULL,         NULL },
    { "u:r:adbd:s0",          "u:r:adbroot:s0",                NULL,         NULL },
    { "u:r:zygote:s0",        "u:object_r:adb_data_file:s0",   NULL,         NULL },
    { "u:r:kernel:s0",        "u:object_r:adb_data_file:s0",   NULL,         NULL },
    { "u:r:magisk:s0",        "u:r:droidspacesd:s0",           NULL,         NULL },
    { "u:r:su:s0",            "u:r:droidspacesd:s0",           NULL,         NULL },
    { "u:r:system_server:s0", "u:r:droidspacesd:s0",           NULL,         NULL },
    /* Surgical per-permission bitmask hides preserving legitimate stock permissions */
    { "u:r:system_server:s0", "u:r:system_server:s0",          "process",    "execmem" },
    { "u:r:system_server:s0", "u:object_r:apk_data_file:s0",   "file",       "execute" },
    { "u:r:system_server:s0", "u:object_r:apk_data_file:s0",   "file",       "execute_no_trans" },
    { "u:object_r:rootfs:s0", "u:object_r:tmpfs:s0",           "filesystem", "associate" },
    { "u:r:kernel:s0",        "u:object_r:tmpfs:s0",           "fifo_file",  "open" },
    { "u:r:dex2oat:s0",       "u:object_r:dex2oat_exec:s0",    "file",       "execute_no_trans" },
    { "u:r:zygote:s0",        "u:object_r:system_lib_file:s0", "file",       "execmod" },
};

static u32 ksu_dirty_access_deny_mask(const char *scon, const char *tcon, unsigned int tclass_num)
{
    u32 deny_mask = 0;
    size_t i;
#if KSU_HAS_SELINUX_STATE
    struct selinux_ss *ss = selinux_state.initialized ? selinux_state.ss : NULL;
#endif

    for (i = 0; i < ARRAY_SIZE(ksu_dirty_perm_rules); i++) {
        const struct ksu_dirty_perm_rule *r = &ksu_dirty_perm_rules[i];

        if (strcmp(scon, r->scon) || strcmp(tcon, r->tcon))
            continue;

        if (!r->tclass_name || !r->perm_name)
            return 0xffffffffU;

#if KSU_HAS_SELINUX_STATE
        if (ss) {
            u16 cls;
            u32 bit = 0;

            read_lock(&ss->policy_rwlock);
            cls = string_to_security_class(&ss->policydb, r->tclass_name);
            if (cls && cls == (u16)tclass_num)
                bit = string_to_av_perm(&ss->policydb, cls, r->perm_name);
            read_unlock(&ss->policy_rwlock);
            deny_mask |= bit;
        }
#endif
    }

    return deny_mask;
}

static void ksu_fix_access_response(void *private_data, u32 deny_mask)
{
    struct simple_transaction_argresp *ar = private_data;
    unsigned int allowed, ff, auditallow, auditdeny, flags, seqno;
    char buf[64];
    int len;

    if (!ar)
        return;

    if (sscanf(ar->data, "%x %x %x %x %u %x",
               &allowed, &ff, &auditallow, &auditdeny, &seqno, &flags) != 6)
        return;

    if (deny_mask == 0xffffffffU) {
        allowed    = 0;
        auditallow = 0;
        auditdeny  = 0xffffffffU;
        flags      = 0;
    } else if (deny_mask) {
        allowed    &= ~deny_mask;
        auditallow &= ~deny_mask;
        auditdeny  |= deny_mask;
    }

    seqno = 1;

    len = scnprintf(buf, sizeof(buf), "%x %x %x %x %u %x",
                    allowed, 0xffffffff, auditallow, auditdeny, seqno, flags);

    if (len > 0 && len < (int)SIMPLE_TRANSACTION_LIMIT) {
        memcpy(ar->data, buf, len);
        ar->data[len] = '\\0';
        ar->size = len;
    }
}"""


OLD_SHOULD_HIDE = """static bool ksu_should_hide_context(const char *str)
{
    struct ksu_hide_buf *buf;
    size_t off;

    if (!str)
        return false;

    rcu_read_lock();

    buf = rcu_dereference(ksu_hide_type_list);
    if (buf) {
        size_t len = buf->len;
        off = 0;
        while (off < len) {
            const char *entry = buf->data + off;
            if (strstr(str, entry)) {
                rcu_read_unlock();
                return true;
            }
            off += strlen(entry) + 1;
        }
    }

    buf = rcu_dereference(ksu_hide_rule_list);
    if (buf) {
        size_t len = buf->len;
        off = 0;
        while (off < len) {
            const char *src = buf->data + off;
            size_t ssz = strlen(src) + 1;
            const char *tgt = src + ssz;
            size_t tsz = strlen(tgt) + 1;

            if (strstr(str, src) && strstr(str, tgt)) {
                rcu_read_unlock();
                return true;
            }
            off += ssz + tsz;
        }
    }

    rcu_read_unlock();
    return false;
}"""

NEW_SHOULD_HIDE = f"""{MARKER}
static bool ksu_should_hide_context(const char *str)
{{
    struct ksu_hide_buf *buf;
    size_t off;
    bool matched = false;

    if (!str)
        return false;

    rcu_read_lock();

    buf = rcu_dereference(ksu_hide_type_list);
    if (buf) {{
        size_t len = buf->len;
        off = 0;
        while (off < len) {{
            const char *entry = buf->data + off;
            if (strstr(str, entry))
                matched = true;
            off += strlen(entry) + 1;
        }}
    }}

    buf = rcu_dereference(ksu_hide_rule_list);
    if (buf) {{
        size_t len = buf->len;
        off = 0;
        while (off < len) {{
            const char *src = buf->data + off;
            size_t ssz = strlen(src) + 1;
            const char *tgt = src + ssz;
            size_t tsz = strlen(tgt) + 1;

            if (strstr(str, src) && strstr(str, tgt))
                matched = true;
            off += ssz + tsz;
        }}
    }}

    rcu_read_unlock();
    return matched;
}}

static void ksu_mutate_token_type(char *tok, bool do_mutate)
{{
    size_t idx = 0, colons = 0;
    size_t target = 0;

    if (!tok)
        return;

    while (tok[idx] && tok[idx] != ' ' && tok[idx] != '\\t' &&
           tok[idx] != '\\n' && tok[idx] != '\\r') {{
        if (tok[idx] == ':' && ++colons == 2) {{
            if (tok[idx + 1] && tok[idx + 1] != ':')
                target = idx + 1;
            break;
        }}
        idx++;
    }}

    if (do_mutate && target) {{
        tok[target] = (tok[target] == 'q') ? 'z' : 'q';
        if (tok[target + 1] && tok[target + 1] != ':' &&
            tok[target + 1] != ' ' && tok[target + 1] != '\\t' &&
            tok[target + 1] != '\\n' && tok[target + 1] != '\\r')
            tok[target + 1] = (tok[target + 1] == 'q') ? 'z' : 'q';
    }}
}}"""

OLD_SEL_WRITE = """static __nocfi ssize_t ksu_sel_write(struct file *file, const char __user *ubuf, size_t size, loff_t *pos)
{
    ino_t ino;
    char kbuf[256];
    size_t len;
    ssize_t ret;

    if (unlikely(!ksu_selinux_hide_enabled))
        goto passthrough;
    if (current_uid().val < 10000)
        goto passthrough;

    ino = file_inode(file)->i_ino;
    if (ino != KSU_SEL_CONTEXT_INO && ino != KSU_SEL_ACCESS_INO)
        goto passthrough;

    len = size < sizeof(kbuf) - 1 ? size : sizeof(kbuf) - 1;
    if (copy_from_user(kbuf, ubuf, len))
        goto passthrough;
    kbuf[len] = 0;

    if (ino == KSU_SEL_CONTEXT_INO) {
        if (ksu_should_hide_context(kbuf)) {
            pr_info_ratelimited("selinux_hide: blocked context: %.40s\\n", kbuf);
            return -EINVAL;
        }
        goto passthrough;
    }

    ret = orig_sel_write(file, ubuf, size, pos);
    if (ret <= 0)
        return ret;

    {
        bool deny = false;
        char scon[128], tcon[128];
        unsigned int tclass_num;

        if (ksu_should_hide_context(kbuf))
            deny = true;

        if (sscanf(kbuf, "%127s %127s %u", scon, tcon, &tclass_num) == 3 &&
            ksu_is_dirty_access_query(scon, tcon))
            deny = true;

        ksu_fix_access_response(file->private_data, deny);
    }

    return ret;

passthrough:
    return orig_sel_write(file, ubuf, size, pos);
}"""

NEW_SEL_WRITE = """static __nocfi ssize_t ksu_sel_write(struct file *file, const char __user *ubuf, size_t size, loff_t *pos)
{
    ino_t ino;
    char kbuf[256];
    ssize_t ret;

    if (unlikely(!ksu_selinux_hide_enabled))
        goto passthrough;
    if (current_uid().val < 10000)
        goto passthrough;

    ino = file_inode(file)->i_ino;
    if (ino != KSU_SEL_CONTEXT_INO && ino != KSU_SEL_ACCESS_INO)
        goto passthrough;

    if (size == 0 || size >= sizeof(kbuf))
        goto passthrough;
    if (copy_from_user(kbuf, ubuf, size))
        goto passthrough;
    kbuf[size] = '\\0';

    if (ino == KSU_SEL_CONTEXT_INO) {
        bool hide = ksu_should_hide_context(kbuf);
        mm_segment_t old_fs;

        ksu_mutate_token_type(kbuf, hide);
        old_fs = get_fs();
        set_fs(KERNEL_DS);
        ret = orig_sel_write(file, (const char __user *)kbuf, size, pos);
        set_fs(old_fs);
        return ret;
    }

    /* KSU_SEL_ACCESS_INO: parse only scon + tcon, ignoring any trailing tail */
    {
        char scon[128], tcon[128];
        unsigned int tclass_num = 0;
        int parsed;
        bool hide_scon = false, hide_tcon = false;

        scon[0] = '\\0';
        tcon[0] = '\\0';
        parsed = sscanf(kbuf, "%127s %127s %u", scon, tcon, &tclass_num);
        if (parsed >= 1)
            hide_scon = ksu_should_hide_context(scon);
        if (parsed >= 2)
            hide_tcon = ksu_should_hide_context(tcon);

        if (hide_scon || hide_tcon) {
            char *p = kbuf;
            mm_segment_t old_fs;

            while (*p == ' ' || *p == '\\t')
                p++;
            ksu_mutate_token_type(p, hide_scon);
            while (*p && *p != ' ' && *p != '\\t' && *p != '\\n' && *p != '\\r')
                p++;
            while (*p == ' ' || *p == '\\t')
                p++;
            ksu_mutate_token_type(p, hide_tcon);

            old_fs = get_fs();
            set_fs(KERNEL_DS);
            ret = orig_sel_write(file, (const char __user *)kbuf, size, pos);
            set_fs(old_fs);
            return ret;
        }

        ret = orig_sel_write(file, ubuf, size, pos);
        if (ret <= 0)
            return ret;

        {
            u32 deny_mask = (parsed == 3)
                ? ksu_dirty_access_deny_mask(scon, tcon, tclass_num)
                : 0;
            ksu_fix_access_response(file->private_data, deny_mask);
        }
        return ret;
    }

passthrough:
    return orig_sel_write(file, ubuf, size, pos);
}"""

OLD_PROC_ATTR = """static __nocfi ssize_t ksu_proc_pid_attr_write(struct file *file, const char __user *ubuf, size_t size, loff_t *pos)
{
    char kbuf[128];
    size_t len;
    const char *attr_name;

    if (unlikely(!ksu_selinux_hide_enabled))
        goto passthrough;
    if (current_uid().val < 10000)
        goto passthrough;

    attr_name = file->f_path.dentry->d_name.name;
    if (!attr_name || strcmp(attr_name, "current"))
        goto passthrough;

    len = size < sizeof(kbuf) - 1 ? size : sizeof(kbuf) - 1;
    if (copy_from_user(kbuf, ubuf, len))
        goto passthrough;
    kbuf[len] = '\\0';

    if (ksu_should_hide_context(kbuf)) {
        pr_info_ratelimited("selinux_hide: attr/current blocked: %.40s\\n", kbuf);
        return -EINVAL;
    }

passthrough:
    return orig_proc_pid_attr_write(file, ubuf, size, pos);
}"""

NEW_PROC_ATTR = """static __nocfi ssize_t ksu_proc_pid_attr_write(struct file *file, const char __user *ubuf, size_t size, loff_t *pos)
{
    char kbuf[256];
    const char *attr_name;
    bool hide;
    mm_segment_t old_fs;
    ssize_t ret;

    if (unlikely(!ksu_selinux_hide_enabled))
        goto passthrough;
    if (current_uid().val < 10000)
        goto passthrough;

    attr_name = file->f_path.dentry->d_name.name;
    if (!attr_name || strcmp(attr_name, "current"))
        goto passthrough;

    if (size == 0 || size >= sizeof(kbuf))
        goto passthrough;
    if (copy_from_user(kbuf, ubuf, size))
        goto passthrough;
    kbuf[size] = '\\0';

    hide = ksu_should_hide_context(kbuf);
    ksu_mutate_token_type(kbuf, hide);

    old_fs = get_fs();
    set_fs(KERNEL_DS);
    ret = orig_proc_pid_attr_write(file, (const char __user *)kbuf, size, pos);
    set_fs(old_fs);
    return ret;

passthrough:
    return orig_proc_pid_attr_write(file, ubuf, size, pos);
}"""

OLD_INIT_TYPES = """    ksu_selinux_hide_add_type("msd_app");
    ksu_selinux_hide_add_type("msd_daemon");"""

NEW_INIT_TYPES = """    ksu_selinux_hide_add_type("msd_app");
    ksu_selinux_hide_add_type("msd_daemon");
    ksu_selinux_hide_add_type("adbroot");
    ksu_selinux_hide_add_type("xposed_file");
    ksu_selinux_hide_add_type("zygisk_file");
    ksu_selinux_hide_add_type("yukizygisk_file");"""


def patch_file(path: Path) -> None:
    raw = path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    text = raw.decode("utf-8").replace("\r\n", "\n")

    if MARKER in text:
        print(f"[N45][KSUN-SUSFS] constant-time selinux_hide patch already applied: {path}")
        return

    for label, old, new in [
        ("selinux policydb includes", OLD_INCLUDES, NEW_INCLUDES),
        ("ksu_should_hide_context", OLD_SHOULD_HIDE, NEW_SHOULD_HIDE),
        ("dirty access deny mask", OLD_DIRTY_LOGIC, NEW_DIRTY_LOGIC),
        ("ksu_sel_write", OLD_SEL_WRITE, NEW_SEL_WRITE),
        ("ksu_proc_pid_attr_write", OLD_PROC_ATTR, NEW_PROC_ATTR),
        ("extra probe types", OLD_INIT_TYPES, NEW_INIT_TYPES),
    ]:
        count = text.count(old)
        if count != 1:
            raise SystemExit(
                f"[N45][KSUN-SUSFS] expected 1 {label} anchor in {path}, found {count}"
            )
        text = text.replace(old, new, 1)

    if eol == "\r\n":
        text = text.replace("\n", "\r\n")
    path.write_bytes(text.encode("utf-8"))
    print(f"[N45][KSUN-SUSFS] applied constant-time selinux_hide + orig forwarding patch: {path}")


def main() -> None:
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else TARGET_DEFAULT
    patch_file(target)


if __name__ == "__main__":
    main()
