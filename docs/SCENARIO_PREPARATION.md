# WP13 scenario-table preparation

This is a development-only producer for the scenario contracts from
[Toolkit PR #47](https://github.com/Chain-Frost/pmp-toolkit/pull/47).
It does not acquire source data, infer rights, digitise charts, calculate PMP
or admit a pack. No publisher values are in the tool or its tests.

Use a UTF-8 CSV containing the already reviewed exact source values with
the following headers, and preserve that CSV privately with its original
source, precision evidence and independent cell comparison.

| Kind | CSV header | Toolkit resource / schema / units |
| --- | --- | --- |
| rates | duration_s,lower,central,upper | arr.climate.rainfall-rates / arr.climate.rainfall-rates-v1 / %/degC |
| projections | ssp,start_year,end_year,lower_c,central_c,upper_c | arr.climate.global-warming / arr.climate.global-warming-v1 / degC |
| monthly | month,moisture_percent | gsdm.monthly-moisture / gsdm.monthly-moisture-v1 / % |
| loss-rates | Exact Table 1.6.3 CSV header in Ryan Tools #370 (see below) | Proposed arr.climate.loss-rates / arr.climate.loss-rates-v1 / %/degC |

Rates require ten exact ordered duration classes, including the one-hour
and 24-hour bands. Projection rows require the four SSPs and three horizon
periods from ARR Table 1.6.2. Output order is pathway then horizon; reference
period is 1961–1990. Monthly rows require April through November, ordered.
Numeric tokens must be finite nonnegative decimals whose shortest binary64
round-trip decimal equals the source value. Bounds must remain ordered;
no invented cells, rounding or interpolation. The existing private Figure 7
digitisation should be reused, not repeated.

For each table run:

```text
python -m tools.preparation.scenario_tables KIND ORIGINAL ORIGINAL_SHA256 REVIEWED_CSV CSV_SHA256 OUTPUT_JSON
```

The command checks both exact input byte hashes, refuses existing output
paths, writes deterministic Toolkit-compatible JSON, and prints its digest.
It never changes source bytes. A matched hash is not an independent comparison
of the transcription with the original. Keep both input identities,
source-cell locators, original precision, notice, rights and independent
review alongside the prepared output. The existing build_pack and v1
manifest machinery remains unchanged.

Propose separate climate-rate, climate-projection and GSDM-seasonal profiles
to keep independent source rights dispositions and admission distinct.
Agree immutable profile membership/version with #6 and #24 before assembly.
Do not add these resources to an already-pinned pack version or alter the
existing initial-profile preflight catalogue; use the existing general v1
pack builder and Toolkit decoder for new proposed profiles. Do not publish
source payloads or claim scientific approval based on structural checks.

Primary source: ARR Book 1 v4.2 Tables 1.6.1, 1.6.5 and 1.6.2, printed
pp. 165, 174 and 166; CC BY 4.0 except marked material, attribution
© Commonwealth of Australia (Geoscience Australia) 2019. Table 1.6.2 adapts
IPCC AR6 and has separate source rights review. GSDM June 2003 Figure 7
remains under the existing BoM-specific rights disposition. Do not put
private BoM data or unresolved-rights projections in public Git.


## Reproduce the independently compared ARR candidates

The source download and extracted tables were verified in
[one-off hosted run 46246066457](https://github.com/Chain-Frost/pmp-toolkit/actions/runs/46246066457)
against the separately transcribed rendered source pages. The original
publisher PDF is 7,613,021 bytes, SHA-256
`f88aa9cbf5130c3182921f68c33c4817aaed02a465a57949baedf7b6167408e3`.
Retrieve the [original ARR v4.2 PDF](https://www.arr-software.org/pdfs/ARR_190514_Book1_V4.2.pdf)
into authorised local custody. Run the preparation-only PDF command after
installing the existing preparation dependency group:

```text
python -m pip install --group preparation --group dev
python -m tools.preparation.arr_v42 ORIGINAL_PDF NEW_PRIVATE_DIRECTORY
```

The PDF command uses the exact verified edition and page indices, creates
both CSV transcriptions, canonical JSON and a hash receipt only in a new
directory. It refuses any difference from the two independently compared
canonical JSON hashes; no manual retranscription is necessary. All values
are checked against the existing runtime contract. The receipt is candidate
evidence, not a source-rights decision. No original PDF, source payload or
receipt is included in public distribution by the command.

- Rates JSON: `fc0cfe84ae1daad8ecc48d3a2a5e185b8d91ff5473dba5b784a7bda7383c3667`.
- Projections JSON: `eca68615c601c4396a3b7006c33fc14a0d02937b450cc91493a14d11e249c76e`.

The separate runtime source run reproduced published examples 1a–1c
(361, 369 and 355 mm after display rounding). The numerical comparison is
not a substitute for independent scientific and rights approval. No runtime
dependency on PDF reading is introduced.


## WA IFD and ARR loss-rate intake — Datapack #17

The owner explicitly selected PMP Datapack as the canonical distribution
location for all qualified WA IFD, climate and regional loss resources.
[Ryan Tools #370](https://github.com/Chain-Frost/ryan-tools/pull/370) retains
acquisition and engineering-validation responsibility; keep only its compact
receipts, manifests and regression evidence, not production payloads. Do
not duplicate the already admitted rainfall-rate and global-warming
resources: the source PDF SHA-256 in #370 is identical to the source above.

Use the existing reviewed [loss-rate CSV at the #370 checkpoint](https://github.com/Chain-Frost/ryan-tools/blob/29e526f6e133885ebead8ced5420b65ff167ac6a/docs/work/evidence/wa-ifd/arr_guideline_loss_rates.csv)
as the source transcription for `loss-rates`. The source is ARR Book 1
v4.2, Chapter 6, Table 1.6.3, printed pages 168–169 (PDF pages 184–185,
one-based). The original PDF SHA-256 is the one recorded above. The CSV
SHA-256 is `cc4dcc270f9cba287d6e4a5af52058fa048238a73c8ca8cb153cebabfada2825`.
The exact seven published groups, baseline and table identifier are
validated. Each output row has a `regions` array and independent `il`
and `cl` objects with `lower`, `central`, and `upper` rates in percent
per degree Celsius. The signed lower bounds are intentional; the
existing nonnegative rainfall, warming and moisture contracts are unchanged.
No geographical region membership, provider-derived factor or multiplier
is inferred. Store canonical rates, not redundant precomputed scenario
arrays, unless a reviewed consumer requires versioned derived tables.

Use the local custody files and a new output path:

```text
python -m tools.preparation.scenario_tables loss-rates ORIGINAL_PDF f88aa9cbf5130c3182921f68c33c4817aaed02a465a57949baedf7b6167408e3 REVIEWED_CSV cc4dcc270f9cba287d6e4a5af52058fa048238a73c8ca8cb153cebabfada2825 OUTPUT_JSON
```

This is a proposed preparation contract, not a supported runtime decoder or
a public source admission. Verify the actual original source notice and
third-party material terms, independently compare all 42 rates and group
labels with the original table, and stage the JSON and its verification
under the existing manifest/index/notice policy. Record resource version,
actual payload hash, source identity and rights decision in
[Datapack #17](https://github.com/Chain-Frost/pmp-datapack/issues/17).
Do not alter existing immutable profiles.

Spatial inputs: the [official temporal-pattern region reference map](https://www.arr-software.org/pdfs/Temporal_Patterns_Regions.pdf)
is the relevant map for Table 1.6.3 (Book 1 section 6.4.4, Book 2 Figure
2.5.7). The [ARR FAQ](https://arr.ga.gov.au/contact-us) says zone shapefiles
are not publicly supplied. Request the current actual polygons, overlapping
region handling, identifiers, CRS and redistribution terms from the Data Hub
maintainers (admin@arr-software.org), or an approved provider classification
grid. Generic NRM boundaries are not a substitute. Derive the aligned
categorical GeoTIFF from qualified geometry only. The map itself is not
a released vector dataset. No additional provider requests are authorised
by this preparation change. The validated WA ABS GeoPackage remains in
local custody pending its separate admission. BoM rainfall acquisition
remains blocked by HTTP 403. Manifest v1 permits JSON, GeoPackage and
GeoTIFF, not NetCDF; assess a compatible transport/reader extension only
when actual acquired rainfall data justify it. Do not change existing
PMP consumers or distribution schemas in this preparation increment.
