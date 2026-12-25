<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Avi-199LH/Avi-199LH/main/dark_mode.svg">
    <img alt="Avinash Pandey GitHub profile" src="https://raw.githubusercontent.com/Avi-199LH/Avi-199LH/main/light_mode.svg">
  </picture>
</p>

---

### Hi, I'm Avinash

I'm a second-year B.Tech Biotechnology student who kept running into the same
thing: the biology is interesting, and the software around it is clumsy. Public
databases hold an enormous amount, and getting an answer out of them usually
means four browser tabs and a lot of copying identifiers by hand.

So I build tools that close those gaps. I'm most interested in bioinformatics,
structural biology and anything where a bit of code saves a lot of repetitive
work.

---

### Omics Structure Platform

**[omics-structure-platform](https://github.com/Avi-199LH/omics-structure-platform)**
· Python · FastAPI · React · TypeScript

One platform that takes a list of genes from an omics experiment and carries it
all the way to a protein structure in 3D, without copying an identifier by hand.

```
gene list → identifier mapping → pathway enrichment → pathway map
          → protein structure → ligand analysis
```

What it actually does:

- **Pathway enrichment** with a hypergeometric test and Benjamini–Hochberg
  correction for multiple testing, against live KEGG data. The background set
  and pathway size limits are explicit parameters, and every stored result
  keeps the counts needed to recompute its own p-value.
- **Interactive pathway maps** drawn from KEGG's own KGML description, with
  your input genes highlighted.
- **Protein structures** from the RCSB PDB and AlphaFold DB in a 3D viewer.
  Measured structures and predicted models are never mixed: they are ranked
  separately, labelled, and coloured differently — predictions by AlphaFold's
  own per-residue confidence.
- **Ligand analysis** via PubChem, with molecular descriptors computed locally
  by RDKit and stamped with the RDKit version that produced them.

It was validated with two controls: 20 known cell-cycle genes rank Cell cycle
first at q = 2.8 × 10⁻³⁴, and 200 randomly chosen genes return **zero**
significant pathways. The second matters more — a tool that finds patterns in
random data is worse than no tool.

186 automated tests. The repository documents its own limitations, including
what it deliberately does not do.

---

### Also here

- **[Sterilization_Defense](https://github.com/Avi-199LH/Sterilization_Defense)**
- **[Personal-Portfolio-](https://github.com/Avi-199LH/Personal-Portfolio-)**
- **[GroCrop_App](https://github.com/Avi-199LH/GroCrop_App)**

---

### Currently

Learning full-stack development properly, and looking for the next biology
problem that is really a tooling problem.

Reach me at the address on the card above, or on
[LinkedIn](https://www.linkedin.com/in/avinash-pandey-95b8b4372).
