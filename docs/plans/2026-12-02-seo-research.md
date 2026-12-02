# 让更多人找到江山图鉴：SEO 与推广调研（2026-12-02）

> 这份文件只做了调研和写作：没改网站，没改 GitHub 设置，没发任何帖子，也没注册任何账号。
>
> **怎么查的。** 在本机用 `tools/build_site.py` 按主线 `7dae2fa` 生成网站，逐项检查生成的 `index.html` 和 `about.html`；GitHub 仓库的信息是 2026-12-02 用 GitHub API 读的。本容器打不开 developers.google.com、docs.github.com、vercel.com、ziyuan.baidu.com，所以这些官方文档是**通过搜索引擎的摘录**读的（引用的仍是官方网址）；只有第三方来源支撑的结论标了「未核实」。方括号里的 [编号] 对应文末「出处」。

---

## 一、先说结论

1. **今天的搜索引擎几乎读不到这个网站。** 网站只有一个网址，城市靠网址里 `#` 后面的部分区分，而 Google 不把 `#` 后面当成不同网页 [G1][G2]。地图上的字和数字是画在画布上的，爬虫读不出。页面里给爬虫看的那几千字，其实是**设计定稿的说明文字**（「设计定稿 · 第 5 版 · 待确认」「第 5 版回应你的两条意见」「本原型仅供设计确认，未申请审图号」），在网站模式下只是被样式藏起来了。
2. **最大的一根杠杆是「每城一页」**：在生成网站时，为 338 座城各生成一张中文、一张英文的普通网页（真文字：人口、收入、名胜、历史人物，每个数字带原句和出处），链回地图。`docs/PRODUCT.md` 本来就写着「城市档案：每城一页（可被搜索到）」。
3. **先做便宜的地基**：网页头信息（标题、分享卡图片、网站图标、首选地址）、关掉重复的站点副本、GitHub 仓库的门面（现在没有 README、没有简介、主页链接还指向旧的 vercel.app 地址）、在 Google 和必应登记网站。这几项合计我约一天，你约半小时。
4. **大陆的情况要分开看。** 大陆用户主要用百度（约一半份额），其次是必应（约两成）[C11]。百度能不能、多快收录一个放在海外、没有 ICP 备案的网站，我找不到百度的官方说法（未核实）；更要紧的是，地图没有审图号，按《地图管理条例》向社会公开的地图应当送审，未送审可被责令改正、警告、没收并处 10 万元以下罚款 [C6][C8]。所以建议：先面向海外和中文开发者圈子推（Google、必应、GitHub、HN、V2EX、阮一峰周刊），小红书、B站这类大众平台等你对审图号拿主意之后再推。
5. **衡量效果可以不碰「本站不放统计代码」的承诺**：Google Search Console、必应站长工具、GitHub 自带的流量页都不需要在网站上加任何代码。要不要加 Vercel 的无 Cookie 统计，由你定。

---

## 二、现状：今天搜索引擎和分享卡看到的是什么

### 网站（www.chinamap.app；GitHub Pages 备份是同一份构建）

| 项目 | 今天的样子 | 缺口 |
|---|---|---|
| 标题 `<title>` | 「江山图鉴 · 千里江山里的中国城市」，只有中文；切到英文时也不变 | 英文访客和英文搜索结果看到的是中文标题 |
| 描述 `meta description` | 中文一句，说明 338 城、可点回原文、公测版 | 没有英文版 |
| 语言 `lang` | 写死 `zh-CN`；脚本按访客地区和浏览器语言改成 `en` | Google 爬虫从美国抓取、不带语言头 [G4]，按现在的规则会被判成英文访客，看到英文界面配中文标题；Google 不看 `lang` 属性，按可见文字判断语言 [G5] |
| 首选地址 `canonical` | 没有 | 三个地址放着同一个网站（见下） |
| 多语言标注 `hreflang` | 没有；代码里支持 `?lang=en` / `?lang=zh`，但没有对外声明 | Google 不推荐用网址参数区分语言 [G7] |
| `robots.txt` | 没有（等于全部允许） | 没处写网站地图的位置 |
| 网站地图 `sitemap.xml` | 没有 | 只有一个网页，现在也没东西可列 |
| 分享卡（Open Graph、Twitter 卡片） | 没有 | 在 X、Telegram、Slack、Discord 等处分享，只显示光秃秃的链接；Open Graph 要求 og:title、og:type、og:image、og:url 四项 [O1] |
| 网站图标、手机桌面图标、manifest | 都没有（只有 `theme-color`） | 搜索结果里显示通用的地球图标 [G13] |
| 结构化数据（schema.org） | 没有 | Google 结果里的站名取不到「江山图鉴」[G12] |
| 爬虫不跑脚本时能读到的文字 | 约 4,400 字，**全是设计定稿说明**：「设计定稿 · 第 5 版 · 待确认」「千里江山，做成一张能玩的地图」「模拟在微信里打开」「本原型仅供设计确认，未申请审图号」等，共 1 个 h1、39 个 h2 | 不跑脚本的爬虫（可能包括百度，未核实）会把这些当成网站内容；Google 对用样式藏起来的文字只在「为了骗排名」时算违规 [G10]，这里不算违规，但它是噪音，还可能被拿去做搜索摘要 |
| 地图上的地名、数字 | 画在画布上 | 爬虫读不出 |
| 每座城的网址 | 手机 `#m/map/330100`，电脑 `#d/330100` | `#` 后面不算独立网页，Google 建议用真实路径（History API）[G1][G2]；手机和电脑还是两种写法 |
| 可点的链接 | 只有「关于」，而且是脚本生成的 | Google 只顺着 `<a href>` 链接找网页 [G1] |
| `about.html` | 有标题、描述、真文字、中英两段 | 很好；但只能从脚本生成的链接进去 |
| 网页重量 | 整站 32.7 MB（字体 25 MB，分成 799 个小文件按需取；数据 8.2 MB）；`index.html` 0.65 MB；`STATUS.md` 记的实测是 4G 手机 4.7 到 10.5 秒能用 | Core Web Vitals 的「好」是 LCP ≤ 2.5 秒，超过 4 秒算「差」[G18]；Google 说相关性永远排第一，体验好只在同样有用的网页里加分 [G17] |
| 重复的站点副本 | `www.chinamap.app`；`chinamap.app` 308 跳到 www（好）；`china-gmap-design-freeze.vercel.app`（Vercel 的正式地址，Vercel 不会自动禁止收录它 [V1][V2]）；`winterddo.github.io/China-gmap/` | 三处同一份内容，排名可能被分散 [V1] |
| 网站自报网址 | 网页和分享图上都没有出现 `chinamap.app` 这几个字；分享图上有「江山图鉴」和二维码 | 小红书、微信这类点不了链接的地方，别人只能靠名字或二维码找回来 |

