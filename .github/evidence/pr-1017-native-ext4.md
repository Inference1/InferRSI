# PR #1017 native filesystem probe

The console log records the exact PR head on Linux 6.18.66-0-virt, Python
3.12.16 and Git 2.56.1. QEMU 10.0.13 booted a Linux guest with a raw ext4
image created using `mke2fs -t ext4 -O casefold -E encoding=utf8`. The Linux
ext4 driver mounted the image and resolved the case variants. The guest init
script enabled the directory's casefold flag for the insensitive case and left
the sensitive control with that flag clear. The Python probe independently
checked pathname lookup on each directory before running the restore.

The probe constructs both name variants in a real Git tree and calls the
unmodified public `retain_service_revision` entry point of the exact PR
source. It asserts the file count and exact bytes, and prints the fixture
commit, counted bytes, SHA-256 digest, read-only mode and observed result.
The sensitive case restores both entries. The insensitive case exercises
both size orders and requires `FileExistsError` with only the first file left.

- [Raw serial console output](pr-1017-ext4-console.txt)
- [Guest mount and casefold steps](pr-1017-ext4-init.sh)
- [Probe](pr-1017-native-collision.py)
