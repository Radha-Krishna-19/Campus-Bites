"""Staff management, reports, meal suggestions and the health check."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query

from .. import schemas as s
from ..deps import AnyActor, CtxDep, CustomerActor, ManagerActor
from ..services import assistant, catalog, reports, staff

router = APIRouter()


@router.get("/health", tags=["health"])
async def health(ctx: CtxDep):
    await ctx.db.command("ping")
    return {"ok": True}


@router.post("/users/invite", status_code=202, tags=["staff"])
async def invite(body: s.InviteIn, ctx: CtxDep, actor: ManagerActor):
    return {"invite": await staff.invite(ctx, actor, body.email, body.role, body.canteen_id)}


@router.get("/users", tags=["staff"])
async def users(
    ctx: CtxDep,
    actor: ManagerActor,
    search: Annotated[str, Query(max_length=60)] = "",
    skip: Annotated[int, Query(ge=0, le=100_000)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
):
    return await staff.list_users(ctx, actor, search, skip, limit)


@router.patch("/users/{user_id}", tags=["staff"])
async def update_user(user_id: s.Id, body: s.UserUpdate, ctx: CtxDep, actor: ManagerActor):
    change = body.model_dump(exclude_unset=True)
    return {"user": await staff.update_user(ctx, actor, user_id, change)}


@router.get("/reports/sales", tags=["reports"])
async def sales(
    start: date, end: date, ctx: CtxDep, actor: ManagerActor, canteen_id: s.Slug | None = None
):
    return await reports.sales(ctx, actor, start, end, canteen_id)


@router.get("/reports/spending", tags=["reports"])
async def spending(ctx: CtxDep, actor: CustomerActor):
    return await reports.spending(ctx, actor)


async def _orderable(ctx, canteen_id: str | None) -> list[dict]:
    ids = [canteen_id] if canteen_id else [c["id"] for c in await catalog.list_canteens(ctx)]
    return [i for cid in ids for i in await catalog.menu(ctx, cid) if not i["sold_out"]]


@router.post("/assistant/mood", tags=["assistant"])
async def mood(body: s.MoodIn, ctx: CtxDep, actor: AnyActor):
    return assistant.suggest(body.text, await _orderable(ctx, body.canteen_id))


@router.post("/assistant/week", tags=["assistant"])
async def week(body: s.DietPlanIn, ctx: CtxDep, actor: AnyActor):
    items = await _orderable(ctx, None)
    return assistant.week_plan(items, body.protein_goal, body.carbs_goal, body.calories_goal)
