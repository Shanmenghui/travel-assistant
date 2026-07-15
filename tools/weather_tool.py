import logging
from typing import Dict, Any, Optional, Tuple

import requests

logger = logging.getLogger(__name__)

CITY_PATTERNS = [
    "北京", "上海", "广州", "深圳", "杭州", "南京", "成都", "重庆", "武汉",
    "西安", "苏州", "天津", "长沙", "郑州", "东莞", "青岛", "沈阳", "宁波",
    "昆明", "大连", "厦门", "合肥", "佛山", "福州", "哈尔滨", "济南", "温州",
    "长春", "石家庄", "常州", "泉州", "南宁", "贵阳", "南昌", "太原", "烟台",
    "嘉兴", "南通", "金华", "珠海", "惠州", "徐州", "海口", "乌鲁木齐", "兰州",
    "呼和浩特", "银川", "西宁", "拉萨", "三亚", "丽江", "桂林", "张家界",
    "东京", "大阪", "首尔", "曼谷", "新加坡", "巴黎", "伦敦", "纽约",
    "香港", "澳门", "台北", "高雄",
    "无锡", "绍兴", "台州", "扬州", "泰州", "盐城", "连云港", "淮安", "宿迁",
    "镇江", "舟山", "湖州", "衢州", "丽水",
    "惠州", "中山", "江门", "肇庆", "清远", "韶关", "河源", "梅州", "潮州",
    "汕头", "揭阳", "汕尾", "阳江", "茂名", "湛江",
    "芜湖", "蚌埠", "淮南", "马鞍山", "淮北", "铜陵", "安庆", "黄山", "滁州",
    "阜阳", "宿州", "六安", "亳州", "池州", "宣城",
    "莆田", "三明", "泉州", "漳州", "南平", "龙岩", "宁德",
    "九江", "景德镇", "萍乡", "新余", "鹰潭", "赣州", "吉安", "宜春", "抚州",
    "上饶",
    "株洲", "湘潭", "衡阳", "邵阳", "岳阳", "常德", "张家界", "益阳", "郴州",
    "永州", "怀化", "娄底",
    "南宁", "柳州", "桂林", "梧州", "北海", "防城港", "钦州", "贵港", "玉林",
    "百色", "贺州", "河池", "来宾", "崇左",
    "贵阳", "六盘水", "遵义", "安顺", "毕节", "铜仁", "黔西南", "黔东南", "黔南",
    "昆明", "曲靖", "玉溪", "保山", "昭通", "丽江", "普洱", "临沧",
    "拉萨", "日喀则", "昌都", "林芝", "山南", "那曲", "阿里",
    "西安", "铜川", "宝鸡", "咸阳", "渭南", "延安", "汉中", "榆林", "安康",
    "商洛",
    "兰州", "嘉峪关", "金昌", "白银", "天水", "酒泉", "张掖", "武威", "定西",
    "陇南", "平凉", "庆阳",
    "西宁", "海东",
    "银川", "石嘴山", "吴忠", "固原", "中卫",
    "乌鲁木齐", "克拉玛依", "吐鲁番", "哈密",
    "呼和浩特", "包头", "乌海", "赤峰", "通辽", "鄂尔多斯", "呼伦贝尔", "巴彦淖尔",
    "乌兰察布",
    "沈阳", "大连", "鞍山", "抚顺", "本溪", "丹东", "锦州", "营口", "阜新",
    "辽阳", "盘锦", "铁岭", "朝阳", "葫芦岛",
    "长春", "吉林", "四平", "辽源", "通化", "白山", "松原", "白城",
    "哈尔滨", "齐齐哈尔", "鸡西", "鹤岗", "双鸭山", "大庆", "伊春", "佳木斯",
    "七台河", "牡丹江", "黑河", "绥化",
    "济南", "青岛", "淄博", "枣庄", "东营", "烟台", "潍坊", "济宁", "泰安",
    "威海", "日照", "临沂", "德州", "聊城", "滨州", "菏泽",
    "郑州", "开封", "洛阳", "平顶山", "安阳", "鹤壁", "新乡", "焦作", "濮阳",
    "许昌", "漯河", "三门峡", "南阳", "商丘", "信阳", "周口", "驻马店",
    "太原", "大同", "阳泉", "长治", "晋城", "朔州", "晋中", "运城", "忻州",
    "临汾", "吕梁",
    "东京", "横滨", "大阪", "京都", "神户", "名古屋", "札幌", "福冈", "仙台",
    "首尔", "釜山", "仁川", "大邱", "光州", "蔚山",
    "曼谷", "清迈", "普吉", "芭提雅",
    "新加坡",
    "巴黎", "里昂", "马赛", "里尔", "图卢兹",
    "伦敦", "曼彻斯特", "伯明翰", "利物浦", "爱丁堡",
    "纽约", "洛杉矶", "芝加哥", "休斯顿", "费城", "凤凰城", "圣安东尼奥", "圣地亚哥",
    "多伦多", "蒙特利尔", "温哥华", "渥太华",
    "悉尼", "墨尔本", "布里斯班", "珀斯", "阿德莱德",
    "柏林", "慕尼黑", "汉堡", "法兰克福",
    "罗马", "米兰", "那不勒斯", "都灵",
    "马德里", "巴塞罗那", "瓦伦西亚", "塞维利亚",
    "莫斯科", "圣彼得堡",
    "迪拜",
    "开罗",
    "孟买", "德里", "加尔各答", "班加罗尔",
    "香港", "澳门",
    "台北", "高雄", "台南", "新竹", "台中",
]

