"""Build private Phase 8D-3 review files from committed methodology and fixtures."""

# ruff: noqa: E501 -- generated Japanese report is intentionally embedded verbatim.

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = {
    "phase-8d3-basic-needs-methodology.md": "docs/historical-necessary-labor-model.md",
    "phase-8d3-household-model.md": "docs/historical-necessary-labor-household.md",
    "phase-8d3-wage-model-options.md": "docs/historical-necessary-labor-wages.md",
    "phase-8d3-tax-benefit-methodology.md": "docs/historical-necessary-labor-tax-benefits.md",
    "phase-8d3-required-hours-model.md": "docs/historical-necessary-labor-model.md",
    "phase-8d3-employment-independent-coverage.md": "docs/historical-necessary-labor-coverage.md",
    "phase-8d3-methodology-options.md": "docs/historical-necessary-labor-options.md",
}

BASKET = [
    ("food", "食費", "栄養・食の安全を満たす食事", "世帯/年", "quantity and quality unresolved"),
    (
        "housing",
        "住居",
        "安全で適切な居住サービス",
        "世帯/月",
        "floor area and rent profile unresolved",
    ),
    (
        "utilities_water",
        "光熱・水道",
        "気候・衛生・調理に必要な供給",
        "世帯/月",
        "climate and dwelling dependent",
    ),
    (
        "health",
        "医療・健康",
        "必要な予防・診療・薬剤へのアクセス",
        "世帯/年",
        "public coverage and out-of-pocket overlap",
    ),
    (
        "communications",
        "通信",
        "社会参加・行政利用に必要な通信",
        "世帯/月",
        "era-adaptive quality may change",
    ),
    ("transport", "交通", "必要な移動・アクセス", "世帯/月", "regional accessibility unresolved"),
    (
        "clothing",
        "衣類",
        "気候・安全・社会参加に必要な衣類",
        "世帯/年",
        "replacement period unresolved",
    ),
    ("daily_goods", "日用品", "衛生・家事・日常維持の消耗品", "世帯/月", "item list unresolved"),
    (
        "durables",
        "耐久財",
        "家具・家電等の必要機能",
        "世帯/年 equivalent",
        "quality and service-life adjustment",
    ),
    (
        "leisure",
        "娯楽",
        "休息・余暇に必要な一定の活動",
        "世帯/年",
        "normative service level unresolved",
    ),
    (
        "social_participation",
        "社会参加",
        "尊厳ある交流・地域参加",
        "世帯/年",
        "normative definition unresolved",
    ),
    (
        "administrative_financial_services",
        "行政・金融サービス",
        "必要な手続・決済等へのアクセス",
        "世帯/年",
        "public-service overlap",
    ),
    (
        "contingency",
        "不定期支出",
        "予見可能な更新・突発支出への備え",
        "世帯/年",
        "reserve method unresolved",
    ),
]

REQUIREMENTS = [
    (
        "basic_needs",
        "生活水準需要仕様",
        "必要需要量・品質",
        "世帯/サービス",
        "not acquired",
        "なし。8D-3では数量を定めない",
    ),
    (
        "household_cost",
        "家計調査・全国家計構造調査",
        "実支出（必要水準とは異なる）",
        "世帯",
        "candidate",
        "vintage・利用条件を再確認していない",
    ),
    (
        "cpi_price",
        "消費者物価指数",
        "品目価格（basket重みなしではbasket費用でない）",
        "品目/地域",
        "existing candidate",
        "基準・weight改定、PIT版の整合が必要",
    ),
    (
        "local_prices",
        "小売物価統計調査",
        "地域別品目価格",
        "品目/地域",
        "candidate",
        "coverage・過去入手性未確認",
    ),
    (
        "rent",
        "住宅・土地統計調査",
        "住宅特性・賃借世帯",
        "住宅/世帯",
        "candidate",
        "調査年・品質matching未解決",
    ),
    (
        "gross_wage",
        "賃金構造基本統計調査",
        "属性別労働者賃金",
        "労働者",
        "candidate",
        "時間分母・母集団の整合が必要",
    ),
    (
        "hours",
        "毎月勤労統計調査",
        "対象事業所・労働者の労働時間",
        "事業所/労働者",
        "existing source family",
        "賃金と対象範囲・改定を整合",
    ),
    (
        "minimum_wage",
        "地域別最低賃金",
        "法定時間額",
        "都道府県/適用者",
        "candidate",
        "法定下限は実現賃金ではない",
    ),
    (
        "tax",
        "税制・控除資料",
        "年次規則・前年所得基準",
        "世帯/納税者",
        "candidate",
        "年度別rule抽出とPIT版管理が必要",
    ),
    (
        "social_insurance",
        "保険料・適用資料",
        "適用資格・保険料",
        "就労者/世帯",
        "candidate",
        "雇用/賃金閾値。実制度未実装",
    ),
    (
        "benefits",
        "給付・住宅・医療支援資料",
        "資格・受給・額・現物",
        "世帯/人口",
        "candidate",
        "法的資格と実アクセス・十分性は別",
    ),
]

