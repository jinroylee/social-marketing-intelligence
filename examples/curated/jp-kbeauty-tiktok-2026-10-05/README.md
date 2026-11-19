# Korean cushion content in Japanese TikTok: local development sample

`observations.json` is a **fixed, real-world public-page snapshot**. It is not synthetic data and it is not a live source. It contains 19 TikTok videos from 17 accounts, and each video was verified individually. The existing `tiktok-web` adapter captured them on 2026-10-05 UTC. A cushion is a makeup product: a compact case with a sponge that holds liquid foundation. The 19 posts include these products:

- APRILSKIN Hero Cushion (6).
- A different APRILSKIN cushion (1).
- Cushions from TIRTIR (3), HERA (3), CLIO (2), WAKEMAKE (3) and fwee (1).

The builder supplied one APRILSKIN URL. The other URLs came from public search results, and each was verified on its direct TikTok video page. Two more candidate URLs did not resolve, and the sample excludes them.

The JSON file is the stable offline input for ontology, retrieval and agent experiments. Each record contains these fields:

- A direct source URL.
- The platform post ID and author ID, and the handle.
- The publication time and the capture time.
- The public caption.
- The four public engagement counts that TikTok actually returned. Engagement is the set of viewer actions on a post (for example views, likes, comments and shares). Each count is one number in the record.

The `curation` object contains simple development labels:

- The brand and product context, assigned from the visible post. A brand is the commercial name under which a company sells its products, for example APRILSKIN.
- Checks for the literal `#PR` and `Qoo10` markers. The PR hashtag is a tag that creators use to show a paid promotion. Qoo10 is an online shop.
- A check for Japanese script.

Those labels are **not** proof of paid sponsorship, audience location, campaign participation, product sales or market performance. Paid sponsorship means that a brand paid the creator for the post. A campaign is a planned, paid marketing activity for a brand. See [the glossary](../../../GLOSSARY.md) for these terms. The counts are an observation at one point in time. They are not a longitudinal series.

Use `snapshot-manifest.json` to import this exact sample into a new database without source calls:

```bash
uv run smi-ingest migrate
uv run smi-ingest import-snapshot examples/curated/jp-kbeauty-tiktok-2026-10-05/snapshot-manifest.json
uv run smi-ingest inspect-set jp-kbeauty-tiktok-public-video-sample-2026-10-05
```

The manifest pins the export digest and the expected membership. The import keeps the original observation and run references and the capture times, and it creates local bindings. A repeated import is idempotent. See the [product evidence-set contract](../../../docs/evidence-sets.md).

A person selected the sample by hand. The posts are from 2023 to 2026. The sample is suitable to test parsing, provenance, evidence-backed summaries and the behavior when data is missing. It is not a representative sample of the Japan market. It is not a recent-post history for a creator (a social media account that makes posts and can promote a product). It is not a basis to rank creator performance. These data are absent:

- Profile follower counts.
- Audience geography (the locations of the people who see the posts).
- Impressions (the number of times the platform showed a post).
- Conversions (viewer actions that the brand wants, for example a purchase).
- Sales.
- The contents of the videos.

The snapshot does not contain media files or raw page HTML.

The three manifests are the live source inputs that produced this snapshot. Each of the three runs completed with these results: one HTTP 200 for each selected video, 19 applied observations, zero quarantines and zero unresolved identities. The local canonical database now contains these records under `tiktok / web:public`. `observations.json` includes the completed run IDs. To collect a **new** snapshot from the same URLs after a database reset or on a different date, run:

Two earlier attempts used the default **total-run** byte budget of the CLI, 1 MiB. They stopped after they recorded the first two APRILSKIN posts. Those extra measurements from the same day stay in the local database. `observations.json` includes only the three completed runs. Thus, use its run IDs for a fixed baseline.

```bash
docker compose up -d --wait postgres
uv run smi-ingest migrate
uv run smi-ingest ingest examples/curated/jp-kbeauty-tiktok-2026-10-05/aprilskin-manifest.json --max-requests 10 --max-bytes 8388608
uv run smi-ingest ingest examples/curated/jp-kbeauty-tiktok-2026-10-05/direct-competitors-manifest.json --max-requests 10 --max-bytes 8388608
uv run smi-ingest ingest examples/curated/jp-kbeauty-tiktok-2026-10-05/adjacent-cushions-manifest.json --max-requests 10 --max-bytes 8388608
```

These commands use the live web. They can produce different counts or unavailable pages. To read `observations.json`, you do not need a network, and the file gives the captured 2026-10-05 observations again. To see one canonical record in the current database, run:

```bash
uv run smi-ingest inspect tiktok web:public content 7632620458235530504
```
