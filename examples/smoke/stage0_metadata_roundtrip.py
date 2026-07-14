#!/usr/bin/env python3
"""Phase 0 evidence for molecular metadata round trips and projections."""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

import mbuild as mb
import numpy as np
from cgsmiles import MoleculeResolver
from cgsmiles.rdkit import networkx_to_rdkit
from openff.toolkit import Molecule
from openff.units import unit
from rdkit import Chem
from rdkit.Chem import AllChem


SEED = 20260714
SMILES = "F[C@H](Cl)/C=C/[NH3+]"
ATOM_ID_PROPERTY = "polygraph_atom_id"
PARTIAL_CHARGE_PROPERTY = "PartialCharge"
SDF_COORDINATE_TOLERANCE = 6e-5  # V3000 is not requested; V2000 writes 4 decimals.
PDB_COORDINATE_TOLERANCE = 6e-4  # PDB coordinates are written to 3 decimals.


def canonical_order(molecule: Chem.Mol) -> Chem.Mol:
    """Renumber once, before attaching index-keyed records or making projections."""
    ranks = Chem.CanonicalRankAtoms(
        molecule,
        breakTies=True,
        includeChirality=True,
        includeIsotopes=True,
        includeAtomMaps=False,
    )
    order = sorted(range(molecule.GetNumAtoms()), key=lambda index: ranks[index])
    return Chem.RenumberAtoms(molecule, order)


def atom_name(symbol: str, index: int) -> str:
    return f" {symbol}{index + 1:02d}" if len(symbol) == 1 else f"{symbol.upper()}{index + 1:02d}"


def build_canonical_molecule() -> tuple[Chem.Mol, tuple[str, ...], np.ndarray]:
    molecule = Chem.MolFromSmiles(SMILES)
    assert molecule is not None
    molecule = canonical_order(Chem.AddHs(molecule))
    assert molecule.GetNumAtoms() == 12
    assert AllChem.EmbedMolecule(molecule, randomSeed=SEED) == 0
    AllChem.MMFFOptimizeMolecule(molecule, maxIters=200)
    Chem.AssignStereochemistry(molecule, cleanIt=True, force=True)

    atom_ids = tuple(f"PG-{index + 1:04d}" for index in range(molecule.GetNumAtoms()))
    partial_charges = np.linspace(-0.11, 0.11, molecule.GetNumAtoms())
    charged_index = next(
        atom.GetIdx() for atom in molecule.GetAtoms() if atom.GetFormalCharge() == 1
    )
    partial_charges[charged_index] += 1.0
    assert np.isclose(partial_charges.sum(), 1.0)

    split = molecule.GetNumAtoms() // 2
    for index, atom in enumerate(molecule.GetAtoms()):
        atom.SetProp(ATOM_ID_PROPERTY, atom_ids[index])
        atom.SetDoubleProp(PARTIAL_CHARGE_PROPERTY, float(partial_charges[index]))
        first_residue = index < split
        info = Chem.AtomPDBResidueInfo(
            atom_name(atom.GetSymbol(), index),
            101 + index,
            " ",
            "MOL" if first_residue else "CAP",
            7 if first_residue else 8,
            "A" if first_residue else "B",
            " " if first_residue else "I",
            0.75 + index / 100.0,
            20.0 + index,
            True,
            0,
            1 if first_residue else 2,
            "HETATM",
        )
        atom.SetMonomerInfo(info)

    assert all(atom.GetAtomMapNum() == 0 for atom in molecule.GetAtoms())
    assert sum(atom.GetFormalCharge() for atom in molecule.GetAtoms()) == 1
    assert tetrahedral_stereo(molecule) == ((10, "R"),)
    assert len(double_bond_stereo(molecule)) == 1
    assert double_bond_stereo(molecule)[0][1] == "STEREOE"
    assert molecule.GetNumConformers() == 1
    return molecule, atom_ids, partial_charges


def coordinates(molecule: Chem.Mol) -> np.ndarray:
    return np.asarray(molecule.GetConformer().GetPositions(), dtype=float)


def ordered_elements(molecule: Chem.Mol) -> tuple[str, ...]:
    return tuple(atom.GetSymbol() for atom in molecule.GetAtoms())


def ordered_formal_charges(molecule: Chem.Mol) -> tuple[int, ...]:
    return tuple(atom.GetFormalCharge() for atom in molecule.GetAtoms())