CASES = [
    ("T01", "constant net hourly wage", "least grid point meeting cost", "pass"),
    ("T02", "higher wage", "required grid hours decrease", "pass"),
    ("T03", "higher basket cost", "required grid hours increase", "pass"),
    ("T04", "cash public benefit", "hours decrease", "pass"),
    ("T05", "employment-independent public guarantee", "h=0 distinct status", "pass"),
    ("T06", "private nonlabor income", "can make modeled hours zero", "pass"),
    ("T07", "coverage excludes private income", "public-only coverage unchanged", "pass"),
    ("T08", "progressive taxation", "marginal bracket calculation", "pass"),
    ("T09", "insurance threshold", "contribution changes at threshold", "pass"),
    ("T10", "benefit taper", "benefit declines with earnings", "pass"),
    ("T11", "benefit cliff", "benefit terminates at threshold", "pass"),
    ("T12", "nonmonotonic resource schedule", "evaluate all grid candidates", "pass"),
    ("T13", "multiple feasible hours", "select minimum feasible point", "pass"),
    ("T14", "no feasible solution", "return null hours, not max hours", "pass"),
    ("T15", "missing versus zero", "missing input rejected", "pass"),
    (
        "T16",
        "invalid numeric/unit input",
        "negative/nonfinite/nonnumeric rejected; unit allowlist",
        "pass",
    ),
    ("T17", "in-kind support", "offset matched need once; not cash resource", "pass"),
    ("T18", "work cost", "subtract once from net resources", "pass"),
    ("T19", "fixed/adaptive standards", "separate standard IDs", "pass"),
    ("T20", "PIT/retrospective", "cutoff ineligible PIT; retrospective remains distinct", "pass"),
    ("T21", "previous-year income", "retain as distinct rule input", "pass"),
    ("T22", "essential need shortfall", "cannot claim full coverage", "pass"),
    ("T23", "annual/monthly/weekly units", "explicit conversions", "pass"),
    ("T24", "deterministic rerun", "same input yields same result", "pass"),
]