另外，用本会话的搜索工具查 `site:chinamap.app` 和「江山图鉴」，都没有找到这个网站（这个工具背后是哪家搜索引擎不清楚，只作参考，请你在 Google 和百度亲自查一次）。顺带看到一个名字相近的项目「江山时序 / Chronicles of the Realm」（互动中国历史地图），还有好几个叫 chinamap 的项目，所以品牌词宜统一用「江山图鉴 / Jiangshan Atlas」。

### GitHub 仓库 WinterDDo/China-gmap（2026-12-02 读）

| 项目 | 今天 | 缺口 |
|---|---|---|
| 简介（About） | 空 | 搜索结果和 GitHub 搜索都靠它 |
| 网站（Website） | `https://china-gmap-design-freeze.vercel.app`（旧的设计稿地址） | 应改成 `https://www.chinamap.app` |
| 主题标签（Topics） | 0 个 | 最多 20 个，小写字母、数字、连字符，每个 ≤ 50 字 [GH1] |
| README | **没有**（API 返回 404） | 打开仓库首页什么介绍都看不到 |
| 社交预览图 | 没设 | 建议 1280×640，< 1 MB [GH2] |
| 许可证识别 | GitHub 识别成「Other」 | `LICENSE` 是 MIT 正文后面又接了两行；GitHub 用 Licensee 比对已知许可证，多出的内容会让它认不出，官方建议把复杂情况写到 README [GH3] |
| 发布（Releases） | 0 | — |
| Stars | 0 | — |

---

## 三、行动清单（按「效果 ÷ 花费」排序）

效果：高 / 中 / 低。工作量：Claude 的时间，括号里是你要花的时间。「要你」一栏：**登录**＝要用你的账号操作，**公开**＝以你的名义公开发表，**拍板**＝要你决定，**花钱**＝要付费。

| # | 做什么 | 效果 | 工作量 | 风险 | 要你 |
|---|---|---|---|---|---|
| 1 | 网页头和「给爬虫看的文字」：写对 canonical、中英标题和描述、分享卡图、网站图标、站名结构化数据、robots.txt；网站模式不再把设计定稿说明发出去，换成一段真正的介绍 | 高（每一次分享、每一条搜索结果都受益） | 约半天 | 低 | 不用；分享卡图给你看一眼 |
| 2 | 关掉重复副本：vercel.app 地址跳转到 www.chinamap.app（或加「不收录」头）；GitHub Pages 副本靠 canonical 指回 | 中 | 1 小时（你 5 分钟） | 低 | **登录** Vercel 设置跳转 |
| 3 | 在 Google Search Console 和必应站长工具登记网站、提交网站地图 | 高（能看到别人搜什么点进来；新网页收录更快） | 我写步骤（你 20–30 分钟） | 无 | **登录**；要在域名的 DNS 里加一条验证记录 |
| 4 | GitHub 门面：中英 README（顶部一张动图）、简介、网站链接、主题标签、社交预览图；整理 LICENSE 让 GitHub 认出 MIT | 中（HN、V2EX、awesome 清单、周刊的读者都会点进仓库） | 约半天（你 10 分钟） | 低 | **登录**改仓库设置；README 公开前你过目；LICENSE 改动要你 **拍板** |
| 5 | **每城一页**：338 城 × 中英，加省份页和总目录；首页拆成 `/`（自动选语言）、`/zh/`、`/en/` | 高（长尾搜索的主要来源；详见第四节） | 3–5 天，含测试和一轮独立复查（涉及出处和许可，按慢道） | 中：数据少的城会是「薄页」；许可署名要做对 | **拍板**（让数字可被搜索、被引用，和「不提供数据下载」的关系） |
| 6 | 中文开发者渠道：阮一峰《科技爱好者周刊》自荐、HelloGitHub 自荐、V2EX「分享创造」、少数派 Matrix「开发者说」 | 中高（读者多、留下长期有效的链接） | 我起草文案（你每处 15–30 分钟） | 中：审图号曝光 | **公开**（你的账号） |
| 7 | 海外首发：Show HN、Reddit（r/dataisbeautiful 发 [OC] 动图，r/MapPorn 发高清图）、X | 高（一次性高峰，带来外链） | 我起草英文稿和图（你发帖后几小时在线回复） | 中：边界画法会引来政治争论 | **公开**（你的账号），要能用英文回复 |
| 8 | 百度搜索资源平台验证 + 提交网站地图；360、搜狗提交 | 不确定（海外、未备案，收录可能慢或很少，未核实） | 我写步骤（你 30 分钟） | 低 | **登录**（百度账号要实名手机号） |
| 9 | 给 awesome 清单提 PR：awesome-digital-humanities、awesome-gis、awesome-maps 等 | 低–中 | 每个 15 分钟 | 低 | **公开**（你的 GitHub 账号） |
| 10 | 分享图和小笺上写上网址或「搜江山图鉴」；做一版不带二维码的分享图给小红书用 | 中（国内点不了链接的地方的唯一回路） | 约半天，改界面要给你看对照图 | 低 | 看对照图 |
| 11 | 国内大众平台：小红书、B站、知乎、即刻、豆瓣 | 高（`PRODUCT.md`：国内为主） | 我起草（你持续发） | **高**：审图号；小红书禁止站外导流 | **拍板** + **公开** |
| 12 | 打开速度：首屏先出一张画，晚点再取 1.2 MB 的人物数据等 | 低–中（对排名影响有限，对从搜索点进来的人留不留下影响大） | 1–2 天 | 低 | 看对照图 |
| 13 | IndexNow（必应等 5 家，不含 Google 和百度 [B2]）；AI 搜索爬虫的 robots 规则 | 低 | 1 小时 | 低 | AI 爬虫要你 **拍板** |

