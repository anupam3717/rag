from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class OwnerRef:
    """Identifies who is asking: a logged-in user or an anonymous visitor.

    `id` is always the DB row id (app_users.id or anonymous_visitors.id),
    never the anonymous_uuid — that distinction matters for FK columns and
    for building the vector-store ownership filter.
    """

    kind: Literal["user", "anonymous"]
    id: int

    @property
    def is_user(self) -> bool:
        return self.kind == "user"

    def as_column_filter(self) -> dict:
        return {"user_id": self.id} if self.is_user else {"anonymous_visitor_id": self.id}