def ordered_bonds(molecule: Chem.Mol) -> tuple[tuple[int, int, float], ...]:
    return tuple(
        sorted(
            (
                min(bond.GetBeginAtomIdx(), bond.GetEndAtomIdx()),
                max(bond.GetBeginAtomIdx(), bond.GetEndAtomIdx()),
                bond.GetBondTypeAsDouble(),
            )
            for bond in molecule.GetBonds()
        )
    )


def tetrahedral_stereo(molecule: Chem.Mol) -> tuple[tuple[int, str], ...]:
    Chem.AssignStereochemistry(molecule, cleanIt=True, force=True)
    return tuple(
        (atom.GetIdx(), atom.GetProp("_CIPCode"))
        for atom in molecule.GetAtoms()
        if atom.HasProp("_CIPCode")
    )


def double_bond_stereo(molecule: Chem.Mol) -> tuple[tuple[int, str], ...]:
    return tuple(
        (bond.GetIdx(), str(bond.GetStereo()))
        for bond in molecule.GetBonds()
        if bond.GetStereo() != Chem.BondStereo.STEREONONE
    )


def assert_ordered_graph(reference: Chem.Mol, observed: Chem.Mol) -> None:
    assert observed.GetNumAtoms() == reference.GetNumAtoms()
    assert ordered_elements(observed) == ordered_elements(reference)
    assert ordered_formal_charges(observed) == ordered_formal_charges(reference)
    assert ordered_bonds(observed) == ordered_bonds(reference)


def assert_pdb_info(reference: Chem.Mol, observed: Chem.Mol) -> None:
    for expected_atom, actual_atom in zip(reference.GetAtoms(), observed.GetAtoms()):
        expected = expected_atom.GetPDBResidueInfo()
        actual = actual_atom.GetPDBResidueInfo()
        assert expected is not None and actual is not None
        assert actual.GetName() == expected.GetName()
        assert actual.GetResidueName() == expected.GetResidueName()
        assert actual.GetResidueNumber() == expected.GetResidueNumber()
        assert actual.GetChainId() == expected.GetChainId()
        assert actual.GetInsertionCode() == expected.GetInsertionCode()
        assert actual.GetAltLoc() == expected.GetAltLoc()
        assert np.isclose(actual.GetOccupancy(), expected.GetOccupancy(), atol=0.005)
        assert np.isclose(actual.GetTempFactor(), expected.GetTempFactor(), atol=0.005)
        assert actual.GetIsHeteroAtom() == expected.GetIsHeteroAtom()


def prove_sdf(
    canonical: Chem.Mol,
    atom_ids: tuple[str, ...],
    partial_charges: np.ndarray,
    directory: Path,
) -> str:
    output = directory / "metadata.sdf"
    projection = Chem.Mol(canonical)
    Chem.CreateAtomStringPropertyList(projection, ATOM_ID_PROPERTY)
    Chem.CreateAtomDoublePropertyList(projection, PARTIAL_CHARGE_PROPERTY)
    writer = Chem.SDWriter(str(output))
    writer.write(projection)
    writer.close()

    supplier = Chem.SDMolSupplier(str(output), removeHs=False, sanitize=True)
    supplier.SetProcessPropertyLists(True)
    restored = supplier[0]
    assert restored is not None
    assert_ordered_graph(canonical, restored)
    assert tetrahedral_stereo(restored) == tetrahedral_stereo(canonical)
    assert double_bond_stereo(restored) == double_bond_stereo(canonical)
    assert np.allclose(
        coordinates(restored),
        coordinates(canonical),
        rtol=0.0,
        atol=SDF_COORDINATE_TOLERANCE,
    )
    assert tuple(atom.GetProp(ATOM_ID_PROPERTY) for atom in restored.GetAtoms()) == atom_ids
    assert np.allclose(
        [atom.GetDoubleProp(PARTIAL_CHARGE_PROPERTY) for atom in restored.GetAtoms()],
        partial_charges,
        rtol=0.0,
        atol=1e-12,
    )
    assert all(atom.GetPDBResidueInfo() is None for atom in restored.GetAtoms())
    return "PASS SDF chemistry/order/stereo/charge/coordinates/atom-lists=preserved pdb-info=lost"