**建议顺序**：1 → 2 → 3 → 4 本周做完；接着做 5；城市页上线后再做 6、7（高峰流量来时，别人能直接链到具体城市，搜索引擎也会顺着链接收录城市页）。8、9 随时可做。11 等你对审图号拿主意（第九节 D5）。

### 各项细节和依据

**1. 网页头和给爬虫看的文字**
- canonical 一律写 `https://www.chinamap.app/`（三个副本是同一份构建，写一次就都带上）。Google 把 canonical 当强提示而非命令，同一页面别用不同方法给出不同首选地址 [G8]；跨域名的 canonical（github.io → chinamap.app）Google 自 2009 年起支持 [G9]。
- 标题每页不同、简洁、别堆关键词 [G14]。首页建议中文「江山图鉴 · 千里江山里的 338 座中国城市」，英文「Jiangshan Atlas — China's 338 cities on a Song-dynasty landscape」（措辞待定）。
- 站名：首页放 `WebSite` 结构化数据，`name`「江山图鉴」、`alternateName`「Jiangshan Atlas」；只放首页，Google 也会参考 `og:site_name` 和标题 [G12]。
- 分享卡：og:title、og:type、og:image、og:url 四项必填 [O1]；图建议 1200×630（行业惯例，未查到官方尺寸）。
- 网站图标：方形，至少 8×8，建议 48×48 以上；首页用 `<link rel="icon">` [G13]（Google 旧版写「48 的倍数」，新版改了，以官方现行页面为准）。
- robots.txt 只写一行 `Sitemap: https://www.chinamap.app/sitemap.xml`；网站地图按 sitemaps.org 格式，单个文件最多 5 万条、50 MB [O3]。
- 网站模式下设计定稿的说明文字（`.doc` 里除应用以外的部分）在生成网站时删掉，换一段真实的中英介绍（这张地图是什么、数据从哪来、热门城市和 31 个省的链接）。这段文字也就是不跑脚本的爬虫能读到的内容；Google 建议能在服务器上直接给出的内容就直接给出，因为「并非所有爬虫都能运行 JavaScript」[G3]。
- 不建议用 `Dataset` 结构化数据：它服务于 Google 数据集搜索，推荐写下载地址（distribution）[G16]，和「不提供数据下载」的决定相冲突。`Place`/`City` 标注没有对应的 Google 搜索展示效果，可以不做。

**2. 重复副本**：Vercel 官方说法是正式环境的 `.vercel.app` 地址不会自动加「不收录」，和自定义域名并存会分散排名；建议给 `.vercel.app` 加 `X-Robots-Tag: noindex` 头，并把它跳转到自定义域名 [V1]。GitHub Pages 副本无法设置跳转，靠第 1 项的 canonical 处理。

**3. 搜索平台登记**：Search Console 的「网域」资源要在 DNS 加一条 TXT 记录验证，可以一次覆盖 www 和不带 www 的地址 [G19]；登记后用「网址检查 → 测试实际网址」能看到 Google 渲染出来的样子和截图 [G20]，这是验证第 1、5 项是否生效的办法。必应站长工具可以直接从 Search Console 导入网站和网站地图，不用再验证一次 [B1]。

**4. GitHub 门面**：见第六节。

**5. 每城一页**：见第四节。

**6、7、9、11. 渠道**：见第七节。

**8. 百度等**：见第五节。

**10. 网址上图**：分享图现在有「江山图鉴」和二维码，没有网址文字。小红书把「发布其他平台的链接、口令、二维码或小程序」列为违规导流 [L8]，带二维码的图发到小红书可能被限流（具体怎么执行未核实）。建议出一版只印「江山图鉴 · chinamap.app」、不带二维码的图。

**12. 速度**：Core Web Vitals 是 Google 排名系统用到的信号之一，但分数好不保证排前面 [G17]；城市页本身要轻（几十 KB 的 HTML、系统字体为主），首页的改进按现有速度目标排期。

**13. AI 爬虫**：OpenAI 的搜索爬虫（OAI-SearchBot）和训练爬虫（GPTBot）分开设置，挡掉前者就不会出现在 ChatGPT 搜索答案里 [O4]；Google-Extended 只管 Gemini 训练和引用，不影响 Google 搜索 [O5]。人物数据是 CC BY-NC-SA，允不允许拿去训练模型要你定（D7）。

---

## 四、每城一页：怎么做才有用、不出事

**为什么值得做。** 现在网站只能靠「江山图鉴」这个名字被搜到，而这个名字还没人知道。城市页让每座城都能接住长尾搜索。我判断（没有搜索量数据，属推测）最有机会的是**我们独有的组合**：「绍兴 历史名人」「宿州 全国重点文物保护单位」「泉州 5A 景区 有哪些」「Hangzhou famous people history」「Xi'an UNESCO heritage sites」。纯人口、GDP 的搜索（「杭州 常住人口 2023」）会和统计局官网、百科、新闻竞争，而且很多人要的是最新年份，我们目前只有 2023 年，胜算较小。

