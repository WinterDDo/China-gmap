# 海外首发帖子草稿（Hacker News、X）· 2026-12-02，12-13 按 5.33/5.34 更新

用户 2026-12-02 定的：先推海外；标题写明受 usaciv 启发，X 上 @karpathy 一次，不私信、不反复 @（`docs/DECISIONS.md`）。
帖子由用户用自己的账号发；发之前用户过目，下面每段英文后面附中文大意。

## Hacker News（Show HN）

在 `https://news.ycombinator.com/submit` 提交。

标题（77 个字符，HN 上限 80）：

```
Show HN: China's 338 cities on a Song painting, inspired by Karpathy's usaciv
```

网址：

```
https://www.chinamap.app/?lang=en
```

发出后，自己在帖子下面发第一条评论（Show HN 的惯例：讲为什么做、怎么做的）：

```
I saw Andrej Karpathy's usaciv (a strategy-game map of US cities) and wanted the same for China. This is the China version, painted in the style of A Thousand Li of Rivers and Mountains, a Song-dynasty scroll from 1113.

What's on it:
- 338 prefecture-level cities: population, output, income and land from the 2023 statistical communiqués of each city and the 2020 census. Tap the ⓘ next to a number to see where it was published and, for most cities, the original sentence. Missing numbers stay empty: never 0, never another year's.
- Heritage sites, intangible heritage and scenic areas from the official lists. The English names of the 1,963 intangible heritage items are our own translations (the lists have none), with the Chinese beside them.
- About 4,800 people of the past from the China Biographical Database (CBDB, CC BY-NC-SA), with the cities of their lives drawn as a route.
- A year slider: drag to 1101 and the map shows who of the past was in which city that year (Su Shi, Mi Fu, Huang Tingjian…), from the dated CBDB records only. Click a name for the whole life.
- Small games: pick your hometown, collect stamps, put two cities head to head, guess a city from its numbers.

No sign-up, no cookies, only anonymous visit counts; it's non-commercial. Code is on GitHub (MIT): https://github.com/WinterDDo/China-gmap

Happy to hear what's wrong or missing.
```

（年代尺那一条要等 5.34 上线后再留；没上线就删掉。）

中文大意：看到 Karpathy 的 usaciv，想要一个中国版；画成《千里江山图》的样子。338 座城的数字来自 2023 年公报和七普，点 ⓘ 看出处，大多能看到原句，缺数就空着；名胜来自官方名录；约 4,800 位历史人物（CBDB）画出一生行迹；拖动年代看某一年谁在哪座城；非遗英文名是我们自己译的；几个小玩法。不用注册、不用 cookie、只做匿名访问计数、不营利，代码在 GitHub。欢迎指出错误。

### 可能被问到的，先备好回答

**台湾、边界画法。** 最可能引起争论。回答只讲事实，不辩论：

```
The borders follow the standard map of China (via Aliyun DataV.GeoAtlas), because every number on the site comes from mainland Chinese official statistics. Taiwan has no city figures because those statistics don't cover it. The map is for illustration, not a reference for boundaries.
```

中文大意：边界按中国标准地图画（数据来自阿里云 DataV），因为网站上的数字都来自中国大陆的官方统计；台湾没有城市数字，是因为这些统计不包括台湾。地图仅作示意，不作为划界依据。

**数据可信吗、为什么有的城没有原句。**

```
Most figures come with the sentence from the city's own communiqué. For some cities the number is from a compilation (chinaciv) that lists the communiqué it read; we're replacing those with the original sentences. The city pages only show numbers that have their sentence.
```

**怎么做的、谁做的。** 用户还没定要不要说「用 Claude Code 做的」，发帖前定。

**其他评论**：把评论原文贴给 Claude，Claude 起草回复，用户看过再发。

## X

一条，带链接（分享卡会自动显示地图图片）。278 个字符，X 上限 280：

```
Inspired by @karpathy's usaciv, I made the China version: 338 cities on a Song-dynasty painting (A Thousand Li of Rivers and Mountains). Every number traces to its official source, and 4,800 people of the past walk their life routes across it.

https://www.chinamap.app/?lang=en
```

中文大意：受 @karpathy 的 usaciv 启发，我做了中国版：画在《千里江山图》上的 338 座城；每个数字都能追到官方出处，4,800 位古人的一生行迹走在这张图上。

## 发帖时间

常见的说法是美国东部时间周二到周四上午 8 到 10 点（北京时间当天晚上 9 点到 11 点）在 Hacker News 上人最多；这是经验之谈，没有官方数据。发完几小时内要在线回复。
