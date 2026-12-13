"""Dynamic multi-round Courtroom Debate Engine and end-to-end validation pipeline runner."""

import asyncio
import logging
from collections.abc import Awaitable, Callable

from app.core.errors import AppError
from app.schemas.common import ValidationRunStatus
from app.schemas.debate import DebateRoundKind, DebateSpeakerRole, DebateTurn
from app.schemas.events import (
    DebateOpponentCompletedEvent,
    DebateProponentCompletedEvent,
    DebateStageStartedEvent,
    DebateTurnCompletedEvent,
    ValidationCompletedEvent,
)
from app.schemas.retrieval import RetrievalSwarmResult
from app.schemas.validation import (
    OpponentArgument,
    ProponentArgument,
    ValidationCreateInput,
    ValidationVerdict,
)
from app.services.debate.judge import JudgeAgent
from app.services.debate.opponent import OpponentAgent
from app.services.debate.proponent import ProponentAgent
from app.services.llm.base import LLMClient
from app.services.llm.rate_limit import is_rate_limit_error
from app.services.retrieval.swarm import RetrievalSwarm
from app.services.validation_store import ValidationStore

logger = logging.getLogger(__name__)

EventPublisher = Callable[[object], Awaitable[None]]


def _sanitize_turn_text(value: str, fallback: str) -> str:
    cleaned = " ".join(value.split()).strip()
    if len(cleaned) >= 10:
        return cleaned
    return fallback


def _opponent_turn(
    *,
    turn_id: str,
    round_number: int,
    round_kind: DebateRoundKind,
    round_label: str,
    replying_to: DebateSpeakerRole | None,
    arg: OpponentArgument,
) -> DebateTurn:
    return DebateTurn(
        turn_id=turn_id,
        round_number=round_number,
        round_kind=round_kind,
        round_label=round_label,
        speaker="OPPONENT",
        replying_to=replying_to,
        headline=_sanitize_turn_text(arg.thesis, "Opponent critique"),
        summary=_sanitize_turn_text(arg.rebuttal_to_proponent, arg.thesis),
        points=[*arg.flaws_and_risks, *arg.saturation_signals],
        cited_evidence_ids=list(arg.cited_evidence_ids),
    )


