import argparse
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

MARKER = "compact-layout-v1.txt"
LAYOUT = "1000000,901694,901695,32768,65536"
PROFILES = {"compute": "cs_6_6", "pixel": "ps_6_6", "vertex": "vs_6_6", "mesh": "ms_6_6"}
SHADOW = "191ecaed66eea3b1.compute"
LITERALS = re.compile(r"\b(606782|606783)([uU]?)\b")
FORMULA = "(1u << 17u) - (1u << 18u)"


def transform(text):
    text = LITERALS.sub(lambda m: str(int(m[1]) + 294912) + m[2], text)
    return text.replace(FORMULA, "(1u << 15u) - (1u << 16u)")


def inventory(root):
    result = {}
    for sub in ["", "no-ray", "nvidia-od"]:
        for path in (root / sub).iterdir():
            if not path.is_file() or path.suffix not in (".dxil", ".views", ".interface"):
                continue
            data = path.read_bytes()
            if path.suffix == ".dxil":
                if len(data) < 32 or data[:4] != b"DXBC":
                    raise ValueError(f"Invalid DXIL: {path}")
                signature = f"{len(data)}:{data[4:20].hex()}"
            else:
                signature = data.hex()
            result[path.relative_to(root).as_posix()] = signature
    return result


def manifest(normal, compact):
    if not normal or normal.keys() != compact.keys():
        raise ValueError(f"Different shader inventory: {sorted(normal.keys() ^ compact.keys())}")
    if any(not k.endswith(".dxil") and normal[k] != compact[k] for k in normal):
        raise ValueError("Different binding metadata")
    if not any(k.startswith("no-ray/") and k.endswith(".dxil") for k in normal) or f"nvidia-od/{SHADOW}.dxil" not in normal:
        raise ValueError("Missing required variant")
    return LAYOUT + "\n" + "".join(f"{k} {normal[k]} {compact[k]}\n" for k in sorted(normal))


def compile_dir(source, transformed, output, dxc, no_ray=False, od=False):
    output.mkdir(parents=True, exist_ok=True)
    transformed.mkdir(parents=True, exist_ok=True)
    for path in sorted(source.iterdir()):
        if path.is_file() and path.suffix in (".hlsl", ".hlsli", ".h"):
            (transformed / path.name).write_text(transform(path.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
        elif not no_ray and not od and path.is_file() and path.suffix in (".views", ".interface"):
            shutil.copyfile(path, output / path.name)
    header = transformed / "view_heap_layout.hlsli"
    if not header.is_file() or "(1u << 15u) - (1u << 16u)" not in header.read_text(encoding="utf-8"):
        raise ValueError("Unrecognized shader heap formula")
    shaders = [transformed / f"{SHADOW}.hlsl"] if od else sorted(transformed.glob("*.hlsl"))
    if not shaders:
        raise ValueError(f"No shaders in {source}")
    for path in shaders:
        if not re.fullmatch(r"[0-9a-f]{16}\.(compute|pixel|vertex|mesh)\.hlsl", path.name):
            raise ValueError(f"Unexpected shader name: {path.name}")
        profile = PROFILES[path.stem.split(".")[1]]
        cmd = [dxc, "-nologo", "-T", profile, "-E", "main", "-HV", "2021", "-Od" if od else "-O3", "-Qstrip_reflect"]
        if no_ray:
            cmd.append("-DLARP_NO_RAY_TRACING=1")
        subprocess.run(cmd + [str(path), "-Fo", str(output / (path.stem + ".dxil"))], check=True)
    return len(shaders)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--normal", type=Path, required=True)
    parser.add_argument("--dxc", required=True)
    args = parser.parse_args()
    source, normal = args.source.resolve(), args.normal.resolve()
    target = normal / "compact-views"
    if target.exists():
        raise SystemExit(f"Destination already exists: {target}")
    before = inventory(normal)
    with tempfile.TemporaryDirectory(prefix=".compact-", dir=normal) as temp:
        temp = Path(temp)
        staged = temp / "pack"
        base = source / "shaders/replace"
        no_ray = source / "shaders/nomesh-variants/no-ray"
        counts = [
            compile_dir(base, temp / "base", staged, args.dxc),
            compile_dir(no_ray, temp / "noray", staged / "no-ray", args.dxc, no_ray=True),
            compile_dir(base, temp / "od", staged / "nvidia-od", args.dxc, od=True),
        ]
        if before != inventory(normal):
            raise RuntimeError("Normal shader pack changed during compilation")
        (staged / MARKER).write_text(manifest(before, inventory(staged)), encoding="utf-8", newline="\n")
        if target.exists():
            raise RuntimeError(f"Destination already exists: {target}")
        staged.rename(target)
        print(f"Compact pack: {sum(counts)} DXIL ({counts}); {target}")


if __name__ == "__main__":
    main()