WEATHER_KEYWORDS = [
    "天气", "热不热", "冷不冷", "下雨", "下雪", "刮风", "温度", "气温",
    "带伞", "穿什么", "防晒", "降温", "升温", "晴", "雨", "阴", "雾",
    "台风", "暴雨", "雷暴", "潮湿", "干燥", "湿度",
    "体感", "舒适度", "紫外线", "穿衣", "出行",
    "预报", "今天", "明天", "后天", "周末", "未来",
    "天气怎么样", "天气如何", "天气好吗",
    "气温多少", "多少度", "几度",
    "要不要带伞", "需要带伞吗", "带伞吗",
    "适合穿什么", "穿什么衣服", "穿什么合适",
    "热吗", "冷吗", "凉快吗", "暖和吗",
    "空气质量", "空气指数", "pm2.5", "雾霾",
]

WEATHER_CODES: Dict[int, Dict[str, str]] = {
    0:  {"desc": "晴天", "emoji": "☀️"},
    1:  {"desc": "大部晴朗", "emoji": "🌤️"},
    2:  {"desc": "多云", "emoji": "⛅"},
    3:  {"desc": "阴天", "emoji": "☁️"},
    45: {"desc": "雾", "emoji": "🌫️"},
    48: {"desc": "霜雾", "emoji": "🌫️"},
    51: {"desc": "小毛毛雨", "emoji": "🌦️"},
    53: {"desc": "毛毛雨", "emoji": "🌦️"},
    55: {"desc": "大毛毛雨", "emoji": "🌧️"},
    56: {"desc": "冻毛毛雨", "emoji": "🌧️"},
    57: {"desc": "冻毛毛雨", "emoji": "🌧️"},
    61: {"desc": "小雨", "emoji": "🌧️"},
    63: {"desc": "中雨", "emoji": "🌧️"},
    65: {"desc": "大雨", "emoji": "🌧️"},
    66: {"desc": "冻雨", "emoji": "🌧️"},
    67: {"desc": "冻雨", "emoji": "🌧️"},
    71: {"desc": "小雪", "emoji": "🌨️"},
    73: {"desc": "中雪", "emoji": "🌨️"},
    75: {"desc": "大雪", "emoji": "❄️"},
    77: {"desc": "雪粒", "emoji": "🌨️"},
    80: {"desc": "阵雨", "emoji": "⛈️"},
    81: {"desc": "中阵雨", "emoji": "⛈️"},
    82: {"desc": "大阵雨", "emoji": "⛈️"},
    85: {"desc": "小雪阵", "emoji": "🌨️"},
    86: {"desc": "大雪阵", "emoji": "❄️"},
    95: {"desc": "雷暴", "emoji": "⛈️"},
    96: {"desc": "冰雹雷暴", "emoji": "⛈️"},
    99: {"desc": "大冰雹雷暴", "emoji": "⛈️"},
}