class DebateEngine:
    """Dynamic up-to-3-round courtroom debate with Judge intervention and pacing."""

    def __init__(
        self,
        proponent: ProponentAgent | None = None,
        opponent: OpponentAgent | None = None,
        judge: JudgeAgent | None = None,
        *,
        debate_client: LLMClient | None = None,
        judge_client: LLMClient | None = None,
        max_rounds: int = 3,
        turn_delay_seconds: float = 3.0,
        sleep_fn: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        if proponent is None:
            if debate_client is None:
                raise ValueError("DebateEngine requires either proponent or debate_client.")
            proponent = ProponentAgent(debate_client)
        if opponent is None:
            if debate_client is None:
                raise ValueError("DebateEngine requires either opponent or debate_client.")
            opponent = OpponentAgent(debate_client)
        if judge is None:
            resolved_judge_client = judge_client or debate_client
            if resolved_judge_client is None:
                raise ValueError("DebateEngine requires judge, judge_client, or debate_client.")
            judge = JudgeAgent(resolved_judge_client)

        self._proponent = proponent
        self._opponent = opponent
        self._judge = judge
        self._max_rounds = max(1, min(3, max_rounds))
        self._turn_delay_seconds = max(0.0, turn_delay_seconds)
        self._sleep = sleep_fn
        self.last_turns: list[DebateTurn] = []

    @classmethod
    def from_clients(
        cls,
        *,
        debate_client: LLMClient,
        judge_client: LLMClient | None = None,
        max_rounds: int = 3,
        turn_delay_seconds: float = 3.0,
        sleep_fn: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> "DebateEngine":
        """Wire debate_client to Proponent/Opponent and judge_client exclusively to Judge."""
        return cls(
            proponent=ProponentAgent(debate_client),
            opponent=OpponentAgent(debate_client),
            judge=JudgeAgent(judge_client or debate_client),
            max_rounds=max_rounds,
            turn_delay_seconds=turn_delay_seconds,
            sleep_fn=sleep_fn,
        )

    async def _pace_next_turn(self) -> None:
        if self._turn_delay_seconds > 0:
            await self._sleep(self._turn_delay_seconds)

    async def run(
        self,
        request: ValidationCreateInput,
        retrieval: RetrievalSwarmResult,
        *,
        on_stage_start: Callable[[str], Awaitable[None]] | None = None,
        on_proponent: Callable[[ProponentArgument], Awaitable[None]] | None = None,
        on_opponent: Callable[[OpponentArgument], Awaitable[None]] | None = None,
        on_turn: Callable[[DebateTurn], Awaitable[None]] | None = None,
    ) -> tuple[ProponentArgument, OpponentArgument, ValidationVerdict]:
        """Execute up to 3 courtroom rounds + Judge intervention + Final Verdict."""
        turns: list[DebateTurn] = []
        seen_evidence_ids: set[str] = set()

        async def record_turn(turn: DebateTurn) -> None:
            turns.append(turn)
            if on_turn:
                await on_turn(turn)

        # Round 1: Opening statements
        if on_stage_start:
            await on_stage_start("PROPONENT")
        r1_prop = await self._proponent.evaluate(request, retrieval, round_kind="OPENING")
        seen_evidence_ids.update(r1_prop.cited_evidence_ids)
        if on_proponent:
            await on_proponent(r1_prop)
        await record_turn(
            DebateTurn(
                turn_id="r1-proponent",
                round_number=1,
                round_kind="OPENING",
                round_label="Round 1: Openings",
                speaker="PROPONENT",
                replying_to=None,
                headline=_sanitize_turn_text(r1_prop.thesis, "Proponent opening statement"),
                summary=_sanitize_turn_text(
                    " ".join(r1_prop.supporting_points[:2]) or r1_prop.thesis,
                    r1_prop.thesis,
                ),
                points=[*r1_prop.supporting_points, *r1_prop.feasibility_highlights],
                cited_evidence_ids=list(r1_prop.cited_evidence_ids),
            )
        )

        await self._pace_next_turn()
        if on_stage_start:
            await on_stage_start("OPPONENT")
        r1_opp = await self._opponent.evaluate(
            request,
            retrieval,
            r1_prop,
            round_kind="OPENING",
        )
        seen_evidence_ids.update(r1_opp.cited_evidence_ids)
        if on_opponent:
            await on_opponent(r1_opp)
        await record_turn(
            _opponent_turn(
                turn_id="r1-opponent",
                round_number=1,
                round_kind="OPENING",
                round_label="Round 1: Openings",
                replying_to="PROPONENT",
                arg=r1_opp,
            )
        )

        latest_prop = r1_prop
        latest_opp = r1_opp
        current_round = 1

        if self._max_rounds >= 2:
            try:
                # Bench Intervention (Judge)
                await self._pace_next_turn()
                if on_stage_start:
                    await on_stage_start("JUDGE")
                intervention = await self._judge.intervene(request, retrieval, r1_prop, r1_opp)
                questions_text = " ".join(intervention.questions)
                await record_turn(
                    DebateTurn(
                        turn_id="r1-judge",
                        round_number=1,
                        round_kind="INTERVENTION",
                        round_label="Bench Intervention (Judge)",
                        speaker="JUDGE",
                        replying_to=intervention.directed_to,
                        headline=_sanitize_turn_text(
                            intervention.biggest_disagreement,
                            "Judge targets unresolved disagreement.",
                        ),
                        summary=_sanitize_turn_text(
                            questions_text,
                            intervention.biggest_disagreement,
                        ),
                        points=list(intervention.questions),
                        cited_evidence_ids=[],
                    )
                )

                # Round 2: Rebuttals
                current_round = 2
                await self._pace_next_turn()
                if on_stage_start:
                    await on_stage_start("PROPONENT")
                r2_prop = await self._proponent.evaluate(
                    request,
                    retrieval,
                    round_kind="REBUTTAL",
                    judge_question=questions_text,
                    opponent_argument=r1_opp,
                )
                r2_new_ids = set(r2_prop.cited_evidence_ids) - seen_evidence_ids
                seen_evidence_ids.update(r2_prop.cited_evidence_ids)
                latest_prop = r2_prop
                if on_proponent:
                    await on_proponent(r2_prop)
                await record_turn(
                    DebateTurn(
                        turn_id="r2-proponent",
                        round_number=2,
                        round_kind="REBUTTAL",
                        round_label="Round 2: Rebuttals",
                        speaker="PROPONENT",
                        replying_to="JUDGE",
                        headline=_sanitize_turn_text(r2_prop.thesis, "Proponent rebuttal"),
                        summary=_sanitize_turn_text(
                            " ".join(r2_prop.supporting_points[:2]) or r2_prop.thesis,
                            r2_prop.thesis,
                        ),
                        points=[*r2_prop.supporting_points, *r2_prop.feasibility_highlights],
                        cited_evidence_ids=list(r2_prop.cited_evidence_ids),
                    )
                )

                await self._pace_next_turn()
                if on_stage_start:
                    await on_stage_start("OPPONENT")
                r2_opp = await self._opponent.evaluate(
                    request,
                    retrieval,
                    r2_prop,
                    round_kind="REBUTTAL",
                    judge_question=questions_text,
                )
                r2_new_ids |= set(r2_opp.cited_evidence_ids) - seen_evidence_ids
                seen_evidence_ids.update(r2_opp.cited_evidence_ids)
                latest_opp = r2_opp
                if on_opponent:
                    await on_opponent(r2_opp)
                await record_turn(
                    _opponent_turn(
                        turn_id="r2-opponent",
                        round_number=2,
                        round_kind="REBUTTAL",
                        round_label="Round 2: Rebuttals",
                        replying_to="PROPONENT",
                        arg=r2_opp,
                    )
                )

                if self._max_rounds >= 3:
                    await self._pace_next_turn()
                    if on_stage_start:
                        await on_stage_start("JUDGE")
                    gate = await self._judge.check_round_continuation(
                        request,
                        turns,
                        has_new_cited_ids=bool(r2_new_ids),
                    )
                    if not gate.has_new_evidence:
                        await record_turn(
                            DebateTurn(
                                turn_id="r2-judge-decision",
                                round_number=2,
                                round_kind="RULING",
                                round_label="Bench Ruling: Early Stop",
                                speaker="JUDGE",
                                replying_to="BOTH",
                                headline="Proceeding directly to Final Verdict after Round 2.",
                                summary=_sanitize_turn_text(
                                    gate.rationale,
                                    "No new evidence IDs or fresh arguments emerged in Round 2.",
                                ),
                                points=[gate.rationale],
                                cited_evidence_ids=[],
                                has_new_evidence=False,
                            )
                        )
                    else:
                        # Round 3: Closing Arguments
                        current_round = 3
                        await self._pace_next_turn()
                        if on_stage_start:
                            await on_stage_start("PROPONENT")
                        r3_prop = await self._proponent.evaluate(
                            request,
                            retrieval,
                            round_kind="CLOSING",
                            opponent_argument=r2_opp,
                        )
                        latest_prop = r3_prop
                        if on_proponent:
                            await on_proponent(r3_prop)
                        await record_turn(
                            DebateTurn(
                                turn_id="r3-proponent",
                                round_number=3,
                                round_kind="CLOSING",
                                round_label="Round 3: Closings",
                                speaker="PROPONENT",
                                replying_to="OPPONENT",
                                headline=_sanitize_turn_text(r3_prop.thesis, "Proponent closing"),
                                summary=_sanitize_turn_text(
                                    " ".join(r3_prop.supporting_points[:2]) or r3_prop.thesis,
                                    r3_prop.thesis,
                                ),
                                points=[
                                    *r3_prop.supporting_points,
                                    *r3_prop.feasibility_highlights,
                                ],
                                cited_evidence_ids=list(r3_prop.cited_evidence_ids),
                                has_new_evidence=True,
                            )
                        )

                        await self._pace_next_turn()
                        if on_stage_start:
                            await on_stage_start("OPPONENT")
                        r3_opp = await self._opponent.evaluate(
                            request,
                            retrieval,
                            r3_prop,
                            round_kind="CLOSING",
                        )
                        latest_opp = r3_opp
                        if on_opponent:
                            await on_opponent(r3_opp)
                        await record_turn(
                            _opponent_turn(
                                turn_id="r3-opponent",
                                round_number=3,
                                round_kind="CLOSING",
                                round_label="Round 3: Closings",
                                replying_to="PROPONENT",
                                arg=r3_opp,
                            )
                        )
            except Exception as exc:
                if not is_rate_limit_error(exc):
                    raise
                logger.warning(
                    "Rate limit persisted during round %d after retries; proceeding to Final "
                    "Verdict with %d completed courtroom turn(s).",
                    current_round,
                    len(turns),
                )
                await record_turn(
                    DebateTurn(
                        turn_id=f"r{current_round}-judge-ratelimit",
                        round_number=current_round,
                        round_kind="RULING",
                        round_label="Bench Ruling: Partial Debate",
                        speaker="JUDGE",
                        replying_to="BOTH",
                        headline=(
                            "Proceeding directly to Final Verdict due to upstream rate limits."
                        ),
                        summary=(
                            f"Completed {len(turns)} turn(s) were preserved and forwarded to the "
                            "Judge for final evaluation."
                        ),
                        points=["Subsequent debate turns were skipped after provider 429 retries."],
                        cited_evidence_ids=[],
                        has_new_evidence=False,
                    )
                )

        # Final Verdict weighing all completed courtroom rounds
        await self._pace_next_turn()
        if on_stage_start:
            await on_stage_start("JUDGE")
        self.last_turns = list(turns)
        verdict = await self._judge.evaluate(
            request,
            retrieval,
            latest_prop,
            latest_opp,
            rounds=turns,
        )
        return latest_prop, latest_opp, verdict


async def execute_validation_pipeline(
    *,
    validation_id: str,
    payload: ValidationCreateInput,
    store: ValidationStore,
    swarm: RetrievalSwarm,
    debate_engine: DebateEngine,
) -> None:
    """Run parallel retrieval then multi-round debate, updating store & SSE events."""

    async def emit(event: object) -> None:
        await store.publish_event(validation_id, event)  # type: ignore[arg-type]

    turns: list[DebateTurn] = []

    try:
        await store.update_state(validation_id, status=ValidationRunStatus.RETRIEVING)
        retrieval_result = await swarm.run(
            payload.problem_statement,
            payload.focus_area,
            emit=emit,
        )
        await store.update_state(validation_id, retrieval=retrieval_result)

        async def handle_stage_start(stage: str) -> None:
            status_map = {
                "PROPONENT": ValidationRunStatus.DEBATING_PROPONENT,
                "OPPONENT": ValidationRunStatus.DEBATING_OPPONENT,
                "JUDGE": ValidationRunStatus.DEBATING_JUDGE,
            }
            await store.update_state(validation_id, status=status_map[stage])
            await emit(DebateStageStartedEvent(stage=stage))  # type: ignore[arg-type]

        async def handle_proponent(arg: ProponentArgument) -> None:
            await store.update_state(validation_id, proponent=arg)
            await emit(DebateProponentCompletedEvent(argument=arg))

        async def handle_opponent(arg: OpponentArgument) -> None:
            await store.update_state(validation_id, opponent=arg)
            await emit(DebateOpponentCompletedEvent(argument=arg))

        async def handle_turn(turn: DebateTurn) -> None:
            turns.append(turn)
            await store.update_state(validation_id, rounds=list(turns))
            await emit(DebateTurnCompletedEvent(turn=turn))

        _, _, verdict = await debate_engine.run(
            payload,
            retrieval_result,
            on_stage_start=handle_stage_start,
            on_proponent=handle_proponent,
            on_opponent=handle_opponent,
            on_turn=handle_turn,
        )
        completed_report = await store.update_state(
            validation_id,
            status=ValidationRunStatus.COMPLETED,
            verdict=verdict,
            rounds=list(turns),
            completed=True,
        )
        if completed_report is not None:
            await emit(ValidationCompletedEvent(report=completed_report))
    except Exception as exc:
        logger.exception("Validation pipeline failed for %s", validation_id)
        if isinstance(exc, AppError):
            code = exc.code
            safe_message = exc.message
        else:
            code = "VALIDATION_EXECUTION_ERROR"
            safe_message = "Validation execution failed due to an unexpected internal error."
        await store.mark_failed(
            validation_id,
            code=code,
            message=safe_message,
        )
