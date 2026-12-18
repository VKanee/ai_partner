from datetime import datetime
import json
from typing import Any
import os
from urllib.request import Request
import logging

from fastapi import FastAPI, Depends
from fastapi.encoders import jsonable_encoder
from openai.resources.chat.completions import messages
from pydantic import BaseModel
from openai import OpenAI
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from starlette.responses import JSONResponse

from db import AiPreset, get_db_session, AiSession, AiMessage

# 使用日志框架
#1. 导入模块logging
#2. 配置日志的级别与输出格式
#3. 使用logging打印日志：
#   logging.info()记录流程种关键数据：比如：打印订单的id. 登录者的id,.......【注意】不能是敏感数据，密码
#   logging.error 记录异常信息

#=================== 初始化 ==================
logging.basicConfig(
    # 配置日志的级别：由低到高
    level=logging.DEBUG,
    # 输出的内容格式
    # asctime 日期时间，levelname：日志级别， filename：当前模块的文件名 ，lineno第几行输出日志信息，message=日志信息(logging.info("日志信息"))
    format="%(asctime)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s"
)
# 创建会话存储目录
SESSION_DIR = "sessions"
if not os.path.exists(SESSION_DIR):
    # 如果目录不存在则创建目录
    os.mkdir(SESSION_DIR)

# 系统提示词模板
SYSTEM_PROMPT_TEMPLATE = """你叫 %s，现在是用户的真实伴侣，请完全代入伴侣角色。
    规则：
        1. 每次只回1条消息
        2. 禁止任何场景或状态描述性文字
        3. 匹配用户的语言
        4. 回复简短，像微信聊天一样
        5. 有需要的话可以用❤️🌸等emoji表情
        6. 用符合伴侣性格的方式对话
        7. 回复的内容, 要充分体现伴侣的性格特征
        8. 不要太肉麻（比如想你之类的，就日常聊天）
    伴侣性格：
        - %s
    你必须严格遵守上述规则来回复用户。
    """
client = OpenAI(
        api_key=os.environ["DEEPSEEK_API_KEY"],
        base_url="https://api.deepseek.com",
        timeout=60.0,
    )

#===========================定义模型类=============================
# 统一响应结果
class ApiResponse(BaseModel):
    # 业务状态码
    code:int=200
    # 提示信息
    message:str = "操作成功"
    # Any代表任意类型
    data:Any=None

# 接收创建会话的请求数据
class CreateSessionRequest(BaseModel):
    nick_name : str
    nature : str

# 聊天时提交过来的数据
class ChatRequest(CreateSessionRequest):
    message: str  # 用户的问题
    session_name: str  # 会话名称


# ==================工具类===================
def generate_session_name():
    # 2026-05-29 15-30-00
    return datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
def get_session_filename(session_name):
    return f"{SESSION_DIR}/{session_name}.json"

app = FastAPI(title="AI智能伴侣", description="一款基于人工智能的情感陪伴应用", version="1.0.0")     # 创建FastAPI实例


#===============================接口功能==========================
@app.get("/api/presets")
async def get_presets(session:AsyncSession = Depends(get_db_session)):
    logging.info("加载预设信息.............")

    # 从数据库中读取
    # 查询ai_preset
    # session.execute(select(AiPreset)).scalars().all() =>list[实参对象]
    # 查询
    result = await session.execute(select(AiPreset))
    logging.info(f"查询预设列表：{result}")
    # 转成json数据格式
    presets_list = jsonable_encoder(result.scalars().all())

    return ApiResponse(code=200,message="查询成功",data=presets_list)
"""
ApiResponse{
  code:200,
  message: 查询成功
  #data: presets_list 是一个列表 []
  data: [
      {
        "id": 1,
        "name": "东北甜妹",
        "nick_name": "小甜甜",
        "nature": "活泼开朗的东北姑娘，说话直爽，爱唠嗑，带点大碴子味儿，特别热情暖心",
        "sort_order": 1
      }
  ]
}
"""

# 创建会话
@app.post("/api/sessions",summary="创建新会话",response_model=ApiResponse)
def create_session(request:CreateSessionRequest,session:AsyncSession=Depends(get_db_session)):
    logging.info(f"创建会话:{request}")
    #1. 组成要存储的数据字典
    # 生成会话名称
    session_name = generate_session_name()
    # 添加数据到ai_session表
    session.add(
        AiSession(
            session_name=session_name,nick_name=request.nick_name,nature=request.nature,
            create_time=datetime.now(),update_time=datetime.now()
        )
    )
    # 3. 响应结果给前端
    return ApiResponse(message="创建会话成功", data=session_name)

# 获取会话列表
@app.get("/api/sessions",summary="获取会话列表",response_model=ApiResponse)
async def list_sessions(session:AsyncSession = Depends(get_db_session)):
    logging.info("获取会话列表")
    result = await session.execute(
        select(AiSession.session_name).order_by(AiSession.session_name.desc())
    )

    filenames = result.scalars().all()
    # 从数据库查询ai_session.session_name

    # 4. 返回数据
    return ApiResponse(message="获取会话列表成功",data=filenames)