QWEATHER_CODE_MAP: Dict[str, int] = {
    "晴": 0, "多云": 2, "阴天": 3, "阴": 3,
    "小雨": 61, "中雨": 63, "大雨": 65, "暴雨": 65,
    "阵雨": 80, "雷阵雨": 95, "雷暴": 95,
    "小雪": 71, "中雪": 73, "大雪": 75, "暴雪": 75,
    "雨夹雪": 66, "冻雨": 66,
    "雾": 45, "霾": 45, "沙尘": 45,
    "风": 2, "大风": 2, "微风": 2,
}


def extract_city(text: str) -> Optional[str]:
    for city in sorted(CITY_PATTERNS, key=len, reverse=True):
        if city in text:
            return city
    return None


def is_weather_query(text: str) -> bool:
    return any(kw in text for kw in WEATHER_KEYWORDS)


def analyze_weather_intent(text: str) -> Tuple[bool, Optional[str], bool]:
    is_weather = is_weather_query(text)
    city = extract_city(text)
    needs_city = is_weather and not city
    return is_weather, city, needs_city


class OpenMeteoWeather:
    GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
    FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

    @classmethod
    def geocode(cls, city_name: str) -> Optional[Dict[str, Any]]:
        try:
            params = {"name": city_name, "count": 1, "language": "zh", "format": "json"}
            resp = requests.get(cls.GEOCODING_URL, params=params, timeout=8)
            resp.raise_for_status()
            data = resp.json()
            if data.get("results") and len(data["results"]) > 0:
                result = data["results"][0]
                return {
                    "name": result.get("name", city_name),
                    "latitude": result["latitude"],
                    "longitude": result["longitude"],
                    "country": result.get("country", ""),
                    "admin1": result.get("admin1", ""),
                }
            return None
        except Exception as e:
            logger.warning(f"Open-Meteo地理编码失败 ({city_name}): {e}")
            return None

    @classmethod
    def fetch_weather(cls, location: Dict[str, Any], days: int = 5) -> Optional[Dict[str, Any]]:
        try:
            params = {
                "latitude": location["latitude"],
                "longitude": location["longitude"],
                "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m,uv_index",
                "daily": "temperature_2m_max,temperature_2m_min,weather_code,uv_index_max",
                "timezone": "auto",
                "forecast_days": min(days, 16),
            }
            resp = requests.get(cls.FORECAST_URL, params=params, timeout=10)
            resp.raise_for_status()
            data = resp.json()

            current = data.get("current", {})
            current_code = current.get("weather_code", 0)
            current_weather = WEATHER_CODES.get(current_code, {"desc": "未知", "emoji": "❓"})
            uv_index = current.get("uv_index", 0)

            current_info = {
                "temperature": current.get("temperature_2m"),
                "feels_like": current.get("apparent_temperature"),
                "humidity": current.get("relative_humidity_2m"),
                "wind_speed": current.get("wind_speed_10m"),
                "weather": current_weather["desc"],
                "emoji": current_weather["emoji"],
                "uv_index": uv_index,
                "uv_desc": _get_uv_description(uv_index),
            }

            daily_info = []
            daily = data.get("daily", {})
            dates = daily.get("time", [])
            max_temps = daily.get("temperature_2m_max", [])
            min_temps = daily.get("temperature_2m_min", [])
            weather_codes = daily.get("weather_code", [])
            uv_max = daily.get("uv_index_max", [])

            for i in range(len(dates)):
                code = weather_codes[i] if i < len(weather_codes) else 0
                w = WEATHER_CODES.get(code, {"desc": "未知", "emoji": "❓"})
                uv = uv_max[i] if i < len(uv_max) else 0
                daily_info.append({
                    "date": dates[i],
                    "max": max_temps[i] if i < len(max_temps) else None,
                    "min": min_temps[i] if i < len(min_temps) else None,
                    "weather": w["desc"],
                    "emoji": w["emoji"],
                    "uv_index": uv,
                })

            return {"current": current_info, "daily": daily_info}
        except Exception as e:
            logger.warning(f"Open-Meteo天气查询失败: {e}")
            return None