**网址。** 用行政区划代码，不用拼音：英文名有 5 对撞名（苏州/宿州都是 Suzhou，福州/抚州 Fuzhou，榆林/玉林 Yulin，泰州/台州 Taizhou，宜春/伊春 Yichun）。建议：
- `/zh/city/330100/` 与 `/en/city/330100/`（可在后面加拼音，如 `330100-hangzhou`，只为好读）；
- 省份页 `/zh/province/33/`，总目录 `/zh/cities/`；
- 首页三个：`/`（像现在一样自动选语言，标成 x-default）、`/zh/`、`/en/`（语言固定，不再按地区切换）。Google 建议多语言用不同网址加 hreflang，不推荐靠访客所在地自动换内容 [G4]，也不推荐用网址参数区分语言 [G7]；x-default 正好用于自动选择语言的页面 [G6]。
- 每页列出自己和另一语言版本的 hreflang（必须互相指、也指自己，用完整网址）[G5]；建议 `zh-Hans`、`en`，x-default 指 `/`。

**每页写什么。** 标题例：「杭州：2023 年常住人口、收入、名胜与历史人物 · 江山图鉴」。正文：
1. 一段概况和「全国第几」，数字下面附原句、发布机关、日期和链接（转载站要注明是转载、原发布机关是谁，和网站现在的「出处」面板一致）。
2. 七普人口和流向（国家统计局）。
3. 名胜：全国重点文保（国务院名单原文）、5A（文旅部名录）、世界遗产、国家级非遗、地理标志。
4. 历史人物前 N 位，链到地图上的一生行迹。
5. 下辖区县；同省和「相近城市」链接（站内互链让爬虫走遍所有城市）。
6. 醒目的「在地图上打开」按钮。要先做一个手机和电脑通用的城市链接（现在手机 `#m/map/…`、电脑 `#d/…` 两种写法）。

**铁律在城市页上的样子。**
- 缺数显示「未公布」，不写 0、不拿别的年份补。
- 不写任何现任官员（「杭州市长」这类搜索不接）。
- 每个数字都带出处；没有原句的数字不上城市页。

**薄页和「批量页面」风险。** Google 把「为了排名批量生成、对用户没什么价值的页面」算作垃圾内容，不论是人写、机器写还是混合 [G10][G11]；把一批相似页面做来专门截某类搜索（常见例子就是按城市名）、再把人导到别处，算「门页」[G10][G21]。每页内容不同、确实有用的城市页不属于这种（第三方解读，未见 Google 原话）。我们数据的厚薄差别很大：

| 数据 | 有的城市数（共 338） |
|---|---|
| 2020 七普人口 | 338 |
| 景点古迹池 | 329 |
| GDP | 322 |
| 历史人物 | 295 |
| 2023 常住人口 | 286 |
| 有公报原句的 | 236 |
| 人均可支配收入 | 165 |
| 「吃的」 | 136 |

建议：内容达到一个门槛（比如至少有原句的数字 + 名胜或人物里的一项）才允许收录，不够的先标 `noindex, follow`，数据补上后自动放开。门槛是技术判断，我会写成生成脚本里的一个参数并在测试里守住。

**许可署名（CC BY-NC-SA 4.0）。** 凡是放了 CBDB 人物的页面都要有：出处（CBDB，2025-10-10 版）、许可名称和链接、「本站有改动」及改了什么、免责说明；整理后的人物部分同样按 CC BY-NC-SA 4.0 提供 [O2]。网站现在的「关于」页已经这样写，城市页上用一行短的，加一个链到「关于」的详细说明。非商业：城市页同样不放广告。按 `CLAUDE.md`，这属于「许可」类改动，走慢道，上线前另找一轮只看许可的独立复查。

**和「不提供数据下载」的关系。** 城市页不提供文件下载，显示的数字和地图上一样；但它们会变成可被搜索、被摘录、被 AI 引用的文字。这一点要你确认（D2）。

---

## 五、中文搜索和大陆的特殊情况

**份额。** StatCounter 2026 年的统计：大陆百度约 47–51%，必应约 22–23%，360（好搜）约 9–14%，搜狗约 2–3%；电脑端必应还更高 [C11]。StatCounter 自己也提醒地区数据要谨慎看。也就是说，**必应站长工具（第 3 项）对大陆也有用**（cn.bing.com 是否与国际版共用索引，未核实）。Google 在大陆打不开，它带来的是港澳台、海外华人和英文用户。

**百度。**
- 验证网站：文件验证或 HTML 标签验证；提交网站地图在「普通收录 → sitemap」；以上来自阿里云的操作说明，不是百度原文 [C1][C2]。
- 能不能渲染脚本：有第三方说存在一个会渲染页面的 `Baiduspider-render` 爬虫，也有第三方说百度看不到前端渲染的内容 [C14]，找不到百度官方说明（未核实）。城市页是普通 HTML，这个问题对它不存在。
- 海外、未备案：没有找到百度「不收录未备案网站」的官方规定；站长圈普遍说未备案网站收录差、360 和搜狗基本不收（第三方经验，未核实）。
- GitHub 仓库帮不上百度：据 V2EX 2017 年的讨论，GitHub 的 robots.txt 自 2015 年起不让百度爬（论坛说法，请直接看 `github.com/robots.txt` 确认）[GH5]。

**360、搜狗。** 各有提交入口，现状和要求未核实；花费小，可以和百度一起做，别指望效果。

**微信分享。** 自定义分享卡片（标题、描述、缩略图）要用微信 JS-SDK，需要公众号，并且「JS 接口安全域名」要求已备案 [C12]。不用 JS-SDK 时微信会不会读 og:image，官方没有说明，开发者社区说法不一（未核实）[C13]。所以在完成 ICP 之前，微信里可靠的分享方式是网站已有的「保存图片」。

