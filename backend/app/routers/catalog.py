from fastapi import APIRouter

from .. import schemas as s
from ..deps import AdminActor, CtxDep, KitchenActor, ManagerActor, limit_by_ip
from ..services import catalog

# Menus are public: anyone may look, only members may order.
router = APIRouter(tags=["canteens"], dependencies=[limit_by_ip("catalog", 1200, 60)])


def sent(body) -> dict:
    """Only the fields that were really in the request."""
    return body.model_dump(exclude_unset=True)


@router.get("/canteens")
async def canteens(ctx: CtxDep):
    return {"canteens": await catalog.list_canteens(ctx)}


@router.get("/admin/canteens")
async def all_canteens(ctx: CtxDep, actor: AdminActor):
    return {"canteens": await catalog.list_canteens(ctx, include_inactive=True)}


@router.post("/canteens", status_code=201)
async def create_canteen(body: s.CanteenIn, ctx: CtxDep, actor: AdminActor):
    return {"canteen": await catalog.create_canteen(ctx, body.model_dump())}


@router.patch("/canteens/{canteen_id}")
async def update_canteen(
    canteen_id: s.Slug, body: s.CanteenUpdate, ctx: CtxDep, actor: ManagerActor
):
    return {"canteen": await catalog.update_canteen(ctx, actor, canteen_id, sent(body))}


@router.post("/canteens/{canteen_id}/pause")
async def pause(canteen_id: s.Slug, body: s.PauseIn, ctx: CtxDep, actor: KitchenActor):
    change = {"orders_paused": body.paused}  # the busy crew can stop new orders
    return {"canteen": await catalog.update_canteen(ctx, actor, canteen_id, change)}


@router.get("/canteens/{canteen_id}/slots")
async def slots(canteen_id: s.Slug, ctx: CtxDep):
    return await catalog.slots(ctx, canteen_id)


@router.get("/canteens/{canteen_id}/menu")
async def menu(canteen_id: s.Slug, ctx: CtxDep):
    return {"items": await catalog.menu(ctx, canteen_id)}


@router.post("/canteens/{canteen_id}/menu", status_code=201)
async def create_item(canteen_id: s.Slug, body: s.MenuItemIn, ctx: CtxDep, actor: ManagerActor):
    return {"item": await catalog.create_item(ctx, actor, canteen_id, body.model_dump())}


@router.patch("/menu/{item_id}")
async def update_item(item_id: s.Id, body: s.MenuItemUpdate, ctx: CtxDep, actor: ManagerActor):
    return {"item": await catalog.update_item(ctx, actor, item_id, sent(body))}


@router.post("/menu/{item_id}/availability")
async def availability(item_id: s.Id, body: s.AvailabilityIn, ctx: CtxDep, actor: KitchenActor):
    return {"item": await catalog.update_item(ctx, actor, item_id, {"available": body.available})}


@router.post("/menu/{item_id}/counter-sale")
async def counter_sale(item_id: s.Id, body: s.CounterSaleIn, ctx: CtxDep, actor: KitchenActor):
    return {"item": await catalog.counter_sale(ctx, actor, item_id, body.qty)}


@router.delete("/menu/{item_id}", status_code=204)
async def archive_item(item_id: s.Id, ctx: CtxDep, actor: ManagerActor):
    await catalog.archive_item(ctx, actor, item_id)