class QWeatherWeather:
    GEOCODING_URL = "https://geoapi.qweather.com/v2/city/lookup"
    WEATHER_URL = "https://devapi.qweather.com/v7/weather/now"
    FORECAST_URL = "https://devapi.qweather.com/v7/weather/7d"

    @classmethod
    def geocode(cls, city_name: str, api_key: str) -> Optional[Dict[str, Any]]:
        try:
            params = {"location": city_name, "key": api_key, "lang": "zh"}
            resp = requests.get(cls.GEOCODING_URL, params=params, timeout=8)
            resp.raise_for_status()
            data = resp.json()
            if data.get("code") == "200" and data.get("location"):
                loc = data["location"][0]
                return {
                    "name": loc.get("name", city_name),
                    "latitude": float(loc.get("lat", 0)),
                    "longitude": float(loc.get("lon", 0)),
                    "country": loc.get("country", ""),
                    "admin1": loc.get("adm1", ""),
                    "qweather_id": loc.get("id", ""),
                }
            return None
        except Exception as e:
            logger.warning(f"和风天气地理编码失败 ({city_name}): {e}")
            return None

    @classmethod
    def fetch_weather(cls, location: Dict[str, Any], api_key: str, days: int = 5) -> Optional[Dict[str, Any]]:
        try:
            city_id = location.get("qweather_id") or f"{location['longitude']},{location['latitude']}"

            now_params = {"location": city_id, "key": api_key, "lang": "zh"}
            now_resp = requests.get(cls.WEATHER_URL, params=now_params, timeout=8)
            now_resp.raise_for_status()
            now_data = now_resp.json()

            if now_data.get("code") != "200":
                return None

            now = now_data.get("now", {})
            weather_desc = now.get("text", "未知")
            emoji = _get_emoji_from_desc(weather_desc)

            current_info = {
                "temperature": float(now.get("temp", 0)),
                "feels_like": float(now.get("feelsLike", 0)),
                "humidity": int(now.get("humidity", 0)),
                "wind_speed": float(now.get("windSpeed", 0)),
                "weather": weather_desc,
                "emoji": emoji,
                "uv_index": int(now.get("uvIndex", 0)),
                "uv_desc": _get_uv_description(int(now.get("uvIndex", 0))),
            }

            daily_info = []
            forecast_params = {"location": city_id, "key": api_key, "lang": "zh"}
            forecast_resp = requests.get(cls.FORECAST_URL, params=forecast_params, timeout=8)
            forecast_resp.raise_for_status()
            forecast_data = forecast_resp.json()

            if forecast_data.get("code") == "200":
                for day in forecast_data.get("daily", [])[:days]:
                    day_weather = day.get("textDay", "未知")
                    day_emoji = _get_emoji_from_desc(day_weather)
                    daily_info.append({
                        "date": day.get("fxDate", ""),
                        "max": float(day.get("tempMax", 0)),
                        "min": float(day.get("tempMin", 0)),
                        "weather": day_weather,
                        "emoji": day_emoji,
                        "uv_index": int(day.get("uvIndex", 0)),
                    })

            return {"current": current_info, "daily": daily_info}
        except Exception as e:
            logger.warning(f"和风天气查询失败: {e}")
            return None


