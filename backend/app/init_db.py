"""一次性脚本：创建所有数据库表"""
from app.database import Base, engine
from app.models import audio_file, invitation_code, job, meeting_minutes, task, transcription, user, voiceprint, app_version


def init_db():
    Base.metadata.create_all(bind=engine)
    print("所有表创建完成")


if __name__ == "__main__":
    init_db()