**ICP 备案。**
- 规定：在中华人民共和国境内提供非经营性互联网信息服务，应当依法履行备案手续；未备案的，由省通信管理局责令改正、罚款，拒不改正的关闭网站 [C5]。实际操作上，只有域名解析到大陆服务器时才办备案，主机放在海外不办 [C3]。
- **chinamap.app 可能根本没法备案**：备案要求域名后缀经工信部批复，未列入的后缀不能备案（例如阿里云说 .org 就不行）[C4]。`.app` 在不在名单里我没查到（未核实，请在工信部「中国互联网域名体系」名单或阿里云的「检测域名是否可备案」里查）。如果不在，国内正式版要另买一个可备案的域名（如 .cn 或 .com）。

**审图号：规则怎么说（具体条文以官方文本为准）。**
- 适用范围：在中华人民共和国境内从事向社会公开的地图的编制、审核、出版和互联网地图服务（《地图管理条例》第二条）[C6]。
- 第十五条：国家实行地图审核制度；向社会公开的地图应当报送有审核权的部门审核；景区图、街区图、地铁线路图等内容简单的地图除外 [C6]。
- 第十六条：展示或者登载不属于出版物的地图的，由展示者或者登载者送审 [C6]。
- 第十七条：全国地图、涉及两个以上省级行政区的地图由国务院测绘地理信息主管部门（现自然资源部）审核；第十九条：一般 20 个工作日内作出决定；审核不收费 [C6]。
- 送审材料包括审核申请表、样图，以及**地图编制单位的测绘资质证书**（条例原文；个人能否送审、2019 年以后是否放宽，未核实）[C8]。
- 第四十九条：应当送审而未送审的，责令改正，给予警告，没收违法地图或者附着地图图形的产品，可以处 10 万元以下的罚款；有违法所得的，没收违法所得；构成犯罪的，依法追究刑事责任 [C8]。
- 免审只有两类（《地图审核管理规定》2019 修正版第六条）：直接使用自然资源主管部门提供的、有审图号的公益性地图；景区、街区、公共交通线路这类内容简单的地图。已审核的地图内容有变化后再展示、登载，要重新送审；互联网地图的审图号在页面左下角标注，有效期两年 [C7]。
- 执法：北京 2023 年通报过 6 起「问题地图」案例，对象是行业组织和企事业单位公开登载、展示未审地图 [C9]；2024 年自然资源部和工信部发文规范 App 里的地图 [C10]。没有找到针对个人网站的案例（不代表没有）。

**这对推广意味着什么（我的推断）。** 送审义务不看宣传声势，网站公开着就适用；宣传只改变被看见、被举报的概率。页面上「本图未申请审图号，仅供个人学习」是声明，不是豁免：条例的豁免里没有「个人学习」这一项。在国内平台发整张全国地图的截图，本身也是一次「登载」。风险最低的国内内容是城市特写、人物行迹、家乡卡这类不带国界的画面。这件事要你拿主意（D5）。

---

## 六、GitHub：让仓库也替网站拉人

**README（现在没有，最该补）。** 建议结构：
1. 一行名字和一句中英标语，加网站链接 `https://www.chinamap.app`。
2. 一张动图或截图（手机加电脑）。
3. 三句话：338 座城、每个数字一点就是原句；名胜和非遗来自官方名录；历史人物和一生行迹（CBDB）。
4. 「怎么用」：直接打开；英文版链接。
5. 数据和许可简表（链到网站「关于」）；写明非商业，人物数据是 CC BY-NC-SA 4.0。
6. 原则：只用官方口径、缺数留空、互校不合并。这是可信度的卖点。
7. 状态：公测；反馈渠道（等你定，见 D8）。
8. 给开发者：怎么生成网站、目录结构。
9. 许可：代码 MIT，数据各有许可。

**仓库设置（要你登录做）。**
- 简介：「千里江山画风的中国 338 城地图：每个数字都能点回官方原文 · A Song-painting map of China's 338 cities; every number links to its official source」。
- 网站：`https://www.chinamap.app`。
- 主题标签（GitHub 的格式要求见 [GH1]），建议 18 个：`china` `chinese-cities` `interactive-map` `map` `data-visualization` `dataviz` `cartography` `statistics` `census` `cultural-heritage` `digital-humanities` `chinese-history` `cbdb` `song-dynasty` `bilingual` `canvas` `vanilla-js` `python`。不建议用 `open-data`，因为网站不提供下载。
- 社交预览图 1280×640，< 1 MB [GH2]；`docs/outreach/` 里的预览图是旧设计，要用 5.19 的画面重做。
- LICENSE：把 MIT 正文后面那两行（改编自 usaciv 的说明）挪到 README 或单独的 NOTICE 文件，让 GitHub 认出 MIT [GH3]。改许可证文件要你点头（D8）。
- 发一个「公测版」Release：GitHub 上多一个页面，关注者会收到通知；作用小。

**GitHub 在搜索里。** GitHub 仓库页常出现在 Google 结果里（常见现象，没找到官方说明）；百度见上一节。

**合适的清单和周刊（提交前先看各自的贡献规则；这些仓库是否还活跃，本会话没权限核实）。**
- `dh-tech/awesome-digital-humanities`：数字人文工具清单，每个 PR 只加一项 [L11]；人物行迹用了 CBDB，比较对口。
- `sshuair/awesome-gis`：中文作者维护的地理信息资源清单，有「好看的地图网站」一类 [L11]。
- `simsieg/awesome-maps`：「好看的在线地图」清单，有历史地图分类 [L11]。
- 阮一峰《科技爱好者周刊》：在 `ruanyf/weekly` 提 issue，标题以【开源自荐】开头 [L9]。
- HelloGitHub：接受推荐和自荐，每月 28 日出刊（提交方式未核实）[L10]。
- 数据可视化类 awesome-dataviz 清单有好几份，多半偏「工具」，收录作品的不多，优先级低。

---

## 七、首发渠道：规矩和建议形式

所有渠道都要用你自己的账号、以你的名义发；我能做的是起草文字、准备图片和动图、发帖前把网站检查一遍。

