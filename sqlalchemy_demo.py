from datetime import datetime
from unittest import result

from fastapi.routing import APIRoute
from sqlalchemy import create_engine, Integer, String, DateTime, func, insert, update, delete, select, and_, or_
from sqlalchemy.orm import Mapped, mapped_column, DeclarativeBase, Session


# 1. 将模型基类与映射类拷贝进来,  这里包含了Base类和AiMessage类
class Base(DeclarativeBase):
    pass


class AiMessage(Base):
    # 定义实体类与之映射的表名，
    __tablename__ = "ai_message"  # 指定表名
    __table_args__ = {'comment':'交互消息表'}
    # 属性名: Mapped[对象属性类型] = mapped_column(类型(SQLALchemy中的类型), 是否为空, 是否主键, 字段注释)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment='主键')
    # 可以通过default给字段设置默认值
    session_id: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="user")
    content: Mapped[str] = mapped_column(String(500), nullable=False,comment='消息内容')
    create_time: Mapped[datetime] = mapped_column(DateTime, nullable=False, comment='创建时间' ,default=func.now())

    # 为了打印方便, 添加__repr__魔术方法
    def __repr__(self):
        return f"<AiMessage(id={self.id}, session_id={self.session_id}, role={self.role}, content={self.content}, create_time={self.create_time})>"


# 2. 创建SQLAlchemy引擎, 管理数据库连接、配置信息. 使用sqlalchemy 里的create_engine()
engine = create_engine("mysql+pymysql://root:1234@localhost:3306/db1", echo=True)  # echo=True : 由连接产生的 SQL 语句, 会输出在日志中;

# 如果表不存在, 执行这行代码可自动创建表
# Base.metadata.create_all(engine)


    # 3. 执行操作 - 新增数据,创建session对象，默认会开启事务
    # 3.1 获取操作数据库的会话对象session. 使用sqlalchemy.orm里的Session
# with Session(engine) as session:
    #     # 4. 使用session来操作表中的数据
    #     session.add(AiMessage(session_id=1,role="assistant",content="你笑什么呢"))
    #     session.add(AiMessage(session_id=1,role="user",content="就是好笑呀~",create_time=datetime.now()))
    #     # 5. 提交事务与关闭连接
    #     session.commit()

#----------------操作表中的数据session.execute()-----------------------
# 添加数据：insert()
# with Session(engine) as session:
    # 添加一行数据
    # session.execute(
    #     insert(AiMessage).values(session_id=2,role="user",content="你好呀")
    # )
    #
    # 批量添加 【了解】 只执行了一次的insert语句，insert into 表名 values(),()......
    # 缺点：数据列表时，只能使用dict类型
    # session.execute(
    #     insert(AiMessage),
    #     [
    #         {"session_id":"3","role":"user","content":"你好呀，我是小黑","create_time":datetime.now()},
    #         {"session_id":"3","role":"assistant","content":"你好呀，我是你的好朋友，我记住你了小黑。","create_time":datetime.now()}
    #     ]
    # )
    # 新增
    # session.add(
    #     AiMessage(session_id=1, role="assistant", content="你笑什么呢~", create_time=datetime.now())
    # )
    # 批量添加：执行了两次insert 语句
    # session.add_all([
    #     AiMessage(content="你好，我是小黄"),
    #     AiMessage(content="你好呀，我是你的好朋友，我记住你了，小黄",role="assistant")
    # ])
    # session.commit()

# 更新数据操作
# with Session(engine) as session:
    # session.execute(
    #     update(AiMessage).where(AiMessage.id==8).values(content="不吃猪脚饭，减脂")
    # )

    # 批量更新，传递的数据只能是dict且，必须有id，id作为更新条件
    # session.execute(
    #     update(AiMessage),
    #     [
    #         {"id":8,"content":"每天都要好好吃饭"},
    #         {"id":11,"content":"还有就是不要熬夜，天天开心"}
    #     ]
    # )
    #
    # session.commit()

