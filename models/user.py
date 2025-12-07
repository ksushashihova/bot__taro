
from sqlalchemy import BigInteger, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column, relationship
from models.ref import Ref
from settings.database import Base, connection


class User(Base):

    user_id:Mapped[int] = mapped_column(BigInteger,primary_key=True) 
    user_name: Mapped[str|None]
    limit: Mapped[int] = mapped_column(default=3,server_default=text('3'))
    limit_daily: Mapped[int]= mapped_column(default=3,server_default=text('3'))
    notify: Mapped[bool] = mapped_column(default=False, server_default=text('FALSE'))

    ref: Mapped['Ref'] = relationship(
        'Ref',
        back_populates='user',
        uselist=False, 
        lazy='joined' 
    )
    
    @classmethod
    @connection
    async def change_limit(cls,
                    uid: int,
                    action: str,
                    count: int,
                    session: AsyncSession = None,
                    ):
        query = select(cls).filter(cls.user_id == uid)
        rows = await session.execute(query)
        concrete_row = rows.scalar_one_or_none()
        match action:
            case 'add':
                concrete_row.limit += count
            case 'dec':
                concrete_row.limit -= count
        await session.commit()
        return True
    
    @classmethod
    @connection
    async def change_limit_daily(cls,
                    uid: int,
                    action: str,
                    count: int,
                    session: AsyncSession = None,
                    ):
        query = select(cls).filter(cls.user_id == uid)
        rows = await session.execute(query)
        concrete_row = rows.scalar_one_or_none()
        match action:
            case 'add':
                concrete_row.limit_daily += count
            case 'dec':
                concrete_row.limit_daily -= count
        await session.commit()
        return True
    
    @classmethod
    @connection
    async def add(cls, 
            user_id: int,
            user_name:str = None,
            referral_count: int = 0, 
            referrer_id: int = None,
            session: AsyncSession = None) -> dict[str, int]:
        """Этот метод создает нового пользователя в базе данных.

        Args:
            user_id (str): tg id пользователя
            session (AsyncSession, optional): db session. Defaults to None.

        Returns:
            User: новый созданный пользователь

        """
        existed_row = await session.execute(select(cls).where(cls.user_id == user_id))
        user = existed_row.scalars().first() 
        if user:
            return user

        
        new_user = User(user_id=user_id, user_name=user_name)
    
        session.add(new_user)
        await session.flush() # Промежуточный шаг для получения user.id без коммита
    
        profile = Ref(
            user_id = new_user.user_id,
            referral_count=referral_count,
            referrer_id=referrer_id,
           
        )
    
        session.add(profile)
        await session.commit()
        print(f'Создан пользователь с ID {new_user.user_id}и ему присвоен реферал с ID {profile.user_id}')

        return {'user_id': new_user.user_id, 'profile_id': profile.user_id}
    
    @classmethod
    @connection
    async def get_limit_by_id(cls, user_id: int, session: AsyncSession = None):  # в бейзе один сделать 
        rows = await session.execute(select(cls).where(cls.user_id == user_id))
        obj = rows.scalars().first()
        return obj.limit
    @classmethod
    @connection
    async def get_by_notify(cls, user_id: int, session: AsyncSession = None):
        rows = await session.execute(select(cls).where(cls.user_id == user_id))
        obj = rows.scalars().first()
        return obj.notify
    
    @classmethod
    @connection
    async def get_by_limit_daily(cls, user_id: int, session: AsyncSession = None):  
        rows = await session.execute(select(cls).where(cls.user_id == user_id))
        obj = rows.scalars().first()
        return obj.limit_daily
    def __repr__(self):
        return f'[{self.id}]|{self.user_id}] {self.user_name} | {self.limit}'

