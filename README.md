# 江山图鉴 · Jiangshan Atlas

**China's 338 cities on a Song-dynasty painting. Every number traces back to the official publication it came from.**
千里江山画风的中国 338 城地图，每个数字都能追到官方出处。

Inspired by Andrej Karpathy's [usaciv](https://karpathy.ai/usaciv), the strategy-game map of US cities. This is the China version.
灵感来自 Andrej Karpathy 的 [usaciv](https://karpathy.ai/usaciv)（美国城市版），这里是中国版。

**[Open the map → www.chinamap.app](https://www.chinamap.app/?lang=en)** · [中文版](https://www.chinamap.app/) · [All 338 cities](https://www.chinamap.app/en/cities/)

[![Jiangshan Atlas: a painted map of China with city flags](tools/site/og.png)](https://www.chinamap.app/)

Public beta. Free, no sign-up, works on a phone.

## What's on the map

- **338 prefecture-level cities.** Population, output, income and land, from the 2023 statistical communiqués of the National Bureau of Statistics and each city's statistics bureau, and the 2020 census. Tap ⓘ next to a number to see where it was published and, for most cities, the original sentence. The rest are still being read.
- **Places.** Heritage sites protected by the State Council, national intangible heritage, 5A scenic areas, UNESCO World Heritage, and China–EU geographical indications, each from the official list.
- **People of the past.** About 4,800 historical figures from the [China Biographical Database](https://cbdb.hsites.harvard.edu/) (CBDB), with the cities of their lives drawn as a route: where they were born, served and were buried.
- **Games.** Pick your hometown, collect stamps, put two cities head to head, guess a city from its numbers.
- **Chinese and English** throughout.

## Principles

1. Official sources only. Compilations are used to cross-check, never as the source.
2. Missing means empty: never 0, never filled in from another year.
3. Every number carries its source address, publisher and date, and the original sentence once we have read it.
4. History only: no current officials.

## Data and licences

Full list on the site: [About · Sources and licences](https://www.chinamap.app/about.html).

| What | From | Licence |
|---|---|---|
| City statistics | National Bureau of Statistics and city statistics bureaus | Government publications |
| Historical people | CBDB, release 2025-10-10 (adapted) | CC BY-NC-SA 4.0, non-commercial |
| Boundaries | Aliyun DataV.GeoAtlas | For illustration, not a reference for boundaries |
| Elevation, land cover, rivers | AWS Terrain Tiles, ESA WorldCover 2021, Natural Earth | Open data, CC BY 4.0, public domain |
| Positions and English names | Wikidata | CC0 |

The site is non-commercial. Your hometown, stamps and scores stay in your own browser. Visits are counted anonymously with Vercel Web Analytics (no cookies, nothing that identifies a visitor); the [about page](https://www.chinamap.app/about.html) lists exactly what is counted.

## For developers

Plain HTML, CSS and JavaScript (the map is drawn on a canvas, no framework); Python for collecting and checking the data.

```bash
python3 -m pytest                 # all tests
python3 tools/build_site.py out/  # build the site into out/
```

- `explorations/design-freeze/index.html`: the app (one file)
- `pipeline/`: collecting, parsing and checking the statistics
- `tools/city_pages.py`: one page per city and province, for search engines and screen readers
- `docs/`: product, design and data notes (in Chinese)

## Credits and licence

The idea, the map framework and the shape of the data pipeline come from [usaciv](https://karpathy.ai/usaciv) by Andrej Karpathy, released under the MIT License (Copyright (c) 2026 Andrej Karpathy). Jiangshan Atlas is an independent project, not affiliated with or endorsed by Andrej Karpathy. The 2023 figures were cross-checked against [chinaciv](https://github.com/threeaus/chinaciv) (MIT).

Made by Winter L. Code: [MIT](LICENSE) (Copyright (c) 2026 Winter L); please keep the credit when you reuse it. Built your own version, for another country or another idea? [Open an issue](https://github.com/WinterDDo/China-gmap/issues/new?title=I%20built%20a%20version%3A%20) with a link so it can be listed. Data: each source keeps its own licence (table above); the people data is CC BY-NC-SA 4.0 and may not be used commercially.

---

## 中文

江山图鉴是一张可以玩的中国城市地图，画成《千里江山图》的样子。338 座城的人口、收入、产业和山水放在同一张图上，每个数字旁边点 ⓘ 能看到出处，大多数城市还能看到公报原句（其余的正在补）。公测版，免费，不用注册，手机能用。

- **数字**：国家统计局和各地统计局的 2023 年统计公报、第七次全国人口普查。缺数的地方空着，不填 0，不拿别的年份补。
- **名胜**：全国重点文物保护单位、国家级非遗、5A 景区、世界遗产、中欧地理标志，都按官方名录。
- **古人**：约 4,800 位历史人物（CBDB），地图上画出他们一生走过的城。
- **玩法**：认家乡、集印章、两城 PK、看数字猜城。

本站不以营利为目的。你的家乡、打卡和成绩只存在你自己的浏览器里；访问只做匿名计数（Vercel 自带统计，不用 cookie，认不出是谁），具体数什么写在「关于」页。历史人物数据以 CC BY-NC-SA 4.0 提供，只可非商业使用。地图边界仅作示意，不作为划界依据。

灵感和地图框架来自 Andrej Karpathy 的 [usaciv](https://karpathy.ai/usaciv)（MIT 许可）。本站是独立的个人项目，与 Karpathy 本人没有隶属或认可关系。

作者 Winter L。代码以 MIT 许可开放（Copyright (c) 2026 Winter L），复用时请保留署名。用它做了自己的版本（别的国家、别的点子）？[开一个 Issue](https://github.com/WinterDDo/China-gmap/issues/new?title=I%20built%20a%20version%3A%20) 贴上链接，我们会把它列出来。
