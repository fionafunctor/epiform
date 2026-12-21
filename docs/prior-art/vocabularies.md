# Existing vocabularies for what core has to say

*Review of Dec 20, 2026, about 40 minutes, asked for by Jane before the format
of core's entries is decided. It lists what exists and what was checked. It
decides nothing.*

Core has to answer three kinds of question (see `docs/interfaces.md`): which
dataset a file is; which ID set a column draws from; and which Lean definition
stands behind a meaning. The sections below follow the things those answers
have to name.

Each claim is marked **read** (the source page was fetched for this review,
through a summarizing reader), or **recalled** (from memory, not checked).

## 1. Datasets, files, releases, checksums

| Vocabulary | What it offers | Status |
| --- | --- | --- |
| **DCAT 3** (W3C Recommendation, 22 Aug 2024) | `dcat:Dataset` (the abstract thing) versus `dcat:Distribution` (one downloadable form of it). Versions: `dcat:version`, `dcat:hasVersion`, `dcat:previousVersion`, `dcat:hasCurrentVersion`, and `dcat:DatasetSeries`. A checksum on a distribution: `spdx:checksum` with class `spdx:Checksum` (an algorithm and a value). | read; the exact names of the two checksum properties were cut off |
| **PROV-O** (W3C) | Already used in run records (`prov:used`, `prov:wasGeneratedBy`). DCAT builds on it. | in use |

Fit: "GENCODE annotation" as a dataset series, "release 38" as a version, the
`.gtf.gz` file as a distribution with a checksum. This is the part of core
with the most settled outside vocabulary.

## 2. Identifier systems

| Vocabulary | What it offers | Status |
| --- | --- | --- |
| **Bioregistry / identifiers.org**, prefix `ensembl` | A registered prefix and URI forms (`https://identifiers.org/ensembl:ENSG00000139618`, `http://rdf.ebi.ac.uk/resource/ensembl/$1`). The pattern `ENS[FPTG]\d{11}(\.\d+)?` allows an optional version suffix. | read |

Gaps seen: one prefix covers genes, transcripts and proteins together; the
entry has no notion of a *release*, so "transcript IDs of GENCODE 38" has no
name there. GENCODE 38 corresponds to Ensembl 104 and GENCODE 19 to Ensembl 74
(recalled).

## 3. The entities: transcript, gene, and the link between them

| Vocabulary | What it offers | Status |
| --- | --- | --- |
| **Sequence Ontology** | `SO:0000673` transcript: "An RNA synthesized on a DNA or RNA template by an RNA polymerase." `SO:0000704` gene: "A region (or regions) that includes all of the sequence elements necessary to encode a functional transcript." | read (definitions); the relation between the two terms was not shown on the pages read |
| **Biolink Model** | Classes `Transcript`, `Gene`, and an association class `TranscriptToGeneRelationship` (subject a transcript, object a gene). No fixed predicate and no SO or RO mapping on the page. | read |
| **Ensembl RDF** (RDF portal, Ensembl 116) | `terms:EnsemblGene` (`http://rdf.ebi.ac.uk/terms/ensembl/`), `dcterms:identifier` for the ID, SO relations for location. A transcript class and an `SO:transcribed_from` link exist in this model (recalled; the page read did not show them). | read in part |

Note for the Lean side: SO's "transcript" is a kind of molecule (or region),
which matches the `Entity` versus `referenceOf` split in `Quantity/Abundance`:
a GENCODE transcript ID names a reference, and the molecules are copies of it.

## 4. Describing a table and its columns

| Vocabulary | What it offers | Status |
| --- | --- | --- |
| **CSV on the Web** (W3C Recommendation, 17 Dec 2015) | Table metadata in a JSON-LD dialect: `columns` with `name`, `titles`, `datatype`, `required`; `primaryKey`; `foreignKeys` with a `reference` to another table's columns; `propertyUrl`, `valueUrl`, `aboutUrl` to tie a cell to an IRI. | read (first 100,000 characters) |

Fit: `primaryKey` is our key columns; `foreignKeys` is "this column draws
from that set"; `propertyUrl` could carry what a value column measures. It has
no way to say what a value *means as a function of its key*, which is the
part Lean owns.

## 5. Expression values and their units

| Vocabulary | What it offers | Status |
| --- | --- | --- |
| **GA4GH RNAget** | An expression matrix has samples on one axis and features (genes or transcripts) on the other. `units` is a string; the examples are `TPM`, `FPKM`, `counts`, and each server publishes its own list. No field says whether features are genes or transcripts. | read |
| **An ontology term for TPM** | None found in two searches (EFO, STATO, UO, OBI, NCIT named in the query). This is weak evidence: the searches returned no term pages at all. | not found |

## 6. Mapping tables

| Vocabulary | What it offers | Status |
| --- | --- | --- |
| **SSSOM** | A TSV format for mappings: `subject_id`, `predicate_id`, `object_id`, `mapping_justification`, plus set-level metadata (creator, date, license). Made for ontology terms; applies to classes, instances and properties. | read (repository page only) |

Possible relevance: the transcript-to-gene table, and later the
source-published cross-release mappings of spec P9.

## Not looked at

OBI, IAO and STATO for measurements and their data items; EFO; UO and QUDT for
units; MAGE-TAB; Bioschemas and RO-Crate; LinkML; Frictionless Table Schema;
the Human Cell Atlas metadata schema. GA4GH refget and sequence collections
and tximeta are in `prior-art-lean-formal.md`.

## What I could not verify

Every "read" above went through a tool that summarizes pages, so quotations
may be inexact. The Ensembl RDF transcript model and the GENCODE-to-Ensembl
release numbers are from memory. "No TPM term found" is not "no TPM term
exists". Nothing here was tested by writing a core entry with it.

## Sources

- DCAT 3: https://www.w3.org/TR/vocab-dcat/
- Bioregistry, `ensembl`: https://bioregistry.io/ensembl
- Sequence Ontology terms: https://solgenomics.sgn.cornell.edu/cvterm/22596/view , https://flybase.org/reports/SO0000704
- Biolink Model: https://biolink.github.io/biolink-model/TranscriptToGeneRelationship/
- Ensembl RDF: https://rdfportal.github.io/website/dataset/ensembl
- CSV on the Web metadata: https://www.w3.org/TR/tabular-metadata/
- RNAget: https://ga4gh-rnaseq.github.io/schema/docs/index.html
- SSSOM: https://github.com/OBOFoundry/SSSOM