# 删除数据操作
# with Session(engine) as session:
#     session.execute(
#         # delete(AiMessage).where(AiMessage.id>8)
#         # delete from 表名 where id in (,.....)
#         delete(AiMessage).where(AiMessage.id.in_([1,2,3]))
#     )
#     session.commit()

# 脏跟踪dirty track特性
# with Session(engine) as session:
#     #通过id查询数据
#     aimessage = session.get(AiMessage,7)
#     #属性赋值
#     aimessage.content = "cccccc"
#     # 先执行flush，就会更新语句，再commit
#     session.commit()


#----------------------查询--------------------------
# with Session(engine) as session:
# 查询所有字段
# 查询结果 result = session.execute(select(AiMessage)).scalars().all()得到的是list[实例对象，实例对象]
#     result = session.execute(
#         select(AiMessage)
#     )
#     result = result.scalars().all()  # list[实例对象，实例对象.....]
#     print(type(result))
#     print(result)
#     session.commit()

# 查询指定字段
#查询所有的 id, role, content 字段的值 select id, role, content from ... 【查询的每一条数据封装到Row  是类似元组结构】
    # result = session.execute(
    #     select(AiMessage.id,AiMessage.role,AiMessage.content)
    # )
    # result = result.all()  #  映射成Row对象 (支持索引访问, 也支持基于属性名(字段名)访问)
    # for item in result:
    #     print(type(item))
    #     # print(f"id:{item[0]},role:{item[1]},content:{item.content}")
    #     print(item[0], ":",item.content)


    # results = session.execute(select(AiMessage.role, AiMessage.content)).mappings().all()  # 映射成字典
    # for message in results:
    #     print(message)
    # session.commit()


#-------------------------条件查询----------------------------
#单条件查询
# with Session(engine) as session:
    # 查询content中 “喜欢” 的数据
    # result = session.execute(
    #     select(AiMessage).where(AiMessage.content.like('%喜欢%')))
    # for item in result.scalars().all():
    #     print(item)
    # 查询id为1的数据
    # result = session.execute(
    #     select(AiMessage).where(AiMessage.id==4))
    # print(result.scalars().one())
    # session.commit()

# 多条件查询 (and)
# with Session(engine) as session:
    # 查询 session_id 为1 , 并且 role 为 'user' 的消息
    # 方式一:默认多个条件就是and连接
    # result = session.execute(
    #     select(AiMessage).where(AiMessage.session_id == 1,AiMessage.role == "user"))
    # for message in result.scalars().all():
    #     print(message)
    # 方式二:可以使用and_函数来组装多个条件
    # result = session.execute(
    #     select(AiMessage).where(and_(AiMessage.session_id == 1,AiMessage.role == "user")))
    # for message in result.scalars().all():
    #     print(message)
    # session.commit()

# 多条件查询 (or)
# with Session(engine) as session:
#     #查询id为8，或者 role 为'user'的消息
#     result = session.execute(
#         select(AiMessage).where(or_(AiMessage.session_id == 8, AiMessage.role == 'user')))
#     for message in result.scalars().all:
#         print(message)
#     session.commit()

# ----------------------- 排序查询---------------------------
with Session(engine) as session:
    # 查询 id为1, 或者role为'user'的消息, 并根据创建时间进行倒序排序, 创建时间相同, 再根据id升序排序
    result = session.execute(
        select(AiMessage).where(or_(AiMessage.session_id == 1,AiMessage.role =='user'))
        .order_by(AiMessage.create_time.desc(),AiMessage.id.asc()))
    for message in result.scalars().all():
        print(message)
    session.commit()

# 分页查询
# with Session(engine) as session:
#     # 8. 分页查询 - 查询 id 为8 , 或者 role 为 'user' 的消息, 返回第一页数据, 每页展示5条记录. ---> limit 0,5 ---> offset(起始索引).limit(每页展示记录数)
#     results = session.execute(
#         select(AiMessage).where(or_(AiMessage.session_id == 1, AiMessage.role == 'user')).offset(2).limit(2))
#     for message in results.scalars().all():
#         print(message)
#     session.commit()