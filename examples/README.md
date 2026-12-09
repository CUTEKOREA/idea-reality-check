# Example reports

Every file here is a real, unedited run of `scripts/check.py` (v1.2.0), rendered from its `--json` output. Times are UTC; the runs were made on 2026-12-08 (2026-12-09 KST). Live APIs move, so a re-run today will not match these numbers exactly.

| Idea | Language | Verdict | Saturation | Reality | Report |
|---|---|---|---|---|---|
| AI receipt tracker for freelancers | en | CROWDED | 72.4 | 59 | [sample-report.md](sample-report.md) · [JSON](sample-output.json) |
| 프리랜서를 위한 영수증 관리 앱 | ko | FILLING UP | 51.9 | 32 | [sample-report.ko.md](sample-report.ko.md) |
| habit tracker with streaks for students | en | RED OCEAN | 100.0 | 95 | [gallery/2026-12-08-habit-tracker-red-ocean.md](gallery/2026-12-08-habit-tracker-red-ocean.md) |
| menu planner for couples | en | CROWDED | 66.3 | 45 | [gallery/2026-12-08-menu-planner-crowded.md](gallery/2026-12-08-menu-planner-crowded.md) |
| 반려견 산책 기록 앱 | ko | FILLING UP | 52.3 | 32 | [gallery/2026-12-08-pet-walk-log-ko-filling-up.md](gallery/2026-12-08-pet-walk-log-ko-filling-up.md) |
| 대학생 중고 교재 거래 | ko | BLUE OCEAN | 9.6 | 22 | [gallery/2026-12-08-used-textbooks-ko-blue-ocean.md](gallery/2026-12-08-used-textbooks-ko-blue-ocean.md) |

Sections 4 and 5 are blank on purpose: the CLI supplies evidence, and an agent with [`SKILL.md`](../SKILL.md) (or you) writes the wedges and the experiment from it.

## What changed in the receipt-tracker sample

In 1.1.0 this idea came out `RED OCEAN` (saturation 75.9, reality 52). Its most-starred GitHub row, `read-receipt-tracker` (157 stars), is a WeChat read-receipt service, not an expense tool, and it was the top "competitor" in Key evidence. Re-scoring that same 1.1.0 data with the 1.2.0 rules gives `CROWDED` (72.5, reality 59): the read-receipt repo is marked `unrelated` and scores nothing, two repos with Chinese and Russian descriptions are marked `unverified`, App Store traction no longer counts toward both scores, and 0 paid apps is reported as not measurable instead of as zero monetization. The fresh run above lands on `CROWDED` too.
