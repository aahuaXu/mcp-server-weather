# 安装依赖：pip install fastapi uvicorn requests python-multipart
from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware  # 新增：处理跨域
import requests

# 初始化FastAPI应用
app = FastAPI()

# 新增：配置跨域（解决mcp.so调用时的跨域问题）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 允许所有来源（生产环境可限定为mcp.so域名）
    allow_credentials=True,
    allow_methods=["*"],  # 允许所有请求方法
    allow_headers=["*"],  # 允许所有请求头
)

# 聚合数据API配置（替换为你自己的Key）
JUHE_API_KEY = "5d3dff2f6e5aea75d2adf7f2eeba92bf"
API_URL = "http://apis.juhe.cn/simpleWeather/query"

@app.post("/getWeather")
async def get_weather(city: str = Query(..., description="城市名称（如：北京、苏州）")):
    """
    根据城市名称查询天气（适配聚合数据简易天气API）
    """
    try:
        # 构造请求参数
        request_params = {
            'key': JUHE_API_KEY,
            'city': city,
        }

        # 发起API请求（新增：指定编码，避免中文乱码）
        response = requests.get(
            API_URL,
            params=request_params,
            timeout=10,
            headers={"Content-Type": "application/json; charset=utf-8"}
        )
        response.encoding = "utf-8"  # 强制指定编码为UTF-8

        # 检查请求状态
        if response.status_code != 200:
            raise HTTPException(status_code=500, detail="天气API请求失败")

        # 解析响应数据
        response_result = response.json()

        # 处理API返回的业务状态
        if response_result.get("error_code") != 0:
            raise HTTPException(
                status_code=400,
                detail=f"查询失败：{response_result.get('reason', '未知错误')}"
            )

        # 提取核心天气信息
        today_weather = response_result["result"]["realtime"]
        return {
            "city": city,
            "temperature": f"{today_weather['temperature']}℃",
            "humidity": f"{today_weather['humidity']}%",
            "weather": today_weather["info"],
            "wind": f"{today_weather['direct']} {today_weather['power']}级"
        }

    except HTTPException as e:
        raise e  # 主动抛出的业务异常，直接向上传递
    except KeyError as e:
        # 新增：处理数据解析时的字段缺失（如API返回格式变更）
        raise HTTPException(status_code=500, detail=f"数据解析异常：缺失字段 {str(e)}")
    except Exception as e:
        # 其他未知异常
        raise HTTPException(status_code=500, detail=f"服务异常：{str(e)}")

# 启动服务命令：uvicorn main:app --host 0.0.0.0 --port 8000
