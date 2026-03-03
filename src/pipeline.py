#!/usr/bin/env python3
"""Policy-safe monetization pipeline for Tistory blogging.

This script builds a lightweight workflow:
1) topic discovery scoring
2) content brief generation + review gates
3) SEO/GEO optimization checklist
4) publishing queue generation
5) ad placement suggestion
6) performance tracking template
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclasses.dataclass
class Topic:
    keyword: str
    intent: str
    competition: float
    monetization: float
    policy_risk: float

    @property
    def score(self) -> float:
        # High monetization, lower competition/risk.
        return round((self.monetization * 0.55) + ((1 - self.competition) * 0.35) + ((1 - self.policy_risk) * 0.1), 3)


@dataclasses.dataclass
class PipelineResult:
    run_at: str
    selected_topics: list[dict[str, Any]]
    review_queue: list[dict[str, Any]]
    publish_queue: list[dict[str, Any]]
    ad_plan: dict[str, Any]
    metrics_template: dict[str, Any]


def load_config(config_path: Path) -> dict[str, Any]:
    with config_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def discover_topics(cfg: dict[str, Any]) -> list[Topic]:
    topics = []
    for item in cfg.get("candidate_topics", []):
        topics.append(
            Topic(
                keyword=item["keyword"],
                intent=item.get("intent", "informational"),
                competition=float(item.get("competition", 0.5)),
                monetization=float(item.get("monetization", 0.5)),
                policy_risk=float(item.get("policy_risk", 0.2)),
            )
        )
    return sorted(topics, key=lambda x: x.score, reverse=True)


def build_briefs(topics: list[Topic], brief_dir: Path, top_n: int) -> list[dict[str, Any]]:
    brief_dir.mkdir(parents=True, exist_ok=True)
    selected = []
    for t in topics[:top_n]:
        slug = re.sub(r"[^0-9A-Za-z가-힣_-]+", "-", t.keyword).strip("-")
        brief_path = brief_dir / f"{slug}.md"
        brief = (
            f"# 콘텐츠 브리프: {t.keyword}\n\n"
            f"- 검색 의도: {t.intent}\n"
            f"- 주제 점수: {t.score}\n"
            "- 핵심 메시지: 독자의 문제를 실제 사례와 함께 해결\n"
            "- 필수 구조: 문제 정의 → 해결 방법 → 비교표/체크리스트 → FAQ\n"
            "- 정책 체크: 과장 표현, 허위 후기, 무근거 건강/수익 보장 표현 금지\n"
            "- 내부링크: 관련 글 2개 이상 연결\n"
            "- 외부근거: 신뢰 가능한 출처 1개 이상 인용\n"
        )
        brief_path.write_text(brief, encoding="utf-8")
        selected.append({"keyword": t.keyword, "score": t.score, "brief": str(brief_path)})
    return selected


def make_review_queue(selected_topics: list[dict[str, Any]]) -> list[dict[str, Any]]:
    queue = []
    for idx, item in enumerate(selected_topics, start=1):
        queue.append(
            {
                "draft_id": f"DRAFT-{idx:03d}",
                "keyword": item["keyword"],
                "required_checks": [
                    "사실검증(출처 링크)",
                    "광고/협찬 고지 여부",
                    "과장/반복 키워드 제거",
                    "문단 가독성(모바일 우선)",
                ],
                "status": "pending_human_review",
            }
        )
    return queue


def build_publish_queue(selected_topics: list[dict[str, Any]], cadence_days: int = 2) -> list[dict[str, Any]]:
    now = datetime.now()
    queue = []
    for i, item in enumerate(selected_topics):
        queue.append(
            {
                "keyword": item["keyword"],
                "scheduled_at": now.strftime("%Y-%m-%d"),
                "slot_offset_days": i * cadence_days,
                "category": "수익화/운영",
                "tags": ["티스토리", "SEO", "애드센스", "블로그운영"],
            }
        )
    return queue


def ad_plan() -> dict[str, Any]:
    return {
        "policy": "가독성 우선, 첫 스크롤 과밀 광고 금지",
        "placements": [
            {"location": "본문 상단 1개", "goal": "초기 노출"},
            {"location": "본문 중단 1개", "goal": "콘텐츠 흐름 중 클릭"},
            {"location": "본문 하단 1개", "goal": "완독 후 전환"},
        ],
        "ab_test": {
            "variant_a": "중단 광고 1개",
            "variant_b": "중단 광고 2개",
            "metric": "RPM + 체류시간",
        },
    }


def metrics_template() -> dict[str, Any]:
    return {
        "weekly": [
            "impressions",
            "organic_clicks",
            "avg_position",
            "avg_session_duration",
            "adsense_rpm",
            "affiliate_clicks",
            "conversions",
        ],
        "decision_rules": [
            "2주 연속 노출 하락 시: 제목/서론/FAQ 재작성",
            "CTR 낮고 노출 높으면: 메타 타이틀 A/B",
            "RPM 낮으면: 광고 위치 실험, 단 UX 저하 시 롤백",
        ],
    }


def run(cfg: dict[str, Any], output_path: Path) -> PipelineResult:
    topics = discover_topics(cfg)
    selected_topics = build_briefs(topics, Path(cfg.get("brief_dir", "data/content-briefs")), cfg.get("top_n", 5))
    review = make_review_queue(selected_topics)
    publish = build_publish_queue(selected_topics, cfg.get("cadence_days", 2))

    result = PipelineResult(
        run_at=datetime.now().isoformat(),
        selected_topics=selected_topics,
        review_queue=review,
        publish_queue=publish,
        ad_plan=ad_plan(),
        metrics_template=metrics_template(),
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(dataclasses.asdict(result), ensure_ascii=False, indent=2), encoding="utf-8")

    publish_path = output_path.parent / "publish-queue.json"
    publish_path.write_text(json.dumps(publish, ensure_ascii=False, indent=2), encoding="utf-8")

    return result


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Policy-safe Tistory monetization pipeline")
    parser.add_argument("--config", required=True, help="Path to config JSON")
    parser.add_argument("--output", default="data/run-result.json", help="Path to output JSON")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    cfg = load_config(Path(args.config))
    result = run(cfg, Path(args.output))
    print(f"[OK] topics selected: {len(result.selected_topics)}")
    print(f"[OK] output written: {args.output}")


if __name__ == "__main__":
    main()
