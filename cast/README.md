# Unity cast export

The `CH-01` through `CH-08` directories contain the source files for Brakk, Lyra, Elowen, Gromm, Tilly, Sable, Ulfgar and Mirelle. Each body exports separately from Tavern, Field and Noble. `build_cast.py` regenerates the authored `.wam` sources; it is not required for compilation.

From the WAM checkout with the environment installed, compile each source into its matching `out/CH-xx` directory. For example:

```bash
for source in cast/CH-*/*.wam; do
  id=$(basename "$(dirname "$source")")
  name=$(basename "$source" .wam)
  python -m wam.cli "$source" -o "out/$id/$name" --views front,threequarter --no-viewer || exit 1
done
```

Then stage the complete cast with Blender (tested with 5.2 LTS). Pass the actual Unity Assets destination and an explicit Blender path if it is not on PATH:

```bash
python cast/export_unity.py --blender blender --output "/path/to/Dungeon Diner/Assets/_Project/Art/Characters/Wam"
```

In the Dungeon Diner Unity project, run `Dungeon Diner/Characters/Import WAM Cast (8 characters x 3 outfits)` and `Dungeon Diner/Polish/Build WAM Character Selection (SCN-TITLE)`. Body FBX and garment files stay separate; Unity creates the editable garment meshes, materials, prefab references and tinyNeDO settings. To rebind pin points, select a garment instance parented under its character and use `Dungeon Diner/Cloth/Find Cloth Pin Points (Selected Garment)` in the rest pose. Red garment vertices are candidate pin points, and nearby body skin weights determine which bone each follows.

`python tests/test_cloth.py` checks body preservation, fitting, mirroring, pin masks and the Unity-space export contract.
