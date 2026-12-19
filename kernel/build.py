"""Offline, fail-closed builder for one Maple kernel. Never accesses a device."""

import argparse, gzip, hashlib, os, struct, subprocess, tempfile, zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGE = 4096
KERNEL_SHA = "a6a20c189931ad89367b8bacc0f9d04505190d8e334d96c94cc5253b3e8ad844"
IMAGE_SHA = "0fa3857fe2cff1208adad57a0c609e4a54408c22cd58cfcec2b811d8f86a9953"
OLD_DT = "cbfb76b39bed790aa591ca8005d66417fd0f2152df7d9e40b20d1e250b16462c"
NEW_DT = "edefe30a0a3b0c8fc845111eb898d9abf25b02040a4d999d39289f613f21f619"


def require(cond, msg):
    if not cond:
        raise ValueError(msg)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pad(data, align):
    return data + bytes(-len(data) % align)


def u32(data, pos):
    return struct.unpack_from("<I", data, pos)[0]


def checksum(h, k, r):
    return hashlib.sha1(k + h[8:12] + r + h[16:20] + bytes(4)).digest()


def parts(data):
    require(
        len(data) >= PAGE and data[:8] == b"ANDROID!" and u32(data, 36) == PAGE,
        "expected Android boot v0, page size 4096",
    )
    require(u32(data, 24) == u32(data, 40) == 0, "unsupported second stage or header")
    k = data[PAGE : PAGE + u32(data, 8)]
    start = PAGE + len(pad(k, PAGE))
    r = data[start : start + u32(data, 16)]
    require(
        len(r) == u32(data, 16) and checksum(data, k, r) == data[576:596],
        "invalid boot checksum",
    )
    require(not any(data[start + len(r) :]), "unexpected footer or trailing data")
    return k, r


def guard(image):
    # mdss_dsi_cmdlist_commit: replace the trace call slot with space for
    # cbz x9, then branch to the existing unlock path for an empty callback.
    a = 0x4C55A8
    old = bytes.fromhex("3ed6ff97 682a45f9 e1031f2a 090140a9 20013fd6 e3feff17")
    require(sha(image) == IMAGE_SHA and image[a : a + 24] == old, "unsupported driver")
    new = old[4:8] + old[12:16] + struct.pack("<I", 0xB4000069) + old[8:12] + old[16:]
    return image[:a] + new + image[a + len(old) :]


def device_tree(dts):
    require(dts.count(bytes.fromhex("d00dfeed")) >= 1, "missing DTB")
    a = 15871597 - PAGE - 14916674
    b = 16350587 - PAGE - 14916674
    require(sha(dts[a:b]) == OLD_DT, "wrong panel tree")
    dtc = os.environ.get("DTC", "dtc")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "old.dtb").write_bytes(dts[a:b])

        def run(*args):
            subprocess.run(args, check=True, cwd=tmp)

        run(dtc, "-qq", "-I", "dtb", "-O", "dts", "-o", "panel.dts", "old.dtb")
        run("patch", "-p1", "-i", str(HERE / "boot-dts.patch"))
        run(
            dtc,
            "-qq",
            "-H",
            "both",
            "-I",
            "dts",
            "-O",
            "dtb",
            "-o",
            "new.dtb",
            "panel.dts",
        )
        new = (tmp / "new.dtb").read_bytes()
    require(sha(new) == NEW_DT, "DTB mismatch; use upstream dtc 1.7.2")
    return dts[:a] + new + dts[b:]


def overlay(archive):
    # Walk newc records without extracting files or following links.
    i = 0
    names = set()
    inodes = set()
    while True:
        require(archive[i : i + 6] == b"070701", "invalid newc archive")
        fields = [int(archive[i + 6 + j * 8 : i + 14 + j * 8], 16) for j in range(13)]
        n = i + 110
        end = n + fields[11]
        require(n < end <= len(archive) and archive[end - 1] == 0, "invalid name")
        name = archive[n : end - 1]
        if name == b"TRAILER!!!":
            break
        names.add(name)
        inodes.add(fields[0])
        i = ((end + 3) // 4 * 4 + fields[6] + 3) // 4 * 4
    path = b"overlay.d/maple-display.rc"
    require(
        {b"overlay.d", b"overlay.d/sbin/magisk.xz", b".backup/.magisk"} <= names,
        "expected Magisk overlay support",
    )
    require(path not in names and 0x493FF not in inodes, "overlay or inode conflict")
    rc = (HERE / "maple-display.rc").read_bytes() + b"\n"
    header = b"070701" + b"".join(
        ("%08x" % v).encode()
        for v in [0x493FF, 0o100644, 0, 0, 1, 0, len(rc), 0, 0, 0, 0, len(path) + 1, 0]
    )
    return archive[:i] + pad(header + path + b"\0", 4) + pad(rc, 4) + archive[i:]


def build(data):
    k, r = parts(data)
    require(sha(k) == KERNEL_SHA, "kernel/DTBs differ from tested LineageOS build")
    stream = zlib.decompressobj(31)
    image = stream.decompress(k)
    require(stream.eof, "truncated kernel")
    patched = guard(image)
    tables = device_tree(stream.unused_data)
    ram = overlay(gzip.decompress(r))
    kernel = gzip.compress(patched, compresslevel=9, mtime=0) + tables
    rd = gzip.compress(ram, compresslevel=9, mtime=0)
    h = bytearray(data[:PAGE])
    h[8:12] = struct.pack("<I", len(kernel))
    h[16:20] = struct.pack("<I", len(rd))
    h[576:596] = checksum(h, kernel, rd)
    result = bytes(h) + pad(kernel, PAGE) + pad(rd, PAGE)
    require(len(result) <= 64 * 1024 * 1024, "image exceeds test partition size")
    k2, r2 = parts(result)
    check = zlib.decompressobj(31)
    require(
        check.decompress(k2) == patched
        and check.unused_data == tables
        and gzip.decompress(r2) == ram,
        "round trip failed",
    )
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("backup", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    os.umask(0o077)
    out = build(args.backup.read_bytes())
    with args.output.open("xb") as f:
        f.write(out)
    print("SHA-256", sha(out))
