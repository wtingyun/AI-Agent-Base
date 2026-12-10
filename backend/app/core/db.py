from sqlmodel import Session, SQLModel, create_engine

from app.core.config import settings

# 创建数据库引擎，使用配置文件中的数据库连接地址
engine = create_engine(settings.database_url, echo=False)


def init_db() -> None:
    from app import models  # noqa: F401  确保表被注册

    SQLModel.metadata.create_all(engine)


# Session()：数据库会话类，用于执行增删改查操作
def get_session():
    with Session(engine) as session:
        yield session