def prove_pdb(canonical: Chem.Mol, directory: Path) -> str:
    output = directory / "metadata.pdb"
    Chem.MolToPDBFile(Chem.Mol(canonical), str(output))
    restored = Chem.MolFromPDBFile(
        str(output),
        sanitize=True,
        removeHs=False,
        proximityBonding=False,
    )
    assert restored is not None
    assert restored.GetNumAtoms() == canonical.GetNumAtoms()
    assert ordered_elements(restored) == ordered_elements(canonical)
    assert np.allclose(
        coordinates(restored),
        coordinates(canonical),
        rtol=0.0,
        atol=PDB_COORDINATE_TOLERANCE,
    )
    assert_pdb_info(canonical, restored)
    assert tuple(
        atom.GetPDBResidueInfo().GetSerialNumber() for atom in restored.GetAtoms()
    ) == tuple(range(1, restored.GetNumAtoms() + 1))
    assert tuple(
        atom.GetPDBResidueInfo().GetSerialNumber() for atom in canonical.GetAtoms()
    ) == tuple(range(101, 101 + canonical.GetNumAtoms()))
    assert all(not atom.HasProp(ATOM_ID_PROPERTY) for atom in restored.GetAtoms())
    assert all(not atom.HasProp(PARTIAL_CHARGE_PROPERTY) for atom in restored.GetAtoms())
    assert tetrahedral_stereo(restored) == ()
    assert double_bond_stereo(restored) == ()
    assert ordered_formal_charges(restored) == ordered_formal_charges(canonical)
    # PDB CONECT records are deliberately not compared as chemical bond-order evidence.
    return "PASS PDB order/elements/coordinates/residue-fields/formal-charge=preserved serials=renumbered atom-props/stereo=lost"


def prove_openff(
    canonical: Chem.Mol,
    atom_ids: tuple[str, ...],
    partial_charges: np.ndarray,
) -> str:
    molecule = Molecule.from_rdkit(
        Chem.Mol(canonical),
        hydrogens_are_explicit=True,
    )
    assert molecule.n_atoms == canonical.GetNumAtoms()
    assert molecule.n_bonds == canonical.GetNumBonds()
    assert len(molecule.conformers) == 1
    assert np.allclose(
        molecule.conformers[0].m_as(unit.angstrom),
        coordinates(canonical),
        rtol=0.0,
        atol=1e-12,
    )
    assert tuple(
        int(atom.formal_charge.m_as(unit.elementary_charge)) for atom in molecule.atoms
    ) == ordered_formal_charges(canonical)
    assert tuple(
        (index, atom.stereochemistry)
        for index, atom in enumerate(molecule.atoms)
        if atom.stereochemistry is not None
    ) == tuple((index, code) for index, code in tetrahedral_stereo(canonical))
    assert tuple(
        bond.stereochemistry
        for bond in molecule.bonds
        if bond.stereochemistry is not None
    ) == ("E",)
    assert tuple(atom.name for atom in molecule.atoms) == tuple(
        atom.GetPDBResidueInfo().GetName().strip() for atom in canonical.GetAtoms()
    )
    for rd_atom, off_atom in zip(canonical.GetAtoms(), molecule.atoms):
        info = rd_atom.GetPDBResidueInfo()
        assert off_atom.metadata["residue_name"] == info.GetResidueName()
        assert off_atom.metadata["residue_number"] == info.GetResidueNumber()
        assert off_atom.metadata["chain_id"] == info.GetChainId()
        assert off_atom.metadata["insertion_code"] == info.GetInsertionCode()
        assert ATOM_ID_PROPERTY not in off_atom.metadata
    assert np.allclose(
        molecule.partial_charges.m_as(unit.elementary_charge),
        partial_charges,
        rtol=0.0,
        atol=1e-12,
    )

    # OpenFF does not import arbitrary RDKit atom properties; the AtomRecord
    # sidecar must reapply them through the known canonical index mapping.
    for index, atom in enumerate(molecule.atoms):
        atom.metadata[ATOM_ID_PROPERTY] = atom_ids[index]
    assert tuple(atom.metadata[ATOM_ID_PROPERTY] for atom in molecule.atoms) == atom_ids

    molecule.add_default_hierarchy_schemes()
    assert len(list(molecule.chains)) == 2
    assert len(list(molecule.residues)) == 2
    assert sorted(sum(1 for _ in element.atoms) for element in molecule.chains) == [
        6,
        6,
    ]
    assert sorted(sum(1 for _ in element.atoms) for element in molecule.residues) == [
        6,
        6,
    ]
    return "PASS OpenFF conformer/formal-charge/stereo/names/residue-hierarchy=preserved polygraph-ids=reapplied-by-index"


