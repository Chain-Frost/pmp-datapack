# ARR temporal pattern preparation — #17

The observed source inventory now contains 32 URLs (16 standard/combined
region codes, two families), extracted from the owner's saved ARR Data Hub
2026v1 HTML results. The 30-archive/15-code snapshot below was already
verified. The subsequent Queensland query returned `WT_ECnorth`, adding two
observed archive URLs. This is a bounded source inventory, not a claim that
every combined region is now known. Reuse the existing regional polygon
qualification in [Ryan Tools #370](https://github.com/Chain-Frost/ryan-tools/pull/370)
and [Datapack #17](https://github.com/Chain-Frost/pmp-datapack/issues/17).
No network acquisition during calculations or routine CI.

On the authorised custody PC, Python 3.11 or the existing normal supported
Python installation:

```text
python -m pip install --group preparation
python -m tools.preparation.arr_patterns PATH_TO_ORIGINALS NEW_OUTPUT
python -m tools.preparation.arr_patterns PATH_TO_ORIGINALS NEW_OUTPUT --download --request-interval-seconds APPROVED_SECONDS
```

The first command prepares a complete local cache without network access.
The download command requires a provider-permitted minimum interval, in seconds,
between the end of one download and the beginning of the next. The hosted
attempt at two seconds hit HTTP 429 after 15 archives and that interval is
rejected. A longer setting does not imply provider approval. Any HTTP or
network error ends the run. Record any Retry-After response, observe the
provider's limits and resolve access before resuming. The two Rwest archives
are the initial parser and Parquet pilot.

Keep the original ZIPs in a durable cache outside the checkout. The converter
validates archive contents before admitting any newly downloaded ZIP to that
cache. It preserves existing files and checks an accompanying
`<archive>.intake.json` when available. A custody receipt must name the archive
and hold its exact SHA-256. Additional provenance fields, including retrieval
URL, time and prior direct-source hash comparisons, carry through to the
combined receipt. When acquiring via a separate custodian, retain the actual
retrieval source and distinguish it from the publisher's reference URL.

The output candidate comprises point and areal pattern Parquet tables with one
row per original event, a variable-length float64 increment array, source
archive/member/row, original region and event ID, duration and time step in
minutes, point frequency category or areal area in km². AllStats metadata are
separate companion Parquet tables preserving original column names and values
as strings with source identifiers. Do not assume EventID is globally unique
or invent a join rule. Source sum deviations are recorded without normalisation.
Combined-region ZIPs may contain multiple Increments and AllStats pairs.
Each component keeps its original member and row identity. An unmatched CSV
member or incompatible schema fails validation. Every written Arrow table
is reopened and compared exactly; no source values are changed deliberately.

The ARR Data Hub [about page](https://data.arr-software.org/about) describes
the CC BY 4.0 source basis and supported ZIP downloads. See the
[ARR temporal pattern source notice](ARR_TEMPORAL_PATTERN_SOURCE_NOTICE.md).
Retain any archive notices and third-party conditions. Independently check full
source-to-Parquet parity and the existing consumer's grouping/selection
semantics, and record resource-specific rights and verification before any
public admission. The additive Parquet format extension in this PR permits
the existing v1 envelope to carry nonspatial Parquet files; the companion
[Toolkit #80](https://github.com/Chain-Frost/pmp-toolkit/pull/80) must be
reviewed and accepted for installer compatibility. The actual four source-bound
candidate files still require resource/schema pins and consumer acceptance.
No release or public data artifacts belong to this preparation PR.
The branch-scoped hosted acquisition workflow has been removed. The normal
contract CI runs against synthetic fixtures.

## Verified local preparation — 30-archive snapshot

The verified cache contains 30 archives totalling 2,038,654 bytes.
Fifteen match the published archive and member hashes from the hosted run.
The other fifteen were retrieved from their published ARR Data Hub URLs in
one serial local run with an explicit ten-second minimum pause and no retry
or rate-limit response. This is the observed result for this batch.

| Parquet file | Rows |
| --- | ---: |
| `point_patterns.parquet` | 12,960 |
| `point_allstats.parquet` | 13,523 |
| `areal_patterns.parquet` | 16,038 |
| `areal_allstats.parquet` | 16,038 |

An independent CSV-to-Parquet comparison verified all 748,008 increment
values at source decimal precision, all AllStats field values, and every
archive, member and source row. All 563 additional point AllStats rows were
retained. An offline replay with the same Python and PyArrow versions
produced byte-identical Parquet files. The candidate folder carries a local
source notice, an original-source inventory and a checksum list.

[Preparation receipt](evidence/arr-temporal-patterns-receipt.json) ?
[Verification and output hashes](evidence/arr-temporal-patterns-verification.json)


## Queensland residual query — inventory extension

The 5 December 2026 saved result (archive `66.zip`, member `66.htm`) at
longitude 149.15400181 and latitude -21.82815500 returned `WT_ECnorth`
(Wet Tropics And East Coast North), layer version `2016_v2`. Point and
areal map geometries are identical and valid. The two additional archive
URLs were read directly from the returned page:

- [Point_WT_ECnorth.zip](https://data.arr-software.org/static/temporal_patterns/Point/Point_WT_ECnorth.zip)
- [Areal_WT_ECnorth.zip](https://data.arr-software.org/static/temporal_patterns/Areal/Areal_WT_ECnorth.zip)

The added polygon contributes 7115.378936912705 km² of polygon union, with
zero positive-area overlap with the previous TP union. Within the original
Queensland gap bounds, the same climate-union screening residual decreases
from 4394.959904641384 to 0.032144104303011 km². These are not ABS land-area
measurements. The local round3 candidate has 55 valid candidate features,
with all 108 prior original/candidate records unchanged. See #17 for the
exact geometry and receipt hashes. No persistent classification raster
or new geometry-selection rule is introduced.

The two newly observed ZIP payloads were subsequently acquired and verified;
see the 32-archive acceptance checkpoint below. The following describes the
bounded continuation procedure. The converter appends this code after the prior 15, preserving
their order. Reuse the existing durable 30-archive cache (check its recorded
hashes), acquire only the two missing ZIPs using the permitted explicit
request interval, and write to a **new** output directory with the documented
command above. Preserve the existing four verified Parquet files and
receipts unchanged as the historical snapshot. Check the old archive/member
hashes and all old logical rows/values/ordering against that snapshot, check
every new source row and increment independently, and produce new output
counts, digests and an offline replay receipt. Do not assert a new population
count or admission until that verification is complete. No source downloads
in CI. The candidate GeoPackage still needs the final local ABS coverage
audit and independent admission; provisional ARR datum, provider nulls and
overlaps, and RFFE version applicability remain explicit limitations.


## Verified local 32-archive acceptance — 5 December 2026

The [independent custody receipt](https://github.com/Chain-Frost/pmp-datapack/issues/17#issuecomment-7439427121)
records preparation at `e9df9372f00ec5bda68bc89d5b8d651ad5fc583d`.
All 32 archives (2,265,237 bytes), 80 CSV members, 831,120 increments at
source decimal precision and every metadata value were independently compared.
Only the two newly discovered archives required HTTPS acquisition; the earlier
30 were reused. All 58,559 previous records retain their values and order,
and the previous evidence files remain historical, unchanged.

| Prepared output | Records | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| point_patterns.parquet | 14,400 | 449,971 | `e56b9ae8f51f981f2bfa291d5bd7fae39eee870ead8415f1dee75139d2c118dc` |
| point_allstats.parquet | 14,963 | 340,901 | `5fcf44ca8557ea4c4b6a8846916748b3ed879984ffb2b574e8441c511e4f9653` |
| areal_patterns.parquet | 17,820 | 366,210 | `871f0dfb1dcadbf7daa8f3aeedc5f0efaa1361436b0c06f2ce7b8a559f35c8fb` |
| areal_allstats.parquet | 17,820 | 160,395 | `c3039f0bc4728fdd84b47a69f8c7878e1680d10362656ac6a6e9fca3014b9161` |

Offline replay was byte-identical. The authorised-local profile
`0.1.0-arr.local.1 / arr-temporal-patterns` was independently built twice
and installed using Toolkit source `de4043c593e98637512e8a7938c1c8823d0fb107`.
Its archive SHA-256 is `25026863225e7312d6117edf5b696b7b47aedafd36acd4a3d920bbe690413926`;
index SHA-256 is `ad07ba39e5a58aac1d27becfbc97233d01336022c28ef05d02fe80082b642a0e`.
The installed payload contains the original Parquet bytes (ZIP stored,
no second compression pass), source and verification records, notices and
licence; no original source ZIP or CSV is delivered.

The installed PyRORB source `4f1eef43ad18bef4e2647e0b492e1b2f434ce20b`
matched 2,880 point and 10,680 areal ensembles with a local verification
adapter; another 120 areal requests refused on both paths as expected.
The historical space before `.csv` in the FLTeast point ZIP member was
checked through the explicit CSV reader, not silently renamed.
These are installed verification-adapter results, not production Parquet
reader acceptance.

The independently repeated national ABS overlay on the round3 candidate
(hash `9a5e15a81f3b4ba293724c5d7263e361ce87ba60164e89d17d24848d0db15867`)
measured 99.998066% temporal-pattern coverage (148.681 km² uncovered).
Retain the provider gaps and overlaps, provisional ARR datum and separate
RFFE applicability limits. No further temporal-pattern acquisition is
required for this bounded observed inventory. Formal maintainer review,
production consumer acceptance and public admission remain separate.
No payload or public release is committed by this work record.