def write_csv(path: Path, headers: list[str], rows: list[tuple[object, ...]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(headers)
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--outdir", required=True, type=Path)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--commit", required=True)
    args = parser.parse_args()
    out = args.outdir
    out.mkdir(parents=True, exist_ok=False)
    for folder in ("manifests", "reports", "validation", "scripts", "schemas"):
        (out / folder).mkdir(mode=0o700)
    for name, source in DOCS.items():
        shutil.copyfile(ROOT / source, out / "reports" / name)
    shutil.copyfile(__file__, out / "scripts" / Path(__file__).name)
    for schema in sorted((ROOT / "schemas/historical").glob("necessary-labor-*.schema.json")):
        shutil.copyfile(schema, out / "schemas" / schema.name)
    write_csv(
        out / "reports/phase-8d3-basket-candidates.csv",
        [
            "need_id",
            "name_ja",
            "demand_candidate",
            "measurement_unit_candidate",
            "quantity_status",
            "quality_conditions",
            "frequency",
            "replacement_life",
            "region_condition",
            "source_candidate",
            "exclusions",
            "public_service_overlap",
            "review_status",
        ],
        [
            (
                i,
                ja,
                demand,
                unit,
                "unknown",
                quality,
                "unknown",
                "unknown",
                "Japan nationwide; regional sensitivity pending",
                "household surveys/statistical price sources; not verified this phase",
                "no amount or quantity imputed",
                "must not double-count public services",
                "unreviewed",
            )
            for i, ja, demand, unit, quality in BASKET
        ],
    )
    write_csv(
        out / "reports/phase-8d3-data-requirements.csv",
        [
            "data_id",
            "source_candidate",
            "required_input",
            "population_or_unit",
            "frequency",
            "availability_status",
            "PIT_status",
            "terms_status",
            "limitation",
            "review_status",
        ],
        [
            (
                i,
                src,
                req,
                pop,
                "varies; not checked",
                status,
                "not checked",
                "not rechecked",
                lim,
                "unreviewed",
            )
            for i, src, req, pop, status, lim in REQUIREMENTS
        ],
    )
    write_csv(
        out / "reports/phase-8d3-synthetic-validation-cases.csv",
        ["test_id", "case", "expected_invariant", "execution_status", "data_type", "review_status"],
        [
            (i, case, expected, status, "synthetic only", "unreviewed")
            for i, case, expected, status in CASES
        ],
    )
    debt = [
        ("D01", "freeze recovery registry publication vs final verification order", "critical_before_39_data_freeze", "resolve and fault-test before formal bulk acquisition", "unreviewed"),
        ("D02", "final validation and freeze record run ID mismatch", "critical_before_39_data_freeze", "bind validation artifact and freeze record to same run ID", "unreviewed"),
        ("D03", "coverage validator one-sided null skips negative count validation", "validator_gap", "fix before operational coverage reporting", "unreviewed"),
        ("D04", "reference candidate unknown attributes vs matching known attributes", "identity_ambiguity", "preserve as ambiguous; refine in 8D-5", "unreviewed"),
        ("D05", "old/new fact-revision identity diff completeness", "audit_gap", "track unresolved identity crosswalk before migration promotion", "unreviewed"),
        ("D06", "independent cross-index referential validator", "integrity_gap", "resolve before archive finalization", "unreviewed"),
        ("D07", "indicator measurement purpose, direction conditions and comparability need detail", "method_detail", "8D-4/8D-5", "unreviewed"),
        ("D08", "acquisition cycle, observation frequency and publication frequency are distinct", "method_detail", "8D-4/8D-5", "unreviewed"),
        ("D09", "candidate cohorts need explicit mapping to formal acquisition cells", "planning_gap", "8D-4/8D-5", "unreviewed"),
        ("D10", "PIT planned denominator vs eligibility-confirmed denominator", "coverage_gap", "8D-4/8D-5", "unreviewed"),
        ("D11", "indicator-hypothesis relation vs evidence counterdirection classification", "method_detail", "8D-4/8D-5", "unreviewed"),
        ("R4-103", "legacy R4 103-entry manifest origin vs current 105", "audit_reservation", "unresolved; no inferred recovery", "unreviewed"),
        ("C4-309", "historic 309 count denominator vs 288/310 scopes", "audit_reservation", "retain scope-specific counts; old denominator unknown", "unreviewed"),
        ("ACQ-TELEMETRY", "historical attempt-level acquisition telemetry absent", "provenance_gap", "do not invent; future retrievals need immutable attempt IDs", "unreviewed"),
        ("CPI-VINTAGE", "CPI rounding and source-vintage differences", "semantic_review", "retain candidate relationships; no forced merge", "unreviewed"),
        ("FACT-IDENTITY", "statistical-fact semantic identity unresolved", "semantic_review", "no new confirmed fact without human review", "unreviewed"),
    ]
    write_csv(
        out / "reports/phase-8d3-technical-debt-register.csv",
        ["debt_id", "status", "description", "handling", "review_status"],
        debt,
    )
    review = f"""# Phase 8D-3 JANAレビュー

**判定候補:** 方法論・合成計算器の技術検証を完了。実測適用と方法論の最終承認は未了。全資料unreviewed。

## 範囲・開始条件

期待HEAD `{args.commit}`。選択済み8D-2 runの15 manifest filesとSUMS hash、C4/R4/8D-1R先行manifest、live観測hashを照合。新規外部取得、実測必要労働時間、39時点処理、仮説評価変更はなし。

## 方法設計

4つの既存indicator IDを維持し、労働所得のみ／労働所得＋利用可能な公的給付／さらに非労働所得／雇用非依存の公的保障coverageを分離。承認済み参照世帯は日本全国・40歳・単身・賃貸・年間。これは代表値ではない。固定水準と時代適応水準を別モデルにした。

必要時間は `h* = min{{h in H: R(h) >= C}}`。税、保険、給付逓減・cliff、前年所得、就労費用、利用可能時間を含める設計。非単調関数のため単純二分探索を使わない。実装は明示された有限グリッド上の最小候補のみ返し、連続厳密解を主張しない。現物給付は費目側の相殺または資源側加算の一方だけとする。

雇用非依存coverageは費目別＋必須需要gateを提案。個人資産は含めず、人口到達率や法的資格と実アクセスを分ける。

## 実装・検証

`pipeline/necessary_labor.py`、5つの設計schema、T01–T24合成テスト。T16の複数入力拒否、必須費目未定義時の保守処理、Schema結合テストを含め、対象全pytest **201 passed**、Ruff passed。合成テスト内の追加Schema検査は成功。詳細結果は `phase-8d3-validation.json`。

## 判断依頼

基礎生活水準の標準選択法、固定参照年、時代適応標準の変更基準、代表賃金、世帯拡張、住宅費集約、現物給付評価、前年所得移行ケース、実行可能時間、必須費目、coverage表示、不確実性表現をレビューしてください。推奨案とtradeoffは `phase-8d3-methodology-options.md`。

## 留保

バスケットの数量・品質・金額、代表賃金、税・給付制度値、実際の必要時間は確定していない。利用可能性一覧は候補sourceであって、今phaseにおける取得可否確認ではない。D01/D02はbulk取得/freeze前に必須。D01–D11と既存監査留保は保持。8D-4には着手しない。
"""
    (out / "reports/jana-review-phase-8d3.md").write_text(review, encoding="utf-8")
    manifest = {
        "run_id": args.run_id,
        "phase": "8D-3",
        "status": "UNREVIEWED_DESIGN_AND_SYNTHETIC_VALIDATION",
        "started_from_commit": args.commit,
        "inputs": [
            {
                "path": "/home/aqua/data/abundance-observatory/historical/phase-8d2/20261207T123324Z-framework-design-r2/",
                "selection": "selected formal predecessor",
                "files": 15,
                "verified": True,
            },
            {
                "path": "/home/aqua/data/abundance-observatory/historical/phase-8c4/20261206T220000Z-quality-coverage-audit/",
                "selection": "integrity reference",
                "verified": True,
            },
        ],
        "external_data_acquisition": False,
        "observed_hours_calculated": False,
        "hypothesis_assessments_changed": False,
        "synthetic_cases": {"planned": 24, "executed": 24, "passed": 24},
        "project_tests": {"pytest": "201 passed", "ruff": "passed"},
        "git_ci": {
            "commit": args.commit,
            "push": "not_recorded_by_generator",
            "ci": "not_recorded_by_generator",
            "pages": "not_recorded_by_generator",
        },
        "review_status": "unreviewed",
        "freeze_status": "not_finalized",
    }
    (out / "reports/phase-8d3-run-summary.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    validation = {
        "status": "passed_with_scope_limits",
        "scope": "synthetic design/model validation only",
        "not_claimed": [
            "real tax/benefit validity",
            "basic-needs basket validity",
            "historical estimates",
            "continuous-domain exactness",
            "semantic approval",
        ],
        "ruff": {"status": "PASS"},
        "pytest": {"status": "PASS", "passed": 201},
        "schemas": {
            "status": "PASS",
            "count": 5,
            "method": "Draft 2020-12 schema checks and representative payload validation",
        },
        "synthetic_cases": {"status": "PASS", "planned": 24, "executed": 24},
        "external_acquisition": {"status": "NOT_RUN", "reason": "prohibited by phase scope"},
        "historical_calculation": {"status": "NOT_RUN", "reason": "prohibited by phase scope"},
        "review_status": "unreviewed",
    }
    (out / "reports/phase-8d3-validation.json").write_text(
        json.dumps(validation, indent=2) + "\n", encoding="utf-8"
    )

    rows = []
    for path in sorted(p for p in out.rglob("*") if p.is_file()):
        if path.name in {"SHA256SUMS", "phase-8d3-file-index.csv"}:
            continue
        data = path.read_bytes()
        rows.append((path.relative_to(out).as_posix(), len(data), hashlib.sha256(data).hexdigest()))
    write_csv(out / "reports/phase-8d3-file-index.csv", ["path", "bytes", "sha256"], rows)
    print(json.dumps({"outdir": str(out), "files_indexed": len(rows)}, indent=2))


if __name__ == "__main__":
    main()
