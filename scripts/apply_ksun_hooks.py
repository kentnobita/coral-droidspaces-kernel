#!/usr/bin/env python3
"""
Apply KernelSU-Next (legacy branch) manual hooks and path_umount backport
to LineageOS android_kernel_google_msm-4.14 (lineage-24.0).

Every anchor string below was verified directly against
LineageOS/android_kernel_google_msm-4.14@lineage-24.0 and
KernelSU-Next/KernelSU-Next@legacy.
"""

from pathlib import Path
import sys


def patch_once(file_path: Path, marker: str, anchor: str, replacement: str) -> None:
    text = file_path.read_text(encoding="utf-8")
    if marker in text:
        print(f"[=] Already patched ({marker}) in {file_path}")
        return
    if anchor not in text:
        raise RuntimeError(f"Anchor not found in {file_path}:\n{anchor}")
    updated = text.replace(anchor, replacement, 1)
    file_path.write_text(updated, encoding="utf-8")
    print(f"[+] Patched {file_path} ({marker})")


def main() -> int:
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <kernel_src_dir>", file=sys.stderr)
        return 2

    root = Path(sys.argv[1]).resolve()
    if not (root / "Makefile").is_file():
        print(f"[!] Not a kernel tree: {root}", file=sys.stderr)
        return 1

    # 1. fs/exec.c: ksu_handle_execveat_ksud + ksu_handle_execveat_sucompat
    patch_once(
        root / "fs/exec.c",
        "ksu_handle_execveat_sucompat",
        """static int do_execveat_common(int fd, struct filename *filename,
\t\t\t      struct user_arg_ptr argv,
\t\t\t      struct user_arg_ptr envp,
\t\t\t      int flags)
{
\treturn __do_execve_file(fd, filename, argv, envp, flags, NULL);
}""",
        """#ifdef CONFIG_KSU_MANUAL_HOOK
extern bool ksu_execveat_hook __read_mostly;
extern int ksu_handle_execveat_ksud(int *fd, struct filename **filename_ptr,
\t\t\t\t    struct user_arg_ptr *argv,
\t\t\t\t    struct user_arg_ptr *envp, int *flags);
extern int ksu_handle_execveat_sucompat(int *fd, struct filename **filename_ptr,
\t\t\t\t\tvoid *__never_use_argv,
\t\t\t\t\tvoid *__never_use_envp,
\t\t\t\t\tint *__never_use_flags);
#endif

static int do_execveat_common(int fd, struct filename *filename,
\t\t\t      struct user_arg_ptr argv,
\t\t\t      struct user_arg_ptr envp,
\t\t\t      int flags)
{
#ifdef CONFIG_KSU_MANUAL_HOOK
\tif (unlikely(ksu_execveat_hook))
\t\tksu_handle_execveat_ksud(&fd, &filename, &argv, &envp, &flags);
\telse
\t\tksu_handle_execveat_sucompat(&fd, &filename, NULL, NULL, NULL);
#endif
\treturn __do_execve_file(fd, filename, argv, envp, flags, NULL);
}""",
    )

    # 2. fs/open.c: ksu_handle_faccessat
    patch_once(
        root / "fs/open.c",
        "ksu_handle_faccessat",
        """SYSCALL_DEFINE3(faccessat, int, dfd, const char __user *, filename, int, mode)
{
\tconst struct cred *old_cred;
\tstruct cred *override_cred;
\tstruct path path;
\tstruct inode *inode;
\tstruct vfsmount *mnt;
\tint res;
\tunsigned int lookup_flags = LOOKUP_FOLLOW;""",
        """#ifdef CONFIG_KSU_MANUAL_HOOK
extern int ksu_handle_faccessat(int *dfd, const char __user **filename_user,
\t\t\t\tint *mode, int *__unused_flags);
#endif

SYSCALL_DEFINE3(faccessat, int, dfd, const char __user *, filename, int, mode)
{
\tconst struct cred *old_cred;
\tstruct cred *override_cred;
\tstruct path path;
\tstruct inode *inode;
\tstruct vfsmount *mnt;
\tint res;
\tunsigned int lookup_flags = LOOKUP_FOLLOW;

#ifdef CONFIG_KSU_MANUAL_HOOK
\tksu_handle_faccessat(&dfd, &filename, &mode, NULL);
#endif""",
    )

    # 3. fs/stat.c: ksu_handle_stat, ksu_handle_newfstat_ret, ksu_handle_fstat64_ret
    patch_once(
        root / "fs/stat.c",
        "ksu_handle_stat",
        """int vfs_statx(int dfd, const char __user *filename, int flags,
\t      struct kstat *stat, u32 request_mask)
{
\tstruct path path;
\tint error = -EINVAL;
\tunsigned int lookup_flags = LOOKUP_FOLLOW | LOOKUP_AUTOMOUNT;""",
        """#ifdef CONFIG_KSU_MANUAL_HOOK
extern int ksu_handle_stat(int *dfd, const char __user **filename_user, int *flags);
extern void ksu_handle_newfstat_ret(unsigned int *fd, struct stat __user **statbuf_ptr);
#if defined(__ARCH_WANT_STAT64) || defined(__ARCH_WANT_COMPAT_STAT64)
extern void ksu_handle_fstat64_ret(unsigned long *fd, struct stat64 __user **statbuf_ptr);
#endif
#endif

int vfs_statx(int dfd, const char __user *filename, int flags,
\t      struct kstat *stat, u32 request_mask)
{
\tstruct path path;
\tint error = -EINVAL;
\tunsigned int lookup_flags = LOOKUP_FOLLOW | LOOKUP_AUTOMOUNT;

#ifdef CONFIG_KSU_MANUAL_HOOK
\tksu_handle_stat(&dfd, &filename, &flags);
#endif""",
    )

    patch_once(
        root / "fs/stat.c",
        "ksu_handle_newfstat_ret(&fd",
        """SYSCALL_DEFINE2(newfstat, unsigned int, fd, struct stat __user *, statbuf)
{
\tstruct kstat stat;
\tint error = vfs_fstat(fd, &stat);

\tif (!error)
\t\terror = cp_new_stat(&stat, statbuf);

\treturn error;
}""",
        """SYSCALL_DEFINE2(newfstat, unsigned int, fd, struct stat __user *, statbuf)
{
\tstruct kstat stat;
\tint error = vfs_fstat(fd, &stat);

\tif (!error)
\t\terror = cp_new_stat(&stat, statbuf);

#ifdef CONFIG_KSU_MANUAL_HOOK
\tksu_handle_newfstat_ret(&fd, &statbuf);
#endif
\treturn error;
}""",
    )

    patch_once(
        root / "fs/stat.c",
        "ksu_handle_fstat64_ret(&fd",
        """SYSCALL_DEFINE2(fstat64, unsigned long, fd, struct stat64 __user *, statbuf)
{
\tstruct kstat stat;
\tint error = vfs_fstat(fd, &stat);

\tif (!error)
\t\terror = cp_new_stat64(&stat, statbuf);

\treturn error;
}""",
        """SYSCALL_DEFINE2(fstat64, unsigned long, fd, struct stat64 __user *, statbuf)
{
\tstruct kstat stat;
\tint error = vfs_fstat(fd, &stat);

\tif (!error)
\t\terror = cp_new_stat64(&stat, statbuf);

#ifdef CONFIG_KSU_MANUAL_HOOK
\tksu_handle_fstat64_ret(&fd, &statbuf);
#endif
\treturn error;
}""",
    )

    # 4. fs/read_write.c: ksu_handle_sys_read
    patch_once(
        root / "fs/read_write.c",
        "ksu_handle_sys_read",
        """SYSCALL_DEFINE3(read, unsigned int, fd, char __user *, buf, size_t, count)
{
\tstruct fd f = fdget_pos(fd);
\tssize_t ret = -EBADF;""",
        """#ifdef CONFIG_KSU_MANUAL_HOOK
extern bool ksu_vfs_read_hook __read_mostly;
extern void ksu_handle_sys_read(unsigned int fd);
#endif

SYSCALL_DEFINE3(read, unsigned int, fd, char __user *, buf, size_t, count)
{
\tstruct fd f = fdget_pos(fd);
\tssize_t ret = -EBADF;

#ifdef CONFIG_KSU_MANUAL_HOOK
\tif (unlikely(ksu_vfs_read_hook))
\t\tksu_handle_sys_read(fd);
#endif""",
    )

    # 5. kernel/sys.c: ksu_handle_setresuid
    patch_once(
        root / "kernel/sys.c",
        "ksu_handle_setresuid",
        """SYSCALL_DEFINE3(setresuid, uid_t, ruid, uid_t, euid, uid_t, suid)
{
\tstruct user_namespace *ns = current_user_ns();
\tconst struct cred *old;
\tstruct cred *new;
\tint retval;
\tkuid_t kruid, keuid, ksuid;""",
        """#ifdef CONFIG_KSU_MANUAL_HOOK
extern int ksu_handle_setresuid(uid_t old_uid, uid_t new_uid);
#endif

SYSCALL_DEFINE3(setresuid, uid_t, ruid, uid_t, euid, uid_t, suid)
{
\tstruct user_namespace *ns = current_user_ns();
\tconst struct cred *old;
\tstruct cred *new;
\tint retval;
\tkuid_t kruid, keuid, ksuid;

#ifdef CONFIG_KSU_MANUAL_HOOK
\t(void)ksu_handle_setresuid(current_uid().val, ruid);
#endif""",
    )

    # 6. kernel/reboot.c: ksu_handle_sys_reboot
    patch_once(
        root / "kernel/reboot.c",
        "ksu_handle_sys_reboot",
        """SYSCALL_DEFINE4(reboot, int, magic1, int, magic2, unsigned int, cmd,
\t\tvoid __user *, arg)
{
\tstruct pid_namespace *pid_ns = task_active_pid_ns(current);
\tchar buffer[256];
\tint ret = 0;""",
        """#ifdef CONFIG_KSU_MANUAL_HOOK
extern int ksu_handle_sys_reboot(int magic1, int magic2, unsigned int cmd,
\t\t\t\t void __user **arg);
#endif

SYSCALL_DEFINE4(reboot, int, magic1, int, magic2, unsigned int, cmd,
\t\tvoid __user *, arg)
{
\tstruct pid_namespace *pid_ns = task_active_pid_ns(current);
\tchar buffer[256];
\tint ret = 0;

#ifdef CONFIG_KSU_MANUAL_HOOK
\tksu_handle_sys_reboot(magic1, magic2, cmd, &arg);
#endif""",
    )

    # 7. drivers/input/input.c: ksu_handle_input_handle_event
    patch_once(
        root / "drivers/input/input.c",
        "ksu_handle_input_handle_event",
        """static void input_handle_event(struct input_dev *dev,
\t\t\t       unsigned int type, unsigned int code, int value)
{
\tint disposition = input_get_disposition(dev, type, code, &value);""",
        """#ifdef CONFIG_KSU_MANUAL_HOOK
extern bool ksu_input_hook __read_mostly;
extern int ksu_handle_input_handle_event(unsigned int *type, unsigned int *code,
\t\t\t\t\t int *value);
#endif

static void input_handle_event(struct input_dev *dev,
\t\t\t       unsigned int type, unsigned int code, int value)
{
\tint disposition = input_get_disposition(dev, type, code, &value);

#ifdef CONFIG_KSU_MANUAL_HOOK
\tif (unlikely(ksu_input_hook))
\t\tksu_handle_input_handle_event(&type, &code, &value);
#endif""",
    )

    # 8. fs/namespace.c & fs/internal.h: path_umount backport for 4.14
    patch_once(
        root / "fs/namespace.c",
        "int path_umount(",
        """SYSCALL_DEFINE2(umount, char __user *, name, int, flags)""",
        """static int can_umount(const struct path *path, int flags)
{
\tstruct mount *mnt = real_mount(path->mnt);

\tif (!may_mount())
\t\treturn -EPERM;
\tif (path->dentry != path->mnt->mnt_root)
\t\treturn -EINVAL;
\tif (!check_mnt(mnt))
\t\treturn -EINVAL;
\tif (mnt->mnt.mnt_flags & MNT_LOCKED)
\t\treturn -EINVAL;
\tif (flags & MNT_FORCE && !capable(CAP_SYS_ADMIN))
\t\treturn -EPERM;
\treturn 0;
}

int path_umount(struct path *path, int flags)
{
\tstruct mount *mnt = real_mount(path->mnt);
\tint ret;

\tret = can_umount(path, flags);
\tif (!ret)
\t\tret = do_umount(mnt, flags);

\tdput(path->dentry);
\tmntput_no_expire(mnt);
\treturn ret;
}

SYSCALL_DEFINE2(umount, char __user *, name, int, flags)""",
    )

    patch_once(
        root / "fs/internal.h",
        "int path_umount(struct path *path, int flags);",
        """extern void __init mnt_init(void);""",
        """extern void __init mnt_init(void);
extern int path_umount(struct path *path, int flags);""",
    )

    print("[+] All KernelSU-Next legacy manual hooks applied cleanly.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
