"""Integration tests for dynamic 3-round courtroom debate, Judge intervention, and routing."""

from app.schemas.common import AgentExecutionStatus, SourceDomain, VerdictClassification
from app.schemas.debate import JudgeInterventionDraft, JudgeRoundCheckDraft
from app.schemas.retrieval import AgentRetrievalSummary, RetrievalSwarmResult
from app.schemas.validation import (
    ActionableRecommendation,
    OpponentArgument,
    ProponentArgument,
    ValidationCreateInput,
)
from app.services.debate.engine import DebateEngine
from app.services.debate.judge import JudgeAgent, JudgeVerdictDraft
from app.services.debate.opponent import OpponentAgent
from app.services.debate.proponent import ProponentAgent


class _RecordingLLM:
    def __init__(self, *, allow_round_3: bool = True) -> None:
        self.call_order: list[str] = []
        self._allow_round_3 = allow_round_3

    async def generate_structured(self, *, system_prompt, user_prompt, output_schema):  # type: ignore[no-untyped-def]
        self.call_order.append(output_schema.__name__)
        if output_schema is ProponentArgument:
            return ProponentArgument(
                thesis="Strong feasibility using standard async web APIs.",
                supporting_points=["Low infra cost", "Clear user pain point"],
                feasibility_highlights=["Deployable on free tiers"],
                cited_evidence_ids=[],
            )
        if output_schema is OpponentArgument:
            assert "Strong feasibility using standard async web APIs." in user_prompt
            return OpponentArgument(
                thesis="High competition among existing SaaS templates.",
                flaws_and_risks=["Weak defensibility", "Cold-start retrieval latency"],
                saturation_signals=["Many similar hackathon entries"],
                duplicate_projects=["DemoApp"],
                rebuttal_to_proponent="Free-tier feasibility lowers barriers for copycats too.",
                cited_evidence_ids=[],
            )
        if output_schema is JudgeInterventionDraft:
            return JudgeInterventionDraft(
                biggest_disagreement="Whether low infra cost offsets copycat risk.",
                questions=["How does your verification workflow deter fast-follow clones?"],
                directed_to="BOTH",
            )
        if output_schema is JudgeRoundCheckDraft:
            return JudgeRoundCheckDraft(
                has_new_evidence=self._allow_round_3,
                rationale=(
                    "Round 2 introduced fresh defensibility framing."
                    if self._allow_round_3
                    else "Round 2 repeated Round 1 claims without new evidence."
                ),
            )
        assert "High competition among existing SaaS templates." in user_prompt
        return JudgeVerdictDraft(
            overall_similarity_percentage=42,
            viability_novelty_rating=7,
            verdict=VerdictClassification.UNSOLVED,
            verdict_rationale="No comprehensive solution addresses the niche verification gap.",
            matched_evaluations=[],
            recommendations=[
                ActionableRecommendation(
                    rank=i,
                    title=f"Step {i}",
                    action=f"Execute targeted differentiation milestone number {i} first.",
                    differentiation_impact=f"Separates product from generic tools via step {i}.",
                )
                for i in range(1, 11)
            ],
            judge_synthesis=(
                "Proponent feasibility outweighs Opponent saturation concerns with pivots."
            ),
        )


def _sample_retrieval() -> RetrievalSwarmResult:
    return RetrievalSwarmResult(
        agents=[
            AgentRetrievalSummary(
                source_domain=d,
                status=AgentExecutionStatus.EMPTY,
                query_used="test",
                items=[],
                duration_ms=10,
            )
            for d in SourceDomain
        ],
        aggregated_items=[],
        has_partial_failures=False,
        failed_domains=[],
        total_duration_ms=50,
    )


async def test_debate_runs_full_three_round_courtroom_with_intervention() -> None:
    llm = _RecordingLLM(allow_round_3=True)
    sleeps: list[float] = []

    async def fake_sleep(delay: float) -> None:
        sleeps.append(delay)

    engine = DebateEngine(
        proponent=ProponentAgent(llm),  # type: ignore[arg-type]
        opponent=OpponentAgent(llm),  # type: ignore[arg-type]
        judge=JudgeAgent(llm),  # type: ignore[arg-type]
        max_rounds=3,
        turn_delay_seconds=3.0,
        sleep_fn=fake_sleep,
    )
    stage_events: list[str] = []
    turn_ids: list[str] = []

    async def on_stage(stage: str) -> None:
        stage_events.append(stage)

    async def on_turn(turn) -> None:
        turn_ids.append(turn.turn_id)

    prop, opp, verdict = await engine.run(
        ValidationCreateInput(
            problemStatement="A novel workflow for verifying hackathon originality."
        ),
        _sample_retrieval(),
        on_stage_start=on_stage,
        on_turn=on_turn,
    )

    assert llm.call_order == [
        "ProponentArgument",
        "OpponentArgument",
        "JudgeInterventionDraft",
        "ProponentArgument",
        "OpponentArgument",
        "JudgeRoundCheckDraft",
        "ProponentArgument",
        "OpponentArgument",
        "JudgeVerdictDraft",
    ]
    assert sleeps == [3.0] * 8
    assert turn_ids == [
        "r1-proponent",
        "r1-opponent",
        "r1-judge",
        "r2-proponent",
        "r2-opponent",
        "r3-proponent",
        "r3-opponent",
    ]
    assert prop.role == "PROPONENT"
    assert opp.role == "OPPONENT"
    assert verdict.role == "JUDGE"
    assert len(verdict.recommendations) == 10


