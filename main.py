from datetime import datetime
import json
from typing import Any
import os
from urllib.request import Request
import logging

from fastapi import FastAPI
from openai.resources.chat.completions import messages
from pydantic import BaseModel
from openai import OpenAI
from starlette.responses import JSONResponse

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
def get_presets():
    logging.info("加载预设信息.............")
    logging.debug("debug:加载预设列表。。。。。。")
    # a = 10/0
    l1 = [0,1,2]
    a = l1[3]
    #1. 读取文件内容
    with open("data/companion_presets.json","r",encoding="utf-8")as f:
        presets_list = json.load(f)
    # 2. 排序, 列表里是一个个字典，按字典中某个字段来排序，字典名[key]
       # item 就是列表里的字典
    presets_list.sort(key=lambda item :item["sort_order"])
    # 3.返回给前端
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
def create_session(request:CreateSessionRequest):
    logging.info(f"创建会话:{request}")
    #1. 组成要存储的数据字典
    # 生成会话名称
    session_name = generate_session_name()
    session_data={
        "nick_name" : request.nick_name,
        "nature":request.nature,
        "messages":[],
        "session_name":session_name
    }

    #2.写入文件 2026-05-29_15-30-00.json
    with open(get_session_filename(session_name), "w", encoding="utf-8") as f:
        json.dump(session_data, f, ensure_ascii=False, indent=2)
    # 3. 响应结果给前端
    return ApiResponse(message="创建会话成功", data=session_name)

# 获取会话列表
@app.get("/api/sessions",summary="获取会话列表",response_model=ApiResponse)
def list_sessions():
    logging.info("获取会话列表")
    #1.获取指定目录(sessions) 下的所有文件名
    filenames = os.listdir(SESSION_DIR)
    # 每个filename 2026-12-12_16-04-11.json
    #2. 条件列表推导式 filename[0:-5] 把字符串从0位置开始截取到第5位 去掉.json
    #  2026-12-12_16-04-11.json => 2026-12-12_16-04-11
    filenames = [filename[0:-5] for filename in filenames if filename.endswith(".json")]
    """展开成普通代码方便我自己看，就是(filenames2等于上面这个filenames)
    filename2 = []
    for filename in filenames:
        if filename.endswith(".json"):
            session_name = filename[:-5]
            filename2.append(session_name)
    """
    #3. 降序排序
    filenames.sort(reverse=True)
    # 4. 返回数据
    return ApiResponse(message="获取会话列表成功",data=filenames)


# 用户聊天
@app.post("/api/chat", summary="聊天", response_model=ApiResponse)
def chat(request: ChatRequest):
    logging.info(f"与AI交互: {request.session_name}:{request.message}")
    #1.获取会话文件中的聊天记录
    with open(get_session_filename(request.session_name),"r",encoding="utf-8") as f:
        session_data = json.load(f)
    # 聊天记录
    """ session_data
    {
      "nick_name": "小甜甜",
      "nature": "活泼开朗的东北姑娘，说话直爽，爱唠嗑，带点大碴子味儿，特别热情暖心",
      "session_name": "2026-12-12_17-12-29",
      "messages": [
        {"role": "user", "content":"你好，我叫小叶"},
        {"role": "assistant", "content":"你好呀，很高兴认识你"},
        {"role": "user", "content":"我是谁"},
        {"role": "assistant", "content":"你是小叶呀，你刚刚告诉我的"}
      ]
    }
    """
    message_list = session_data["messages"]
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
    #4. 大模型回答的内容,字符串
    llm_response = response.choices[0].message.content
    # print(f"<---- AI大模型响应的数据: {llm_response}")
    logging.info(f"<---- AI大模型响应的数据: {llm_response}")
    #5.拼接大模型回答的内容到聊天记录里
    # 问？用户的问题，大模型的回答一起添加到下面？***问？
    message_list.append({"role": "assistant", "content":llm_response})

    #6. 删除message_list的系统提示词
    message_list.pop(0)
    #7. 把最新的聊天记录保存到会话文件里，更新聊天记录
    #通过key来修改值 字典名[key]=新值
    session_data["messages"] = message_list
    with open(get_session_filename(request.session_name),"w",encoding="utf-8") as f:
        json.dump(session_data,f,ensure_ascii=False,indent=2)
    #8.返回给前端
    return ApiResponse(message="请求成功",data=llm_response)

# 加载指定的会话内容
@app.get("/api/sessions/{session_name}",summary="加载指定的会话内容",response_model=ApiResponse)
def show_session(session_name: str):
    # print(f"获取会话信息: {session_name}")
    logging.info(f"获取会话信息: {session_name}")
    if not os.path.exists(get_session_filename(session_name)):
        return ApiResponse(message="没有读取到会话数据",code=999)
    #1.读取指定的会话文件.
    with open(get_session_filename(session_name),"r",encoding="utf-8") as f:
        session_data = json.load(f)
    #2. 把内容进行返回
    return ApiResponse(message="获取会话信息成功",data=session_data)

# 删除指定的会话
@app.delete("/api/sessions/{session_name}",summary="删除指定的会话内容",response_model=ApiResponse)
def delete_session(session_name: str):
    # print(f"删除会话: {session_name}")
    logging.info(f"删除会话: {session_name}")
    if not os.path.exists(get_session_filename(session_name)):
        return ApiResponse(message="没有读取到会话数据",code=999)
    #删除会话文件.
    os.remove(get_session_filename(session_name))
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