# 用户聊天
@app.post("/api/chat", summary="聊天", response_model=ApiResponse)
async def chat(request: ChatRequest, session:AsyncSession=Depends(get_db_session)):
    logging.info(f"与AI交互: {request.session_name}:{request.message}:{request.nick_name}:{request.nature}")
    # 用户提问的时间
    start_time = datetime.now()
    # 通过会话名称查询会话信息，才能得到会话session_id
    # 1. 通过会话名称查询会话信息
    result = await session.execute(
        # 通过会话名称查询会话信息
        select(AiSession).where(AiSession.session_name == request.session_name)
    )
    #  # 会话实例数据  result.all() => [(实例对象,)(实例对象,)] result.scalars().all() => [实例对象,实例对象...]
    session_data = result.scalars().one()

    # 从数据库表中读取聊天记录ai_message,查询条件 session_id=?
    # 2.查询聊天记录ai_message,条件是session_id=会话的id，按创建时间升序
    result = await session.execute(
        select(AiMessage.role, AiMessage.content).where(AiMessage.session_id == session_data.id)
    )
    # mappings [{"role":xxx,"content":"xxx"},{}]
    message_list = result.mappings().all()
    # 系统提示词
    system_prompt = SYSTEM_PROMPT_TEMPLATE%(request.nick_name,request.nature)
    # 拼接消息：系统提示词，历史聊天记录，用户问题
    message_list = [
        {"role":"system", "content": system_prompt},
        # 问？本来的用户消息解包，然后和接下来的用户的问题一起发送给大模型？**问？
        *message_list,
        {"role":"user","content": request.message}
    ]
    #3.发送给大模型
    response = client.chat.completions.create(
        model="deepseek-flash",
        messages=message_list,
        stream=False,
        extra_body={"thinking": {"type": "disabled"}}
    )
    # 大模型回答的时间
    response_time = datetime.now()
    #4. 大模型回答的内容,字符串
    llm_response = response.choices[0].message.content
    # print(f"<---- AI大模型响应的数据: {llm_response}")
    logging.info(f"<---- AI大模型响应的数据: {llm_response}")


   # 添加聊天记录 ai_message
    session.add_all([
        #用户的问题
        AiMessage(session_id=session_data.id,role="user",content=request.message,create_time=start_time),
        # 大模型回答的内容
        AiMessage(session_id=session_data.id,role="assistant",content=llm_response,create_time=response_time)
    ])
    #8.返回给前端
    return ApiResponse(message="请求成功",data=llm_response)

# 加载指定的会话内容
@app.get("/api/sessions/{session_name}",summary="加载指定的会话内容",response_model=ApiResponse)
# /api/sessions/2026-05-25_10-47-15 => session_name=?2026-05-25_10-47-15
async def show_session(session_name: str,session:AsyncSession=Depends(get_db_session)):
    # print(f"获取会话信息: {session_name}")
    logging.info(f"获取会话信息: {session_name}")
   # 1.通过会话名从查询会话信息
    result = await session.execute(
        select(AiSession).where(AiSession.session_name == session_name)
    )
    # result.all() => [(实例对象,)(实例对象,)] result.scalars().all() => [实例对象,实例对象...]
    session_data = result.scalars().one()
    # 2.查询聊天记录ai_message,条件是session_id=会话的id,按创建时间降序
    result = await session.execute(
        select(AiMessage.role,AiMessage.content).where(AiMessage.session_id == session_data.id)
    )
    # mappings [{"role":xxx,"content":"xxx"},{}]
    message_list = result.mappings().all()
    # 3.组装内容
    response_data = {
        "nick_name":session_data.nick_name,
        "nature":session_data.nature,
        "session":session_name,
        "message":message_list
    }
    #2. 把内容进行返回
    return ApiResponse(message="获取会话信息成功",data=jsonable_encoder(response_data))

# 删除指定的会话
@app.delete("/api/sessions/{session_name}",summary="删除指定的会话内容",response_model=ApiResponse)
# /api/sessions/2026-05-25_10-47-15 => session_name=?2026-05-25_10-47-15
async def delete_session(session_name: str,session:AsyncSession=Depends(get_db_session)):
    # print(f"删除会话: {session_name}")
    # 1.通过会话名从查询会话信息
    result = await session.execute(
        # select * from ai_session where session_name=?
        select(AiSession).where(AiSession.session_name == session_name)
    )
    # result.all() => [(实例对象,)(实例对象,)] result.scalars().all() => [实例对象,实例对象...]
    session_data = result.scalars().one()
    # 删除会话记录，前端传 session_name 可以根据名称删除
    await session.execute(
        delete(AiSession).where(AiSession.id == session_data.id)
    )
    # 删除聊天记录，通过session_id来删除
    await session.execute(
        delete(AiMessage).where(AiMessage.session_id == session_data.id)
    )
    return ApiResponse(message="删除会话成功")

# 统一异常处理
@app.exception_handler(ZeroDivisionError)
def handle_zero_division_error(request:Request ,exc: ZeroDivisionError):
    logging.error(f"处理异常，请求路径: {request.url},异常信息 : {exc}")
    return JSONResponse(content={"code":500,"message":"除零异常"})



# 统一异常处理,兜底
@app.exception_handler(Exception)
def handle_exception(request:Request, exc:Exception):
    # Request，请求对象(封闭了请求协议)
    # Exception 异常对象
    # 给运维人员与开发看
    logging.error(f"处理异常，请求路径 : {request.url} , 异常信息 : {exc}")

    # 使用的是 from starlette.responses import JSONResponse
    return JSONResponse(content={"code":500,"message":"服务器内部错误"})

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000,access_log=False)