async def test_debate_stops_early_after_round_two_when_no_new_evidence() -> None:
    llm = _RecordingLLM(allow_round_3=False)
    engine = DebateEngine(
        proponent=ProponentAgent(llm),  # type: ignore[arg-type]
        opponent=OpponentAgent(llm),  # type: ignore[arg-type]
        judge=JudgeAgent(llm),  # type: ignore[arg-type]
        max_rounds=3,
        turn_delay_seconds=0.0,
    )
    turn_ids: list[str] = []

    await engine.run(
        ValidationCreateInput(
            problemStatement="A novel workflow for verifying hackathon originality."
        ),
        _sample_retrieval(),
        on_turn=lambda t: _append_async(turn_ids, t.turn_id),
    )

    assert turn_ids == [
        "r1-proponent",
        "r1-opponent",
        "r1-judge",
        "r2-proponent",
        "r2-opponent",
        "r2-judge-decision",
    ]
    assert llm.call_order[-1] == "JudgeVerdictDraft"


async def _append_async(target: list[str], value: str) -> None:
    target.append(value)


async def test_debate_engine_routes_debate_client_and_exclusive_judge_client() -> None:
    debate_llm = _RecordingLLM(allow_round_3=False)
    judge_llm = _RecordingLLM(allow_round_3=False)
    engine = DebateEngine.from_clients(
        debate_client=debate_llm,  # type: ignore[arg-type]
        judge_client=judge_llm,  # type: ignore[arg-type]
        turn_delay_seconds=0.0,
    )

    await engine.run(
        ValidationCreateInput(
            problemStatement="A novel workflow for verifying hackathon originality."
        ),
        _sample_retrieval(),
    )

    assert debate_llm.call_order == [
        "ProponentArgument",
        "OpponentArgument",
        "ProponentArgument",
        "OpponentArgument",
    ]
    assert judge_llm.call_order == [
        "JudgeInterventionDraft",
        "JudgeRoundCheckDraft",
        "JudgeVerdictDraft",
    ]


async def test_debate_round_two_rate_limit_gracefully_delivers_final_verdict() -> None:
    """If Round 2/3 still hits 429 after retries, Judge evaluates completed turns."""
    from app.core.errors import RateLimitExceededError

    class _Round2RateLimitedLLM(_RecordingLLM):
        def __init__(self) -> None:
            super().__init__(allow_round_3=True)
            self._opponent_calls = 0

        async def generate_structured(self, *, system_prompt, user_prompt, output_schema):  # type: ignore[no-untyped-def]
            if output_schema is OpponentArgument:
                self._opponent_calls += 1
                if self._opponent_calls == 2:
                    raise RateLimitExceededError(
                        "AI provider rate limit exceeded. Please try again shortly."
                    )
            return await super().generate_structured(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                output_schema=output_schema,
            )

    llm = _Round2RateLimitedLLM()
    engine = DebateEngine.from_clients(
        debate_client=llm,  # type: ignore[arg-type]
        judge_client=llm,  # type: ignore[arg-type]
        turn_delay_seconds=0.0,
    )
    turn_ids: list[str] = []

    prop, opp, verdict = await engine.run(
        ValidationCreateInput(
            problemStatement="A novel workflow for verifying hackathon originality."
        ),
        _sample_retrieval(),
        on_turn=lambda t: _append_async(turn_ids, t.turn_id),
    )

    assert prop.role == "PROPONENT"
    assert opp.role == "OPPONENT"
    assert verdict.role == "JUDGE"
    assert len(verdict.recommendations) == 10
    assert turn_ids == [
        "r1-proponent",
        "r1-opponent",
        "r1-judge",
        "r2-proponent",
        "r2-judge-ratelimit",
    ]