class Ip138Weather:
    WEATHER_URL = "https://api.ip138.com/weather/"

    @classmethod
    def fetch_weather(cls, city_name: str, api_key: str = "") -> Optional[Dict[str, Any]]:
        try:
            params = {"city": city_name, "type": "json"}
            if api_key:
                params["key"] = api_key
            resp = requests.get(cls.WEATHER_URL, params=params, timeout=10)
            resp.raise_for_status()
            data = resp.json()

            if data.get("success") != "1":
                return None

            result = data.get("result", {})
            today = result.get("today", {})
            future = result.get("future", [])

            weather_desc = today.get("weather", "未知")
            emoji = _get_emoji_from_desc(weather_desc)

            current_info = {
                "temperature": float(today.get("temp", "0").replace("°C", "")),
                "feels_like": float(today.get("temp", "0").replace("°C", "")),
                "humidity": 0,
                "wind_speed": 0,
                "weather": weather_desc,
                "emoji": emoji,
                "uv_index": 0,
                "uv_desc": "暂无数据",
            }

            daily_info = []
            for day in future[:5]:
                day_weather = day.get("weather", "未知")
                day_emoji = _get_emoji_from_desc(day_weather)
                temp_range = day.get("temp", "0-0").split("-")
                daily_info.append({
                    "date": day.get("date", ""),
                    "max": float(temp_range[-1].replace("°C", "")) if len(temp_range) > 1 else 0,
                    "min": float(temp_range[0].replace("°C", "")) if temp_range else 0,
                    "weather": day_weather,
                    "emoji": day_emoji,
                    "uv_index": 0,
                })

            return {"current": current_info, "daily": daily_info}
        except Exception as e:
            logger.warning(f"IP138天气查询失败: {e}")
            return None


def _get_uv_description(uv_index: float) -> str:
    if uv_index < 2:
        return "低 - 无需特别防护"
    elif uv_index < 5:
        return "中等 - 建议使用防晒霜"
    elif uv_index < 7:
        return "高 - 需采取防晒措施"
    elif uv_index < 10:
        return "很高 - 强烈建议防晒"
    else:
        return "极高 - 避免长时间户外活动"


def _get_emoji_from_desc(desc: str) -> str:
    desc = desc.strip()
    if "晴" in desc:
        return "☀️"
    elif "多云" in desc:
        return "⛅"
    elif "阴" in desc:
        return "☁️"
    elif "雨" in desc:
        return "🌧️"
    elif "雪" in desc:
        return "❄️"
    elif "雾" in desc or "霾" in desc:
        return "🌫️"
    elif "雷" in desc:
        return "⛈️"
    elif "风" in desc:
        return "💨"
    return "❓"


def _build_city_display(location: Dict[str, Any]) -> str:
    name = location.get("name", "")
    admin1 = location.get("admin1", "")

    if admin1 and name:
        if admin1 == name:
            return name
        if admin1.endswith(name) or name.endswith(admin1):
            return admin1 if len(admin1) > len(name) else name
        if name in admin1:
            return admin1
        if admin1 in name:
            return name
        if admin1.endswith("市") and name in admin1:
            return admin1

    return name or location.get("city", "")


def get_weather(city_name: str, qweather_key: str = "") -> Dict[str, Any]:
    logger.info(f"开始查询天气: {city_name}")

    providers = []

    providers.append(lambda: _try_open_meteo(city_name))

    if qweather_key:
        providers.append(lambda: _try_qweather(city_name, qweather_key))

    providers.append(lambda: _try_ip138(city_name))

    for i, provider in enumerate(providers):
        try:
            result = provider()
            if result and result.get("success"):
                logger.info(f"天气查询成功，使用提供商 #{i+1}")
                return result
        except Exception as e:
            logger.warning(f"提供商 #{i+1} 查询异常: {e}")

    return {
        "success": False,
        "error": f"未能查询到「{city_name}」的天气信息，请稍后重试或确认城市名称是否正确",
    }


def _try_open_meteo(city_name: str) -> Dict[str, Any]:
    location = OpenMeteoWeather.geocode(city_name)
    if not location:
        return {"success": False, "error": "地理编码失败"}

    weather_data = OpenMeteoWeather.fetch_weather(location, days=5)
    if not weather_data:
        return {"success": False, "error": "天气数据获取失败"}

    city_display = _build_city_display(location)
    return {
        "success": True,
        "data": {
            "city": city_display,
            "country": location.get("country", ""),
            "provider": "open-meteo",
            **weather_data,
        }
    }