def prove_mbuild(canonical: Chem.Mol, atom_ids: tuple[str, ...]) -> str:
    compound = mb.Compound(name="metadata-roundtrip")
    particles = []
    expected_positions_nm = coordinates(canonical) / 10.0
    for index, atom in enumerate(canonical.GetAtoms()):
        info = atom.GetPDBResidueInfo()
        particle = mb.Compound(
            name=info.GetName().strip(),
            element=atom.GetSymbol(),
            pos=expected_positions_nm[index],
            charge=atom.GetFormalCharge(),
        )
        particle.polygraph_atom_id = atom_ids[index]
        particle.residue_name = info.GetResidueName()
        compound.add(particle, label=f"atom-{index}")
        particles.append(particle)
    for bond in canonical.GetBonds():
        compound.add_bond(
            (particles[bond.GetBeginAtomIdx()], particles[bond.GetEndAtomIdx()]),
            bond_order=bond.GetBondTypeAsDouble(),
        )

    assert list(compound.particles()) == particles
    assert np.allclose(compound.xyz, expected_positions_nm, rtol=0.0, atol=1e-12)
    restored = compound.to_rdkit(embed=False)
    assert restored.GetNumConformers() == 0
    assert ordered_elements(restored) == ordered_elements(canonical)
    assert ordered_bonds(restored) == ordered_bonds(canonical)
    assert ordered_formal_charges(restored) == (0,) * restored.GetNumAtoms()
    assert tetrahedral_stereo(restored) == ()
    assert double_bond_stereo(restored) == ()
    assert tuple(atom.GetProp("atomLabel") for atom in restored.GetAtoms()) == tuple(
        f"{symbol}:{index}" for index, symbol in enumerate(ordered_elements(canonical))
    )
    assert all(not atom.HasProp("_Name") for atom in restored.GetAtoms())
    assert tuple(atom.GetProp("atomLabel") for atom in restored.GetAtoms()) != tuple(
        particle.name for particle in particles
    )
    assert all(not atom.HasProp(ATOM_ID_PROPERTY) for atom in restored.GetAtoms())
    assert all(atom.GetPDBResidueInfo() is None for atom in restored.GetAtoms())
    return "PASS mBuild elements/connectivity/order/iteration=preserved conformer/formal-charge/stereo/names/metadata=lost"


def prove_cgsmiles() -> str:
    resolver = MoleculeResolver.from_string(
        "{[#UNIT]}.{#UNIT=F[C@H](Cl)/C=C/[NH3+]}"
    )
    _, resolved = resolver.resolve()
    assert len(resolved) == 12
    assert any("rs_isomer" in data for _, data in resolved.nodes(data=True))
    assert any("ez_isomer" in data for _, data in resolved.nodes(data=True))
    assert any("mapping" in data for _, data in resolved.nodes(data=True))
    for index, (_, data) in enumerate(resolved.nodes(data=True)):
        data[ATOM_ID_PROPERTY] = f"CG-{index + 1:04d}"
        data["position"] = np.array([index, index + 1, index + 2], dtype=float)

    restored = networkx_to_rdkit(resolved)
    assert restored.GetNumConformers() == 0
    assert ordered_elements(restored) == tuple(
        data["element"] for _, data in resolved.nodes(data=True)
    )
    assert ordered_formal_charges(restored) == tuple(
        data.get("charge", 0) for _, data in resolved.nodes(data=True)
    )
    assert ordered_bonds(restored) == tuple(
        sorted(
            (min(left, right), max(left, right), float(data.get("order", 1)))
            for left, right, data in resolved.edges(data=True)
        )
    )
    assert tetrahedral_stereo(restored) == ()
    assert double_bond_stereo(restored) == ()
    assert all(not atom.HasProp(ATOM_ID_PROPERTY) for atom in restored.GetAtoms())
    assert all(not atom.HasProp("mapping") for atom in restored.GetAtoms())
    return "PASS CGSmiles element/charge/order/insertion-order=preserved coordinates/stereo/provenance=lost"


def main() -> int:
    np.random.seed(SEED)
    canonical, atom_ids, partial_charges = build_canonical_molecule()
    with TemporaryDirectory(prefix="polygraph-metadata-") as temporary:
        directory = Path(temporary)
        results = (
            prove_cgsmiles(),
            prove_mbuild(canonical, atom_ids),
            prove_openff(canonical, atom_ids, partial_charges),
            prove_pdb(canonical, directory),
            prove_sdf(canonical, atom_ids, partial_charges, directory),
        )
        assert sorted(directory.iterdir()) == [
            directory / "metadata.pdb",
            directory / "metadata.sdf",
        ]

    print(f"Phase 0 metadata round-trip spike (seed={SEED})")
    print("\n".join(sorted(results)))
    print("Metadata round-trip spike: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
