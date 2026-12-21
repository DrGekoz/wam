"""Export the compiled WAM cast into the Unity project.

For each character:
  * convert the skinned body glTF to FBX (Blender headless),
  * copy the body FBX and every outfit's cloth manifest into
    Dungeon Diner/Assets/_Project/Art/Characters/Wam/CH-0N/

The Unity editor script (WamCastImporter) then builds the garment meshes,
materials, cloth prefabs and the cast database from those files.

Run with --output PATH and optionally --blender PATH.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out"
SCRIPT = ROOT / "scripts" / "gltf_to_fbx.py"

CAST = [("CH-01", "brakk"), ("CH-02", "lyra"), ("CH-03", "elowen"),
        ("CH-04", "gromm"), ("CH-05", "tilly"), ("CH-06", "sable"),
        ("CH-07", "ulfgar"), ("CH-08", "mirelle")]


def export(compiled: Path, dest: Path, blender: str) -> None:
    outfits = ("tavern", "field", "noble")
    jobs = []
    for cid, name in CAST:
        src = compiled / cid
        files = [src / f"{name}.gltf", src / f"{name}_cast.json",
                 *[src / f"{name}_outfit_{outfit}.json" for outfit in outfits]]
        for path in files:
            if not path.is_file():
                raise FileNotFoundError(f"Compile the full cast first; missing {path}")
        jobs.append((cid, *files))

    # Stage all Blender outputs before touching Unity's watched Assets folder.
    with TemporaryDirectory(prefix="wam-cast-") as temp:
        stage = Path(temp)
        for cid, gltf, cast, *garments in jobs:
            target = stage / str(cid)
            target.mkdir()
            stem = str(cid).replace("-", "")
            fbx = target / f"{stem}_body.fbx"
            subprocess.run([blender, "--background", "--python-exit-code", "1", "--python",
                            str(SCRIPT), "--", str(gltf.resolve()), str(fbx)], check=True)
            if not fbx.is_file() or fbx.stat().st_size < 128:
                raise RuntimeError(f"Blender did not write {fbx.name}")
            shutil.copyfile(cast, target / f"{stem}_cast.json")
            for garment in garments:
                shutil.copyfile(garment, target / garment.name)
        for cid, _ in CAST:
            shutil.copytree(stage / cid, dest / cid, dirs_exist_ok=True)
    print(f"Staged {len(CAST)} bodies and {len(CAST) * len(outfits)} outfits in {dest}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Destination Wam asset directory")
    parser.add_argument("--compiled", type=Path, default=OUT, help="Root containing CH-01 through CH-08 compiled files")
    parser.add_argument("--blender", default="blender", help="Blender executable name or full path")
    args = parser.parse_args()
    export(args.compiled, args.output, args.blender)


if __name__ == "__main__":
    main()
