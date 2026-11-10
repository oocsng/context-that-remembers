"""Gói ngữ cảnh dựng từ sổ xưng hô (DRPG): chỉ nhân vật có mặt trên trang và các cạnh của họ."""
from __future__ import annotations

from ..data_model import ContextPack
from .t3_drpg import DRPG


def build_context_pack(drpg: DRPG, page_id: str, time_label: str,
                       present_entities: list[str], scene_label: str = "present",
                       address_lines: list[str] | None = None) -> ContextPack:
    cards = [drpg.nodes[eid].card() for eid in present_entities if eid in drpg.nodes]
    warnings = []
    if time_label == "flashback":
        warnings.append("đang trong hồi tưởng — giữ thì quá khứ, không cập nhật quan hệ hiện tại")
    return ContextPack(
        page_id=page_id,
        time_label=time_label,
        character_cards=cards,
        relation_lines=drpg.subgraph_lines(present_entities),
        warnings=warnings, scene_label=scene_label,
        address_lines=list(address_lines or []),
    )
