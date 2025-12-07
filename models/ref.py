from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from settings.database import Base


class Ref(Base):
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"),primary_key=True)
    referrer_id: Mapped[str | None] = mapped_column(String)
    referral_count: Mapped[int] = mapped_column(default=0,server_default="0")
   
    
    user: Mapped["User"] = relationship(
        "User",
        back_populates="ref",
        uselist=False,
    )

   

