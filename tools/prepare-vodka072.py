import argparse
import gzip
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from prepare_vodka_shaders import prepare

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
UPSTREAM = "eeb86aeed707beb080e1be68b2aec411ac8d9cbd"
UPSTREAM_TREE = "acc102448c6d19978b8bbe59bc1d5e19260d6329"
BASE_SOURCE_TREE = "7a92ef713ef1a1cd76cfab22a9f2e56e48b29374"
MESH_SOURCE_TREE = "65070d9cf7ba9f37d5cd71a2b8f752b469ff3ee2"
POLARIS_SOURCE_TREE = "d00c95925c452f24a2ec8186acb5df80b2abd255"
PAGER_SOURCE_TREE = "d5011951d97752988543c23e83c9fd362f10cd19"
SOURCE_TREE = "8db72912c17bb12d4bc05696463120996224b439"
RENDER_PATCH_SHA256 = "1f6270aab345198b279dd64cc96ff7e086dc77aa0a96b311712fd11d570fc88f"
PAGER_PATCH_SHA256 = "8e97a133fd02a5fcfd84b5aabb5a01154ba818f377a9b7231ff7ad5894603869"
POLARIS_PATCH_SHA256 = "be4121a1d607d32ea742e1c8f317fbe2bbc92099ebffaf0ca0bedae5fae64051"
MESH_PATCH_SHA256 = "d43a4cebb51962855badf89c994559130c8ffccd84bfa60f3ffc5c5ec97e42ae"
PATCH_SHA256 = "b29d95b058b37828a8ba01430203d09b17980661c9dcf323635e8ac4003b7189"
PARTS = 10

def git(repo, *args, capture=False):
    return subprocess.run(["git", "-c", "core.autocrlf=false", "-c", "core.longpaths=true", "-C", str(repo), *map(str, args)], check=True, stdout=subprocess.PIPE if capture else None, text=True, encoding="utf-8").stdout

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--vodka", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--ledger", type=Path, required=True)
    args = parser.parse_args()
    repo, out, ledger = map(Path.resolve, (args.vodka, args.out, args.ledger))
    if out.exists():
        raise SystemExit(f"destination already exists: {out}")
    if git(repo, "rev-parse", f"{UPSTREAM}^{{tree}}", capture=True).strip() != UPSTREAM_TREE:
        raise SystemExit("pinned upstream 0.7.2 tree mismatch")
    packed = b"".join((HERE / "vodka072_candidate" / f"legacy.patch.gz.{i:02d}").read_bytes() for i in range(PARTS))
    if hashlib.sha256(packed).hexdigest() != PATCH_SHA256:
        raise SystemExit("candidate integration patch digest mismatch")
    mesh_packed = (HERE / "vodka072_candidate" / "mesh-recording-opt.patch.gz").read_bytes()
    if hashlib.sha256(mesh_packed).hexdigest() != MESH_PATCH_SHA256:
        raise SystemExit("mesh recording optimization patch digest mismatch")
    polaris_packed = (HERE / "vodka072_candidate" / "polaris-pso-cache-fix.patch.gz").read_bytes()
    if hashlib.sha256(polaris_packed).hexdigest() != POLARIS_PATCH_SHA256:
        raise SystemExit("Polaris compatibility patch digest mismatch")
    with tempfile.TemporaryDirectory(prefix="vodka072-") as directory:
        stage = Path(directory) / "source"
        patch = Path(directory) / "legacy.patch"
        patch.write_bytes(gzip.decompress(packed))
        git(repo, "worktree", "add", "--detach", stage, UPSTREAM)
        try:
            git(stage, "apply", "--check", patch)
            git(stage, "apply", patch)
            variants = stage / "shaders" / "nomesh-variants"
            if variants.exists():
                shutil.rmtree(variants)
            prepare(stage, ROOT / "larp" / "shaders" / "replace")
            git(stage, "add", "-A")
            tree = git(stage, "write-tree", capture=True).strip()
            if tree != BASE_SOURCE_TREE:
                raise RuntimeError(f"integration tree differs: {tree}, expected {BASE_SOURCE_TREE}")
            mesh_patch = Path(directory) / "mesh-recording-opt.patch"
            mesh_patch.write_bytes(gzip.decompress(mesh_packed))
            git(stage, "apply", "--check", mesh_patch)
            git(stage, "apply", "--index", mesh_patch)
            tree = git(stage, "write-tree", capture=True).strip()
            if tree != MESH_SOURCE_TREE:
                raise RuntimeError(f"optimized tree differs: {tree}, expected {MESH_SOURCE_TREE}")
            polaris_patch = Path(directory) / "polaris-pso-cache-fix.patch"
            polaris_patch.write_bytes(gzip.decompress(polaris_packed))
            git(stage, "apply", "--check", polaris_patch)
            git(stage, "apply", "--index", polaris_patch)
            tree = git(stage, "write-tree", capture=True).strip()
            if tree != POLARIS_SOURCE_TREE:
                raise RuntimeError(f"Polaris tree differs: {tree}, expected {POLARIS_SOURCE_TREE}")
            pager_patch = HERE / "vodka072_candidate" / "pager-validation-fix.patch"
            if hashlib.sha256(pager_patch.read_bytes()).hexdigest() != PAGER_PATCH_SHA256:
                raise SystemExit("pager integration patch digest mismatch")
            git(stage, "apply", "--check", pager_patch)
            git(stage, "apply", "--index", pager_patch)
            tree = git(stage, "write-tree", capture=True).strip()
            if tree != PAGER_SOURCE_TREE:
                raise RuntimeError(f"pager tree differs: {tree}, expected {PAGER_SOURCE_TREE}")
            render_patch = HERE / "vodka072_candidate" / "rdna1-rendering-regression.patch"
            if hashlib.sha256(render_patch.read_bytes()).hexdigest() != RENDER_PATCH_SHA256:
                raise SystemExit("rendering regression patch digest mismatch")
            git(stage, "apply", "--check", render_patch)
            git(stage, "apply", "--index", render_patch)
            tree = git(stage, "write-tree", capture=True).strip()
            if tree != SOURCE_TREE:
                raise RuntimeError(f"release candidate tree differs: {tree}, expected {SOURCE_TREE}")
            names = [n for n in git(stage, "ls-files", "-z", capture=True).split("\0") if n]
            files = {n: hashlib.sha256((stage / n).read_bytes()).hexdigest() for n in names}
            shutil.copytree(stage, out, ignore=shutil.ignore_patterns(".git"))
            ledger.parent.mkdir(parents=True, exist_ok=True)
            ledger.write_text(json.dumps(dict(vodka_commit=UPSTREAM, vodka_release_commit=UPSTREAM, upstream_tree=UPSTREAM_TREE, base_source_tree=BASE_SOURCE_TREE, mesh_patch_sha256=MESH_PATCH_SHA256, mesh_source_tree=MESH_SOURCE_TREE, polaris_patch_sha256=POLARIS_PATCH_SHA256, polaris_source_tree=POLARIS_SOURCE_TREE, pager_patch_sha256=PAGER_PATCH_SHA256, pager_source_tree=PAGER_SOURCE_TREE, render_patch_sha256=RENDER_PATCH_SHA256, source_tree=tree, source_files_sha256=files, release_version="0.8.7", candidate=True, production_ready=False), indent=2) + "\n", encoding="utf-8")
            print(f"Vodka 0.7.2 Legacy candidate: {tree} ({len(names)} tracked source files)")
        finally:
            git(repo, "worktree", "remove", "--force", stage)

if __name__ == "__main__":
    main()