| 渠道 | 合不合适 | 规矩（出处） | 建议形式 |
|---|---|---|---|
| **Show HN** | 高：英文、免注册、打开就能玩 | 必须是别人能试用的东西，免注册最好；不要让朋友去点赞或评论 [L1][L2] | 标题如「Show HN: Jiangshan Atlas – China's 338 cities on a Song painting, inspired by Karpathy's usaciv」（用户 2026-12-02 选 A：标题写明受 usaciv 启发）；正文讲为什么做、数据怎么核、每个数字能点回原文；发帖后几小时在线回复 |
| **r/dataisbeautiful** | 中：要的是可视化作品本身 | 帖子必须是数据可视化；自己做的标 [OC]；要写清数据来源和制作工具（按镜像整理的版规，现行版以版面侧栏为准）[L3] | 一段动图（如一位历史人物的一生行迹，或人口流向），首条评论写来源、工具和网站链接 |
| **r/MapPorn** | 中 | 2019 年的版主说明：最好带来源，原创标 [OC]（现行规则未核实）[L3] | 高清静态图：画风城市特写 |
| r/china、r/webdev | 低–中 | Reddit 总体上把主要发自家链接的账号当垃圾，各版规则自定（第三方整理，未核实）[L4] | r/webdev 发技术帖（画布怎么画千里江山）；r/china 政治讨论多，不建议 |
| Product Hunt | 低–中：受众偏创业产品 | 可以自己发；禁止花钱找人发、刷票 [L5] | 一次性，准备 5 张图 |
| X / Twitter | 中：数据可视化和地图圈 | — | 短视频或动图加链接（第 1 项做完后分享卡才好看）；@karpathy 一次，写明受 usaciv 启发，不私信、不反复 @（用户 2026-12-02 选 A） |
| **V2EX 分享创造** | 高：中文开发者 | 作者应在 `/go/create` 大方介绍自己的作品，别装成路人；文字简短、配图更好（2012 年站务说明）[L6] | 几句话加截图、网站和仓库链接 |
| **阮一峰周刊** | 高 | issue 标题【开源自荐】[L9] | 两三句加一张图 |
| HelloGitHub | 中高 | 接受自荐 [L10] | 按它的表单 |
| **少数派 Matrix** | 中高：读者重审美 | 邀请制，可申请并说明要自荐产品；开发者以作者身份介绍，不能冒充用户写评测 [L7] | 一篇长文：为什么、怎么画、数据怎么一条条核 |
| 即刻 | 中 | 未查到规则 | 短帖加截图 |
| 知乎 | 中：长尾问答 | 营销软文会被处理（第三方说法）| 回答「有哪些好看的中国地图、城市数据网站」这类问题，写明自己是作者 |
| 小红书 | 高（你原定的渠道） | 禁止站外导流：联系方式、其他平台链接、二维码、小程序都算 [L8] | 家乡卡、城市特写；图上只印名字和网址，不放二维码（第 10 项）；**审图号风险最高** |
| B站 | 中高 | 规则未核实 | 1–3 分钟录屏：从家乡飞到一位历史人物的行迹 |
| 豆瓣 | 低–中 | 各小组自定 | 地理、历史类小组 |

发帖前要准备好：一个能收到反馈的渠道（`TODOS.md` 里「纠错入口」还等你定），以及一句话说明边界画法依据和「未申请审图号」，因为一定会有人问。

---

## 八、怎么知道有没有用

| 办法 | 能看到什么 | 要不要在网站上加代码 | 和「本站不放统计代码」冲突吗 |
|---|---|---|---|
| Google Search Console | 别人搜什么词看到我们、点了几次、哪些网页被收录 | 不用（DNS 验证）| 不冲突 |
| 必应站长工具 | 同上（必应，含大陆的必应用户）| 不用 | 不冲突 |
| 百度搜索资源平台 | 收录和抓取情况（未核实有哪些报表）| 验证可能要在网页里放一个标签，不收集访客信息 | 基本不冲突 |
| GitHub 流量页 | 仓库近 14 天访问、来源网站、热门页面（不含搜索引擎和 GitHub 自己）[GH4] | 不用 | 不冲突 |
| 各平台帖子数据 | 点赞、评论、浏览 | 不用 | 不冲突 |
| Vercel Web Analytics | 访问量、来源、页面、国家 | **要加一段统计脚本** | **冲突**，要你定（D4）|
| Vercel 自带的运行监控 | 免费版只留 12 小时，不分页面 [V5] | 不用 | 不冲突，但没用 |

Vercel Web Analytics 的事实：不用 Cookie，用请求生成的哈希区分访客，哈希每天重置，所以跨天、跨网站都认不出同一个人；默认只给汇总数据 [V3]。免费版每月 5 万次事件，同一账号下所有项目共用，用完就停到下个月 [V4]。

**成功信号（4 到 8 周后看）**：Search Console 里被收录的网页数接近城市页总数（约 750 页）；城市名相关的搜索开始有展示和点击；GitHub 流量页出现 HN、V2EX、周刊等来源；百度 `site:chinamap.app` 能查到网页。

---

## 九、只有你能定的事

**D1. 先服务谁。**
- A. 先海外和华语圈（Google、必应、HN、Reddit）加中文开发者圈（V2EX、周刊、少数派）：不碰大陆大众平台，审图号风险最小；但 `PRODUCT.md` 定的主要用户是国内的。
- B. 先大陆大众平台（小红书、B站）：最贴近目标用户；审图号风险最大，网站在国内可能慢，百度不一定搜得到。
- C. 两边同时。
- **我推荐 A 先走 2 到 4 周**，同时你决定 D5、D6，再上 B。

**D2. 城市页让数字可以被搜到、被引用。**
- A. 做城市页，数字和出处都写出来，不提供文件下载，不用 Dataset 标注（推荐）。
- B. 城市页只写名胜和人物，不写统计数字：更保守，但丢掉一半长尾。
- C. 不做城市页：没有被搜到的主要来源。

**D3. 用谁的账号、在哪些平台发、你有多少时间回复。** HN 和 Reddit 发帖后几小时内的英文回复最关键；小红书、B站要持续发。也可以只挑其中两三个。

