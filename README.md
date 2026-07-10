# City Guide Map

> 自然语言 → 城市导览地图。输入城市名和想去的地点，自动生成可商用的 GIS 打点地图。

## 效果

```bash
python -m guide_maps.cli.create_gis_map \
  --city 上海 \
  --places "SLAB TOWN" "村口大树" "ALWAYS Coffee&Bar" \
  --title "上海街区导览地图"
```

生成一张带路网、建筑轮廓、公园水域、编号 POI 和图例索引的专业城市地图 PNG。

## 数据源

| 源 | 说明 |
|---|------|
| **高德地图** | 国内 POI 精度最高，返回 GCJ-02 坐标，自动转 WGS84 |
| **Google Maps** | 海外 POI 覆盖面广，返回 WGS84 坐标直接使用 |
| OSM / Overpass | 路网、建筑、公园等底图数据 |

```bash
# 使用 Google Maps 解析 POI
python -m guide_maps.cli.create_gis_map \
  --city Tokyo \
  --places "Shibuya Sky" "Meiji Jingu" "Tsukiji Market" \
  --source google \
  --title "东京导览地图"
```

## 安装

```bash
python -m pip install -r requirements.txt
```

## 配置

复制 `config.example.json` 为 `config.local.json`，填入 API Key：

```json
{
  "amap": { "api_key": "你的高德 Key" },
  "google_maps": { "api_key": "你的 Google Maps Key" },
  "gpt_image": { "api_key": "你的 OpenAI Key（可选）" }
}
```

也可以用环境变量：

```bash
export AMAP_KEY="你的高德 Key"
export GOOGLE_MAPS_API_KEY="你的 Google Maps Key"
export OPENAI_API_KEY="你的 OpenAI Key"
```

## CLI 命令

### 生成 GIS 地图

```bash
# 从地点名生成
python -m guide_maps.cli.create_gis_map --city 南京 --places "先锋书店" "玄武湖" --title "南京一日游"

# 从已有 POI JSON 生成
python -m guide_maps.cli.create_gis_map --city 南京 --poi-json outputs/poi_sets/nanjing.json --title "南京漫游"

# 指定道路标注
python -m guide_maps.cli.create_gis_map --city 南京 --poi-json data.json --road-labels 中山路 汉中路

# 关闭道路名
python -m guide_maps.cli.create_gis_map --city 南京 --places "A" "B" --no-road-labels
```

### 只解析 POI

```bash
python -m guide_maps.cli.resolve_pois --city 北京 --names "故宫" "颐和园" "天坛" --output beijing.json
```

## 项目结构

```text
guide_maps/
  cli/              # 命令行入口
  core/             # 配置、路径、字体、工具函数
  geocoding/        # POI 解析（高德 / Google Maps）
  rendering/        # OSM GIS 地图渲染
  styling/          # GPT Image 风格化
  fonts/            # 字体资源
prompts/            # 风格化提示词模板
tests/              # 自动化测试
```

## License

MIT
