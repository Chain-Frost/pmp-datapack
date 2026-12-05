# Proposed pack contract v1

Datapack owns the distribution schema. Toolkit [#4](https://github.com/Chain-Frost/pmp-toolkit/issues/4) and [#6](https://github.com/Chain-Frost/pmp-toolkit/issues/6) will freeze the shared model and own typed runtime access. The two v1 schemas describe the proposed transport and provenance envelope. Each dataset needs its own reviewed payload schema under its conversion issue.

## Identity and storage

- Pack versions are independent of Toolkit. A stable release uses tag `v<pack-version>` with versioned assets named `pmp-datapack-<pack-version>-<profile>.zip`. The corresponding detached index ends in `.index.json`. Synthetic fixtures use `-synthetic.N`.
- Use immutable pack versions. Bump a resource version for changes to its values, layout, interpretation or support. Use a new pack version for any change to a released profile and a new schema major for incompatible structure. See the changelog for source corrections.
- Resource IDs identify scientific resources across versions. Schema IDs identify payload contracts. Profile IDs identify explicitly selected resource sets. A manifest lists every resource in its profile. Use a self-contained `core` profile for small resources and separately selected spatial profiles if evidence shows that split is useful. A workflow declares each required profile/resource and rejects missing items. Automatic dependency resolution and cross-version composition await #6.
- The detached index pins schema, pack version, profile, asset name, bytes, archive SHA-256 and manifest SHA-256. Select the index from a trusted, reviewed project reference, preferably pinned in project configuration or a release record. An index supplied by the same untrusted source as a ZIP cannot establish authenticity. Retain the trusted index for audit and replay.
- The manifest contains an exact allowlist of output paths, sizes and SHA-256 hashes, a historical list of tested Toolkit distribution versions and complete source/resource/verification indices. Use canonical PEP 440 versions, including a local label when present. The existing `toolkit_versions` field is test provenance, not an installation allowlist. Toolkit and Datapack release versions advance independently. Compatibility is determined by supported envelope and resource schemas/formats and method decoders. The foundation version `0.0.0.dev0` remains reserved for synthetic manifest metadata. Record the tested Toolkit commit, wheel hash and observed version in release evidence; do not change immutable profiles just to record later tests.

## Format and extraction

A ZIP root contains `manifest.json`, `THIRD_PARTY_NOTICES.md`, `notices/`, `verification/` and `resources/`. Every file except the manifest is hashed by the manifest. Each source notice and resource evidence document must be included. New public profiles must carry the generated [delivered-folder source directory](PROVENANCE.md#delivered-folder-source-directory) in the existing root notice index; retain the complete original source-specific notices in the same delivered profile folder. Each public resource also requires the [transformation disclosure](PROVENANCE.md#dataset-transformation-records) in its bound local verification document and a matching summary in the generated notice index. A GeoPackage resource names its layer. Each spatial resource records the evidenced CRS. ZIP members are stored as regular files with portable relative paths and matching local and central-directory records. Reject duplicate or case-conflicting entries, links, encryption, alternate streams, unexpected members, ZIP extra fields and comments. Internal GeoTIFF compression is retained. Pack tooling limits one asset to 1900 MiB, 1024 members, a 1 MiB central directory, a 4 MiB manifest and a 16 KiB index. Byte counts and envelope schema versions use JSON integer tokens. The harness verifies sizes while reading. A future contract change can support split assets if an individual qualified raster cannot fit.

Parquet is an additional v1 tabular format: use `format: parquet` and a
`.parquet` resource path. It does not require spatial CRS metadata or a
GeoPackage layer. The same manifest, notice, source, byte-size, hash and
verification rules apply. Existing formats and immutable profiles are
unchanged. Older installers explicitly reject profiles containing the new
format; coordinate compatibility with [Toolkit #80](https://github.com/Chain-Frost/pmp-toolkit/pull/80).
The transport does not establish the payload schema's scientific semantics.
Consumers read Parquet with PyArrow using explicit resource/schema pins.

The Toolkit installer design stages into a unique directory on the destination filesystem, verifies the entire archive and all files, then atomically renames the validated directory to `<data-root>/<pack-version>/<profile>`. It records the pinned index as `installed-index.json` beside the manifest. Do not replace a version with different bytes. Installations may coexist; an assessment pins version and profile. Activation here means the final directory appears after validation. Users select a version explicitly, with no mutable global latest selector and no automatic update.

Use an owner-controlled data root. Toolkit #6/#16 will choose the platform defaults and environment/config precedence. An explicit local installation consumes a pinned index and local bundle. An authorised network installation may acquire the same assets by exact tag and names before running the same local validation. Calculations do not access the network. CLI status, verification, source lookup and explicit update semantics belong to #16. The reference installation code here is a verification harness and has no supported runtime API.

[Manifest JSON Schema](../schemas/manifest-v1.json) · [Index JSON Schema](../schemas/index-v1.json)