**D4. 统计。**
- A. 维持「不放统计代码」，只看 Search Console、必应、GitHub（推荐先这样）。
- B. 加 Vercel 的无 Cookie 统计，同时把「关于」页那句改成如实说明（例如「只统计访问总数，不用 Cookie，不能认出个人」）。
- C. 以后有了「钤印认乡」的后端再自己记数。

**D5. 审图号和在大陆推广的音量。**
- A. 维持公测现状，大陆只在开发者圈小范围发，大众平台只发城市特写；接受被要求下线的风险。
- B. 按条例走送审：要有测绘资质的编制单位（个人能否送审未核实），要改成标准地图依据，周期 20 个工作日起。
- C. 大陆版底图直接用自然资源部标准地图、不做改动才免审；我们的画风改动很可能不算「直接使用」（未核实）。
- 这是法律问题，以上不是法律意见。若要大张旗鼓地在国内推，建议先问一位懂测绘法的律师或当地自然资源部门。

**D6. ICP、国内主机和域名。** 先查 `.app` 能不能备案（第五节）。不能的话，国内正式版要另买 .cn 或 .com 域名，要实名、要几周，主机要换到国内（花钱）。备案后百度收录、微信分享卡片才可能顺利（前者未核实）。

**D7. AI 搜索和训练爬虫。** 允许 AI 搜索（ChatGPT 搜索等）引用，能多一条被发现的路；是否允许拿去训练模型，和 CBDB「非商业、相同方式共享」的条件有关。我推荐：允许搜索类爬虫，挡训练类爬虫。

**D8. 几件公开的小事**：README 的公开内容、LICENSE 整理（2026-12-02 用户说可以，已上线）；反馈渠道用 GitHub Issues 还是邮箱（`TODOS.md` 已列）。

**另外要你动手的操作（不需要决定，只需要登录）**：Vercel 里把 `.vercel.app` 地址设成跳转；Search Console 和必应的 DNS 验证；GitHub 仓库的简介、网站、标签、预览图。

---

## 十、没能核实的

- 百度是否渲染 JavaScript、是否收录海外未备案网站、能否给这类网站验证；360、搜狗站长平台现状。
- `.app` 后缀能不能做 ICP 备案。
- 个人能否申请地图审核、2019 年后送审是否仍要测绘资质；针对个人网站的执法案例。
- 微信不用 JS-SDK 时是否读取 og:image。
- r/dataisbeautiful、r/MapPorn、r/china 的现行版规，Reddit 对新账号的限制；B站、即刻、豆瓣的推广规则。
- 各 awesome 清单是否仍在维护。
- 「杭州 常住人口 2023」这类词的真实搜索量（没有关键词工具）。
- cn.bing.com 是否与必应国际版共用索引。
- 网站现在是否已被任何搜索引擎收录（本会话的搜索工具查不到，引擎未知）。
- 官方文档是通过搜索摘录读的，不是直接打开原页面；关键条文（尤其第五节的法规）以官方原文为准。

---

## 出处

**Google / web.dev**
- [G1] JavaScript SEO basics（用 History API 而不是 #；只顺着 `<a href>` 找链接）：https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics
- [G2] Fix Search-related JavaScript problems（# 片段不可靠；AJAX 抓取方案 2015 年弃用）：https://developers.google.com/search/docs/crawling-indexing/javascript/fix-search-javascript
- [G3] Dynamic rendering as a workaround（推荐服务器渲染或预渲染；并非所有爬虫都能运行 JS）：https://developers.google.com/search/docs/crawling-indexing/javascript/dynamic-rendering
- [G4] Locale-adaptive pages（Googlebot 默认从美国 IP 抓、不带 Accept-Language；推荐不同网址加 hreflang）：https://developers.google.com/search/docs/specialty/international/locale-adaptive-pages
- [G5] Tell Google about localized versions of your page（hreflang 要列自己和所有版本；Google 不用 lang 属性判断语言）：https://developers.google.com/search/docs/specialty/international/localized-versions
- [G6] How x-default can help you（2023）：https://developers.google.com/search/blog/2023/05/x-default
- [G7] Managing multi-regional and multilingual sites（网址参数区分语言「不推荐」，此标注见法文、日文版）：https://developers.google.com/search/docs/specialty/international/managing-multi-regional-sites
- [G8] How to specify a canonical URL：https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls
- [G9] Handling legitimate cross-domain content duplication（2009-12）：https://developers.google.com/search/blog/2009/12/handling-legitimate-cross-domain
- [G10] Spam policies for Google web search（隐藏文字、门页、批量内容滥用）：https://developers.google.com/search/docs/essentials/spam-policies
- [G11] March 2024 core update and new spam policies：https://developers.google.com/search/blog/2024/03/core-update-spam-policies
- [G12] Provide a site name to Google Search：https://developers.google.com/search/docs/appearance/site-names
- [G13] Define a favicon to show in search results：https://developers.google.com/search/docs/appearance/favicon-in-search
- [G14] Influencing your title links：https://developers.google.com/search/docs/appearance/title-link
- [G16] Dataset structured data：https://developers.google.com/search/docs/appearance/structured-data/dataset
- [G17] Understanding page experience；The role of page experience（2023-04）：https://developers.google.com/search/docs/appearance/page-experience ；https://developers.google.com/search/blog/2023/04/page-experience-in-search
- [G18] How the Core Web Vitals thresholds were defined：https://web.dev/articles/defining-core-web-vitals-thresholds
- [G19] Add a website property to Search Console：https://support.google.com/webmasters/answer/34592
- [G20] URL Inspection tool：https://support.google.com/webmasters/answer/9012289
- [G21] An update on doorway pages（2015）：https://developers.google.com/search/blog/2015/03/an-update-on-doorway-pages

