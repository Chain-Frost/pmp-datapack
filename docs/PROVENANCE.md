# Source and attribution register

Every runtime resource links one or more stable source IDs to local notices and binds its original source SHA-256, edition and exact locator. The register below records admission status at bootstrap. The manifest carries the resource-level decisions when an individual resource enters the datapack.

| Source family | Proposed preparation | Public disposition |
| --- | --- | --- |
| Fictional signal fixture | Four invented sample pairs, deterministic CSV-to-JSON preparation | Synthetic test use under the accompanying permission |
| BoM Generalised Short-Duration Method | Numeric tables, curves and spatial templates | Owner cleared the discussed prepared resources in #3; retain actual source terms and per-resource admission/verification evidence. |
| BoM Generalised Tropical Storm Method and grids | Numerical data, zone vectors and native-cell adjustment grids | Owner cleared the discussed prepared resources in #3; retain actual product and sponsoring-agency terms and verification evidence. |
| BoM Generalised Southeast Australia Method | October 2006 native EPW/modified TAF, seasonal depth nodes and design AVM patterns | Shared annual EPW and method-zone payloads admitted in public.3; six additional prepared payloads have owner-confirmed commercial-use and onward-distribution clearance (4 December 2026), subject to actual source conditions. The [staged public.4 candidate](GSAM_PREPARATION.md#staged-public4-candidate-5-december-2026) passed offline Windows Python 3.11 distribution acceptance. Independent package review is coordinated through Datapack #16. The existing local.gsam.1 profiles retain their historical authorised-local admission. |
| ARR Data Hub temporal patterns (`2016_v2`) | Point and areal pattern and AllStats Parquet tables | [CC BY 4.0 source notice](ARR_TEMPORAL_PATTERN_SOURCE_NOTICE.md); all 32 observed archives independently prepared and locally installed. Public admission and production consumer qualification remain pending ([#17](https://github.com/Chain-Frost/pmp-datapack/issues/17#issuecomment-7439427121)). |

## Preparing an admission record

Record the publisher and rightsholder, official product URL, title, edition, accountable acquisition/version reference, original filename and SHA-256. Keep receipts and restricted evidence in authorised storage. In public metadata use a permitted acquisition reference and a verification record suitable for public access.

For each source, include the exact applicable original copyright, licence terms or permission and disclaimer in a local notice. Add BoM attribution with the title, publisher and locator. Clearly identify the prepared representation as project-produced and identify the type and limitations of preparation. The notice index points to all source notices. Use the prepared-data grant that covers the intended use, recipients and storage arrangement.

The resource record names the operator, procedure/tool and version, exact source locator, units, precision, uncertainty, CRS where relevant, coverage and interpolation policy. A separate reviewer signs the validation result and records the tolerance, discrepancies and correction history. Preserve authorised originals byte-for-byte for replay. Use the identical prepared schemas for local-only work and record a distinct rights decision. Hold items with unresolved explicit rights or scientific verification outside public Git, artifacts and releases.

[Toolkit source admission #3](https://github.com/Chain-Frost/pmp-toolkit/issues/3) · [Toolkit attribution specification](https://github.com/Chain-Frost/pmp-toolkit/blob/f8839ce4f5f692a158b663c870d59e3b13885b6c/docs/DATA_NOTICES.md) · [BoM design rainfall source index](https://www.bom.gov.au/water/designRainfalls/) · [BoM copyright](https://www.bom.gov.au/copyright)


## Delivered folder source directory

The [29 November 2026 owner decision](https://github.com/Chain-Frost/pmp-toolkit/issues/3#issuecomment-7254376356)
requires original copyright information and links to the original unmodified
data in every independently distributed Datapack folder. Use the existing
v1 layout, with `THIRD_PARTY_NOTICES.md` at the profile root and the actual
source-specific copyright, licence and applicable disclaimer files under
`notices/`. The index links directly to those locally delivered files and
to each original publisher source page or download, with edition, original
filename/archive member, source digest, prepared resource path/layer and
exact source locator. A GitHub-only notice or generic unrelated homepage
is not sufficient. Where the publisher offers an archive rather than a
direct member download, name the exact archive member and use the official
archive page. Do not copy original archives into the Datapack merely to
satisfy this requirement.

Use the publisher's actual original terms and retain their complete text
in each source notice as applicable. The owner decision is a project
clearance record, not a replacement publisher licence. Review source links
and actual notice contents independently before release. A structural
check cannot establish legal authority or that an HTTPS link is still live.

For a **new, unsealed** staging profile, populate the v1 manifest with the
reviewed source metadata, complete source notices and their hashes, and
the explicit [transformation records](#dataset-transformation-records). Include
a provisional notice index file and its digest. Generate the deterministic
source directory to a new output file:

```text
python -m tools.preparation.source_notices STAGED NEW_NOTICE_INDEX
```

Review the original-source URLs and source-specific notices. Copy the
generated bytes to `STAGED/THIRD_PARTY_NOTICES.md` and bind its new SHA-256
and size in the new manifest **before** review and pinning. The public pack
builder requires an exact match to this generated index and verifies the
notice file identities. No change to the v1 runtime schema or installed
paths is needed. The source notice files remain unchanged; the index is
a directory, not a substitute for original copyright information. Existing
immutable private and synthetic builds retain their identity and remain
reproducible. Generate the index for new local candidates too; do not
rewrite a previously pinned profile to retrofit it.


## Dataset transformation records

The owner requires every distributed prepared resource to explain what
has changed and what remains unchanged relative to the original. The
root notice index presents a concise summary and a link to the detailed,
locally delivered verification document. Do not infer that values are
unchanged simply because the preparation is labelled lossless conversion.

Use the existing manifest verification evidence file, with one section per
resource (including separate sections for layers or resources sharing a
document). Bind the file bytes in the manifest. A section has this format
(the following is a fictional example; replace the ID and descriptions):

```markdown
## Transformation: synthetic.signal

- Preparation steps: Read invented CSV columns and write JSON arrays.
- Value treatment: unchanged
- Values and precision: All integer values copied exactly; no rounding.
- Structure and metadata: CSV columns represented as JSON arrays.
- Preserved: Source row order and all values.
```

Each required field is a single nonblank line. Use exactly one level-two
ATX heading per resource and one instance of each field. The parser accepts
zero to three leading spaces, horizontal whitespace after heading/list
markers, optional closing heading hashes, and the unordered-list markers
`-`, `+` and `*`. These forms are normalised only for interpretation and
duplicate detection; the original evidence bytes and their bound hash are
never rewritten. Duplicate records or fields are refused even when their
values agree or their Markdown forms differ.

Put detailed methods, numerical comparisons, tolerances, checksums, plots,
and explanations under a separate level-one or level-two heading in the
same verification document. Within a transformation record, unknown fields,
continuation text, nested headings, ordered/quoted lists, emphasis around
field names and other unsupported syntax are refused, rather than silently
discarded. A transformation heading inside a code example or written as a
Setext/quoted heading is also refused. Do not include template records in
the bound evidence document. Use plain-text section headings: inline Markdown,
HTML tags and character entities in other headings are refused because they
can disguise another transformation record. The five reserved field labels
must occur inside a transformation record, not in a later narrative section.
This also applies when those labels use emphasis, code spans, links, HTML
or character entities, or appear in an ordered/quoted list or code example.
Soft-wrapped labels, HTML line breaks and table cells are covered by the
same refusal policy; do not restate reserved labels as structured fields
in later narrative evidence.
The detector only refuses these aliases; it never uses them to infer a
field value. Ordinary narrative links and inline formatting remain allowed
outside transformation records when they do not disguise reserved fields.
Multiple real resource records may share one
document, with each record independently complete. Value treatment must be one of
`unchanged`, `changed`, `reconstructed`, `mixed`, or
`not-applicable`. Explain the classification, including any limits of
available original data. Use `unchanged` only with evidence of numerical
preservation; `not-applicable` is for a genuinely nonnumeric resource,
not an absence of validation.

The record must cover applicable operations: extraction/digitisation,
unit conversion, rounding, normalization, corrections, omitted or
reconstructed entries, compression, storage type, coordinate or geometry
changes, CRS assignment versus reprojection, grid registration and
NoData handling. Distinguish operations applied in preparation from
interpolation or adjustments performed only during calculations. State
explicitly when an applicable operation was not performed. Use the
manifest's tool/version, precision, units, CRS, coverage, interpolation,
uncertainty and verification tolerance/known limitations fields; the
index includes these with the prepared-file digest. Preserve the original
source notices separately, without editing their copyright text.

Reuse the existing reviewed preparation receipts; do not repeat source
digitisation or conversion just to write the disclosure. For example,
the verified native GeoTIFF preparation is a format/CRS metadata change
with native values, masks and registration preserved; chart-derived
data must describe digitisation/approximation, not claim exact original
values. Temporal pattern normalization must identify any changes to
percentages and their rationale. A policy-only interpolation candidate
must distinguish unchanged stored source nodes from changed calculation
policy. Explain the actual resource-specific evidence rather than applying
these examples indiscriminately.

Public packaging refuses absent, ambiguous, incomplete or stale
transformation summaries and verifies the bound evidence file bytes.
The generator does not establish whether statements are scientifically
correct; independent review of the actual source and comparisons remains
required. Existing installed/private versions are not changed. Add
these records before building a new profile and rebind the index/evidence
hashes before pinning. No manifest schema or runtime dependency changes.
