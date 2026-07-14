# Phase 0 molecular metadata round-trip spike

## Evidence boundary

- Date: 2026-07-14
- Python: 3.12.13
- RDKit: 2026.3.3
- OpenFF Toolkit: 0.18.1
- mBuild: 1.3.1 develop, commit `d251a54562ac1ba276887673ca2d3d567bd366e3`
- CGSmiles: 1.0.3.dev2, commit `48657d6f83047f144533c70787f2f94e59e7e8f5`
- NetworkX: 3.6.1
- NumPy: 2.2.6
- Interpreter: `/projects/jola3134/software/anaconda/envs/mosdef/bin/python`
- Fixed seed: `20260714`

Run from the repository root:

```bash
/projects/jola3134/software/anaconda/envs/mosdef/bin/python examples/smoke/stage0_metadata_roundtrip.py
```

The standalone smoke script uses an explicit-H, charged, tetrahedral and E/Z
stereochemical RDKit molecule with one deterministic 3D conformer. It assigns
stable PolyGraph-like atom IDs as ordinary atom properties, never atom map
numbers. PDB and SDF files exist only inside a `TemporaryDirectory`; the script
leaves no persistent output.

## Preservation matrix

| Projection | Preserved by the tested path | Lost, changed, or outside authority |
| --- | --- | --- |
| PDB write/read | Canonical atom order, elements, explicit H, coordinates to 0.001 A precision, formal charge, atom name, residue name/number, chain, insertion code, occupancy, temperature factor, hetero flag | Writer renumbers atom serials; ordinary atom properties and stereo tags are lost; PDB/CONECT is not bond-order authority |
| SDF write/read | Element/connectivity/bond order, canonical atom order, formal charge, tetrahedral and E/Z stereo, explicit H, coordinates to mol-block precision, stable IDs and partial charges through RDKit atom property lists | `AtomPDBResidueInfo` is not represented |
| OpenFF from RDKit | Atom/bond order, conformer, formal and partial charges, tetrahedral and E/Z stereo, atom names, residue name/number, chain and insertion-code metadata | Arbitrary RDKit atom properties, PDB serial/occupancy/temp-factor/hetero fields; PolyGraph IDs require canonical-index reapplication |
| mBuild `to_rdkit(embed=False)` | Particle iteration to RDKit atom order, elements, connectivity and bond orders | Coordinates/conformer, formal charge, stereo, particle names and custom metadata |
| CGSmiles `networkx_to_rdkit` | Graph insertion order, element, charge, connectivity and bond order | Coordinates, tetrahedral/E/Z annotations, atom names, mapping/provenance and custom metadata |

## Recommended architecture

Maintain one deterministic `AtomRecord` table and one canonical RDKit `Mol`.
The immutable `AssemblyPlan` and CGSmiles resolution are chemistry and
provenance authority; mBuild is geometry authority. SDF is a chemistry
projection, PDB is a residue-visualization projection, and JSON is the complete
metadata authority. No exchange file or dependency-native mutable object should
silently become identity authority.

Export must follow these rules:

- Copy mBuild coordinates through an explicit stable mapping and convert nm to
  angstrom.
- Populate RDKit chemistry, bond orders, stereo, formal/partial charge and
  complete `AtomPDBResidueInfo` explicitly from the authoritative records.
- Clone the same canonical RDKit atom order for every writer; never allow a
  format-specific rebuild to choose atom order.
- Create RDKit SDF atom property lists for stable atom IDs and partial charges.
- Write JSON with every index/identity map, complete metadata and an explicit
  per-projection loss report.
- After RDKit-to-OpenFF conversion, add the default chain and residue hierarchy
  schemes and reapply unsupported PolyGraph metadata by canonical index.
- Never encode stable atom IDs as atom map numbers: atom maps participate in
  chemistry serialization and stereochemical handling.

## Known defects and risks

- Installed mBuild's converter creates atoms and bonds but drops source
  coordinates when `embed=False`, formal charge, stereo, particle names and
  custom metadata.
- Installed CGSmiles `networkx_to_rdkit` copies only element, charge and bond
  order, and emits RDKit atoms in graph insertion order. Although resolved
  graphs contain `rs_isomer`, `ez_isomer`, `atomname` and `mapping` data, the
  converter does not transfer those fields or coordinates.
- Installed `cgsmiles.rdkit.rdkit_to_networkx` has an undefined `idx` variable
  in its conformer branch (`conf.GetAtomPosition(idx)`). The smoke script does
  not invoke that known broken path.
- PDB reload must set `proximityBonding=False`; otherwise coordinates can create
  inferred bonds unrelated to the authoritative graph. PDB coordinate
  precision is 0.001 A, serials are rewritten, and PDB/CONECT bond order is
  lossy, so PDB must not be used as chemistry authority.
- SDF atom properties do not round-trip automatically. Stable IDs and partial
  charges survive only because the writer creates atom property lists and the
  reader processes them.
- OpenFF imports the supported PDB residue subset but not arbitrary RDKit atom
  properties or all PDB fields. Canonical-index sidecar reapplication is a
  required operation, not a fallback heuristic.

## Proposed records

`AtomRecord` should be an immutable row with, at minimum:

- `stable_atom_id`, `canonical_index`, atomic number/element, isotope, formal
  charge, partial charge, aromaticity and stereochemistry;
- atom name plus residue name/number, chain ID, insertion code, occupancy,
  temperature factor and hetero flag;
- assembly instance ID, template/fragment ID, source local atom ID, CGSmiles
  mapping/provenance and mBuild particle index;
- optional source annotations and an explicit coordinate index, with coordinate
  units kept on the owning array rather than inferred per row.

`BuildResult` should contain the immutable `AssemblyPlan`, ordered
`AtomRecord` rows, canonical RDKit `Mol`, mBuild compound/geometry, coordinates
with units, and bijective maps among plan endpoints, resolved CGSmiles nodes,
mBuild particles and canonical RDKit indices. It should also carry validation
results, dependency/version provenance, deterministic seed/configuration and a
machine-readable export loss report. JSON serialization of this result is the
complete round-trip contract; PDB and SDF are declared projections of it.