**必应**
- [B1] Import sites from Search Console to Bing Webmaster Tools：https://blogs.bing.com/webmaster/september-2019/Import-sites-from-Search-Console-to-Bing-Webmaster-Tools
- [B2] IndexNow FAQ（参与者：Bing、Naver、Seznam、Yandex、Yep）：https://www.indexnow.org/faq

**Vercel**
- [V1] Avoiding duplicate content with vercel.app URLs：https://vercel.com/kb/guide/avoiding-duplicate-content-with-vercel-app-urls
- [V2] Are Vercel preview deployments indexed：https://vercel.com/kb/guide/are-vercel-preview-deployment-indexed-by-search-engines
- [V3] Web Analytics privacy and compliance：https://vercel.com/docs/analytics/privacy-policy ；GA 公告：https://vercel.com/blog/vercel-web-analytics-is-now-generally-available
- [V4] Web Analytics limits and pricing：https://vercel.com/docs/analytics/limits-and-pricing
- [V5] Observability limits and pricing：https://vercel.com/docs/observability/limits-and-pricing

**GitHub**
- [GH1] Classifying your repository with topics：https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/classifying-your-repository-with-topics
- [GH2] Customizing your repository's social media preview：https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/customizing-your-repositorys-social-media-preview
- [GH3] Licensing a repository：https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository
- [GH4] Viewing traffic to a repository：https://docs.github.com/en/repositories/viewing-activity-and-data-for-your-repository/viewing-traffic-to-a-repository
- [GH5] V2EX：GitHub robots.txt 与百度（论坛，未核实）：https://www.v2ex.com/t/404259

**中国：搜索、备案、地图**
- [C1] 阿里云：如何在百度站长平台验证网站：https://help.aliyun.com/zh/swbs/user-guide/verify-a-website-on-baidu-webmaster-platform
- [C2] 阿里云：站点地图（百度提交路径）：https://help.aliyun.com/zh/dws/site-map
- [C3] 阿里云：不同场景下的 ICP 备案说明：https://help.aliyun.com/knowledge_detail/102270.html
- [C4] 阿里云：准备和检查域名（后缀须经工信部批复）：https://help.aliyun.com/zh/icp-filing/basic-icp-service/user-guide/prepare-and-check-the-domain-name
- [C5] 《非经营性互联网信息服务备案管理办法》（信息产业部令第 33 号）：https://www.cac.gov.cn/2005-02/09/c_1112147171.htm
- [C6] 《地图管理条例》（国务院令第 664 号）：https://www.gov.cn/zhengce/content/2015-12/14/content_10403.htm
- [C7] 《地图审核管理规定》（2019 修正）文本：https://www.mfa.gov.cn/wjb_673085/zzjg_673183/bjhysws_674671/bhflfg/dtdmxgfl/202303/P020230313586143347764.pdf
- [C8] 昌都市自然资源局：未按规定送审地图的处罚依据（引第四十九条全文）：https://zrzy.changdu.gov.cn/gtzyj/qzqdy/202506/d11d265935b5404c983152cd54368101.shtml ；条例全文另见云南省自然资源厅：https://dnr.yn.gov.cn/html/2023/falvfagui_0825/42791.html
- [C9] 澎湃：北京通报 6 起「问题地图」典型案例：https://m.thepaper.cn/newsDetail_forward_25019857
- [C10] 自然资办函〔2024〕972 号（转载）：https://www.secrss.com/articles/66585
- [C11] StatCounter：中国搜索引擎份额：https://gs.statcounter.com/search-engine-market-share/all/china
- [C12] 微信 JS-SDK 说明：https://developers.weixin.qq.com/doc/service/en/guide/h5/jssdk.html
- [C13] V2EX：微信分享缩略图讨论（社区）：https://www.v2ex.com/t/961962
- [C14] 百度渲染爬虫（第三方）：https://api.darkvisitors.com/agents/baiduspider-render ；https://www.chinafy.com/blog/technical-seo-checklist-for-baidu

**渠道**
- [L1] Show HN 规则：https://news.ycombinator.com/showhn.html
- [L2] HN guidelines：https://news.ycombinator.com/newsguidelines.html
- [L3] r/dataisbeautiful 说明：https://en.wikipedia.org/wiki/R/dataisbeautiful ；版规以 https://www.reddit.com/r/dataisbeautiful/ 侧栏为准；r/MapPorn 以 https://www.reddit.com/r/MapPorn/ 为准
- [L4] Reddit 自我推广（第三方整理）：https://redship.io/blog/reddit-self-promotion-rules-2026
- [L5] Product Hunt：How Product Hunt works：https://www.producthunt.com/launch/how-product-hunt-works ；Launch guide：https://www.producthunt.com/launch/before-launch
- [L6] V2EX 分享创造：https://www.v2ex.com/go/create ；站务说明：https://www.v2ex.com/t/30796
- [L7] 少数派：什么是 Matrix：https://sspai.com/post/65521
- [L8] 光明网：小红书交易导流规则：https://m.gmw.cn/2025-03/12/content_1303989067.htm
- [L9] 科技爱好者周刊：https://github.com/ruanyf/weekly
- [L10] HelloGitHub：https://hellogithub.com
- [L11] https://github.com/dh-tech/awesome-digital-humanities ；https://github.com/sshuair/awesome-gis ；https://github.com/simsieg/awesome-maps

**其他**
- [O1] The Open Graph protocol：https://ogp.me/
- [O2] CC BY-NC-SA 4.0 法律文本：https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode ；署名建议（TASL）：https://wiki.creativecommons.org/wiki/Best_practices_for_attribution
- [O3] Sitemaps 协议：https://www.sitemaps.org/protocol.html
- [O4] Overview of OpenAI crawlers：https://developers.openai.com/api/docs/bots
- [O5] Google-Extended 不影响 Google 搜索：Google common crawlers 文档 https://developers.google.com/search/docs/crawling-indexing/google-common-crawlers ；报道 https://www.seroundtable.com/google-extended-seo-36865.html
