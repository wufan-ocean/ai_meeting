from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Boolean, text as sql_text

from app.database import Base


class InvitationCode(Base):
    __tablename__ = "invitation_codes"

    id = Column(String(32), primary_key=True)
    code = Column(String(32), unique=True, nullable=False, index=True)
    creator_id = Column(Integer, nullable=False, index=True)
    max_uses = Column(Integer, nullable=True)
    used_count = Column(Integer, nullable=False, default=0)
    expires_at = Column(DateTime, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, server_default=sql_text("CURRENT_TIMESTAMP"))

    @property
    def is_valid(self) -> bool:
        if not self.is_active:
            return False
        if self.expires_at and self.expires_at < datetime.now():
            return False
        if self.max_uses is not None and self.used_count >= self.max_uses:
            return False
        return True