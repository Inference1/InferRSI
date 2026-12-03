#!/bin/sh
set -eu
export PATH=/bin PYTHONHOME=/python PYTHONPATH=/code/src
busybox mount -t proc proc /proc
busybox mount -t sysfs sysfs /sys
busybox mount -t devtmpfs devtmpfs /dev
for module in virtio_blk ext4; do busybox modprobe "$module"; done
busybox mount -t ext4 /dev/vda /mnt
busybox uname -sr
busybox grep ' /mnt ' /proc/mounts
cd /code
python - <<'PY'
import array
import fcntl
import os

for name, flags in (("sensitive", 0), ("insensitive", 0x40000000)):
    path = "/mnt/" + name
    os.mkdir(path)
    fd = os.open(path, os.O_DIRECTORY)
    current = array.array("I", [0])
    fcntl.ioctl(fd, 0x80086601, current)
    current[0] |= flags
    fcntl.ioctl(fd, 0x40086602, current)
    fcntl.ioctl(fd, 0x80086601, current)
    print(f"{path} FS_CASEFOLD_FL={bool(current[0] & 0x40000000)}", flush=True)
    os.close(fd)
PY
python probe.py /mnt/sensitive/probe sensitive
python probe.py /mnt/insensitive/probe insensitive
echo "NATIVE EXT4 PROBE PASSED"
busybox poweroff -f