def _try_qweather(city_name: str, api_key: str) -> Dict[str, Any]:
    location = QWeatherWeather.geocode(city_name, api_key)
    if not location:
        return {"success": False, "error": "地理编码失败"}

    weather_data = QWeatherWeather.fetch_weather(location, api_key, days=5)
    if not weather_data:
        return {"success": False, "error": "天气数据获取失败"}

    city_display = _build_city_display(location)
    return {
        "success": True,
        "data": {
            "city": city_display,
            "country": location.get("country", ""),
            "provider": "qweather",
            **weather_data,
        }
    }


def _try_ip138(city_name: str) -> Dict[str, Any]:
    weather_data = Ip138Weather.fetch_weather(city_name)
    if not weather_data:
        return {"success": False, "error": "天气数据获取失败"}

    return {
        "success": True,
        "data": {
            "city": city_name,
            "country": "中国",
            "provider": "ip138",
            **weather_data,
        }
    }


def format_weather_response(weather_data: Dict[str, Any]) -> str:
    if not weather_data.get("success"):
        return f"天气查询失败: {weather_data.get('error', '未知错误')}"

    data = weather_data["data"]
    cur = data["current"]
    forecast = data["daily"]

    text = f"📍 {data['city']} ({data['country']}) 天气\n"
    text += f"🌡️ 当前温度: {cur['temperature']}°C（体感 {cur['feels_like']}°C）\n"
    text += f"💧 湿度: {cur['humidity']}%\n"
    text += f"💨 风速: {cur['wind_speed']} km/h\n"
    text += f"🌤️ 天气: {cur['emoji']} {cur['weather']}\n"
    if cur.get("uv_index"):
        text += f"☀️ 紫外线: {cur['uv_index']} ({cur['uv_desc']})\n"

    text += "\n📅 未来5天预报：\n"
    day_names = ["今天", "明天", "后天", "第三天", "第四天"]
    for i, day in enumerate(forecast[:5]):
        day_name = day_names[i] if i < len(day_names) else day["date"]
        text += f"  {day_name} ({day['date']}): {day['emoji']} {day['weather']} {day['min']}°C ~ {day['max']}°C"
        if day.get("uv_index"):
            text += f" | 紫外线: {day['uv_index']}"
        text += "\n"

    text += "\n" + _generate_travel_tips(cur, forecast[0] if forecast else None)
    return text


def _generate_travel_tips(current: Dict[str, Any], today_forecast: Optional[Dict[str, Any]]) -> str:
    tips = []

    temp = current.get("temperature", 0)
    if temp < 10:
        tips.append("❄️ 天气较冷，建议穿厚外套、羽绒服")
    elif temp < 20:
        tips.append("🍂 天气凉爽，建议穿长袖外套")
    elif temp < 28:
        tips.append("🌸 天气舒适，适合出行")
    elif temp < 35:
        tips.append("☀️ 天气较热，注意防暑降温")
    else:
        tips.append("🔥 天气炎热，避免长时间户外活动")

    humidity = current.get("humidity", 0)
    if humidity > 80:
        tips.append("💦 湿度较高，注意防潮")
    elif humidity < 30:
        tips.append("💨 空气干燥，记得补水")

    weather_desc = current.get("weather", "")
    if "雨" in weather_desc:
        tips.append("🌧️ 有雨，记得带雨伞")
    if "雪" in weather_desc:
        tips.append("❄️ 有雪，注意防滑")
    if "雷暴" in weather_desc or "雷" in weather_desc:
        tips.append("⛈️ 有雷暴，避免户外活动")

    uv_index = current.get("uv_index", 0)
    if uv_index and uv_index >= 5:
        tips.append("🕶️ 紫外线较强，建议涂抹防晒霜")

    return "\n".join(tips)