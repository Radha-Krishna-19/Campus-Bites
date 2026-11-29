from typing import Annotated

from fastapi import APIRouter, Query, Response

from .. import schemas as s
from ..deps import AnyActor, CtxDep, CustomerActor, KeyDep, KitchenActor, ManagerActor
from ..services import checkout, orders

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("/quote")
async def quote(body: s.CheckoutIn, ctx: CtxDep, actor: CustomerActor):
    return await checkout.quote(ctx, actor, body.model_dump()["orders"])


@router.post("/checkout", status_code=201)
async def place(body: s.CheckoutIn, res: Response, ctx: CtxDep, actor: CustomerActor, key: KeyDep):
    made, replayed = await checkout.checkout(ctx, actor, body.model_dump()["orders"], key)
    if replayed:
        res.status_code = 200
    return {"orders": [orders.view(ctx, o, actor) for o in made], "replayed": replayed}


@router.get("/mine")
async def mine(
    ctx: CtxDep,
    actor: CustomerActor,
    skip: Annotated[int, Query(ge=0, le=10_000)] = 0,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
):
    return {"orders": await orders.mine(ctx, actor, skip, limit)}


@router.get("/board/{canteen_id}")
async def board(canteen_id: s.Slug, ctx: CtxDep, actor: KitchenActor):
    return {"orders": await orders.board(ctx, actor, canteen_id)}


@router.get("/{order_id}")
async def one(order_id: s.Id, ctx: CtxDep, actor: AnyActor):
    return {"order": orders.view(ctx, await orders.find(ctx, actor, order_id), actor)}


@router.post("/{order_id}/advance")
async def advance(order_id: s.Id, body: s.AdvanceIn, ctx: CtxDep, actor: KitchenActor):
    return {"order": await orders.advance(ctx, actor, order_id, body.to)}


@router.post("/{order_id}/undo")
async def undo(order_id: s.Id, ctx: CtxDep, actor: KitchenActor):
    return {"order": await orders.undo(ctx, actor, order_id)}


@router.post("/{order_id}/cancel")
async def cancel(order_id: s.Id, body: s.CancelIn, ctx: CtxDep, actor: AnyActor):
    return {"order": await orders.cancel(ctx, actor, order_id, body.reason)}


@router.post("/{order_id}/collect")
async def collect(order_id: s.Id, body: s.CollectIn, ctx: CtxDep, actor: KitchenActor):
    return {"order": await orders.collect(ctx, actor, order_id, body.code)}


@router.post("/{order_id}/collect-without-code")
async def override(order_id: s.Id, body: s.OverrideIn, ctx: CtxDep, actor: ManagerActor):
    return {"order": await orders.collect_without_code(ctx, actor, order_id, body.reason)}
