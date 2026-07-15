import logging
from typing import Dict, Any

import requests

logger = logging.getLogger(__name__)

AMAP_API_URL = "https://restapi.amap.com/v3/place/text"


class AmapPOISearch:
    """高德地图 POI 地点检索"""

    @classmethod
    def search_poi(cls, keywords: str, city: str, key: str,
                   city_limit: bool = True, offset: int = 10,
                   page: int = 1, extensions: str = "all",
                   types: str = "") -> Dict[str, Any]:
        params = {
            "key": key,
            "keywords": keywords,
            "city": city,
            "offset": offset,
            "page": page,
            "extensions": extensions,
            "citylimit": "true" if city_limit else "false",
        }

        if types:
            params["types"] = types

        try:
            logger.info(f"调用高德地图POI搜索: keywords={keywords}, city={city}")
            resp = requests.get(AMAP_API_URL, params=params, timeout=15)
            resp.raise_for_status()
            data = resp.json()

            if data.get("status") == "1":
                logger.info(f"高德地图搜索成功，返回{data.get('count', 0)}条结果")
                return {"success": True, "data": data}
            else:
                logger.warning(f"高德地图搜索失败: {data.get('info', '未知错误')}")
                return {"success": False, "error": data.get("info", "搜索失败")}

        except requests.RequestException as e:
            logger.error(f"高德地图API请求异常: {e}")
            return {"success": False, "error": f"网络请求失败: {str(e)}"}
        except Exception as e:
            logger.error(f"高德地图搜索异常: {e}")
            return {"success": False, "error": f"搜索异常: {str(e)}"}


def search_poi(query: str, region: str, ak: str = "", **kwargs) -> Dict[str, Any]:
    """高德地图 POI 搜索。

    Args:
        query: 搜索关键词
        region: 城市名称
        ak: 高德地图 API Key

    Returns:
        {"success": bool, "data": {...}, "error": "..."}
    """
    if not ak:
        return {"success": False, "error": "缺少高德地图API密钥(Key)"}

    return AmapPOISearch.search_poi(keywords=query, city=region, key=ak, **kwargs)


def format_poi_response(result: Dict[str, Any]) -> str:
    """格式化 POI 搜索结果为可读文本。"""
    if not result.get("success"):
        return f"搜索失败：{result.get('error', '未知错误')}"

    data = result.get("data", {})
    pois = data.get("pois", [])

    if not pois:
        return "未找到相关地点"

    lines = []
    city_name = pois[0].get("cityname", "")
    total = data.get("count", len(pois))
    lines.append(f"📍 在「{city_name}」找到 {total} 个相关地点：")
    lines.append("")

    for i, poi in enumerate(pois[:10], 1):
        name = poi.get("name", "")
        address = poi.get("address", "")
        biz_ext = poi.get("biz_ext", {}) or {}
        rating = biz_ext.get("rating", "")
        cost = biz_ext.get("cost", "")
        tel = poi.get("tel", "") or ""
        poi_type = poi.get("type", "")

        line = f"{i}. **{name}**"
        if address:
            line += f" - {address}"
        if rating:
            line += f" ⭐{rating}"
        if cost:
            line += f" 💰¥{cost}/人"
        lines.append(line)

        detail_parts = []
        if tel:
            detail_parts.append(f"📞 {tel}")
        if poi_type:
            # 高德返回类型如 "餐饮服务;中餐厅;中餐厅"，取最后一级
            type_display = poi_type.split(";")[-1] if ";" in poi_type else poi_type
            detail_parts.append(f"🏷️ {type_display}")

        if detail_parts:
            lines.append("   " + " | ".join(detail_parts))
        lines.append("")

    lines.append(f"💡 提示：以上仅显示前{min(10, len(pois))}条结果，如需更多可翻页查看")
    return "\n".join(lines)


def analyze_poi_intent(text: str) -> bool:
    """分析用户输入是否包含 POI 搜索意图。"""
    POI_KEYWORDS = ["餐厅", "美食", "酒店", "住宿", "景点", "旅游", "公园",
                    "商场", "购物", "医院", "学校", "银行", "加油站",
                    "停车场", "卫生间", "ATM", "便利店", "超市",
                    "咖啡馆", "酒吧", "KTV", "电影院", "健身房",
                    "宠物", "亲子", "自驾", "适合", "推荐", "附近"]

    is_poi = any(kw in text for kw in POI_KEYWORDS)
    return is_poi
