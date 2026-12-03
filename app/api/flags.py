from fastapi import APIRouter, BackgroundTasks, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.exc import TimeoutError as SQLAlchemyTimeoutError

from app.db import SessionDep
from app.evaluation import FlagState, evaluate
from app.history import record_evaluation
from app.models import Flag
from app.schemas import EvaluationRead, FlagCreate, FlagRead, FlagSwitch, RolloutChange

router = APIRouter(prefix="/flags", tags=["flags"])


@router.post("", response_model=FlagRead, status_code=status.HTTP_201_CREATED)
async def create_flag(payload: FlagCreate, session: SessionDep) -> Flag:
    flag = Flag(**payload.model_dump())
    session.add(flag)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A flag with key '{payload.key}' already exists",
        ) from None
    await session.refresh(flag)
    return flag


@router.get("", response_model=list[FlagRead])
async def list_flags(session: SessionDep) -> list[Flag]:
    result = await session.scalars(select(Flag).order_by(Flag.key))
    return list(result)


async def require_flag(key: str, session: SessionDep) -> Flag:
    flag = await session.scalar(select(Flag).where(Flag.key == key))
    if flag is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"Flag '{key}' not found"
        )
    return flag


@router.get("/{key}", response_model=FlagRead)
async def read_flag(key: str, session: SessionDep) -> Flag:
    return await require_flag(key, session)


@router.patch("/{key}", response_model=FlagRead)
async def update_flag(
    key: str, payload: FlagSwitch | RolloutChange, session: SessionDep
) -> Flag:
    flag = await require_flag(key, session)
    if isinstance(payload, FlagSwitch):
        flag.enabled = payload.enabled
    else:
        flag.rollout = payload.rollout
    await session.commit()
    await session.refresh(flag)
    return flag


@router.delete("/{key}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_flag(key: str, session: SessionDep) -> Response:
    flag = await require_flag(key, session)
    await session.delete(flag)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{key}/evaluation", response_model=EvaluationRead)
async def evaluate_flag(
    key: str,
    background_tasks: BackgroundTasks,
    session: SessionDep,
    group: str | None = None,
    user_id: str | None = None,
) -> EvaluationRead:
    try:
        flag = await session.scalar(select(Flag).where(Flag.key == key))
    except SQLAlchemyTimeoutError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Flag lookup timed out",
        ) from None
    state = (
        FlagState(
            key=flag.key,
            enabled=flag.enabled,
            target_group=flag.target_group,
            rollout=flag.rollout,
        )
        if flag
        else None
    )
    decision = evaluate(state, group, user_id)
    background_tasks.add_task(
        record_evaluation,
        state.key if state else None,
        decision.enabled,
        decision.reason,
    )
    return EvaluationRead(key=key, enabled=decision.enabled, reason=decision.reason)
