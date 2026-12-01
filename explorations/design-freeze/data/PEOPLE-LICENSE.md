# people.json · 许可 / Licence

`people.json` 整理自中国历代人物传记资料库（China Biographical Database, CBDB）2025-10-10 版（Hugging Face 数据集
`cbdb/cbdb-sqlite`，提交 9a967d68），按 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 提供，
与原数据的许可相同。只可非商业使用；转用请同样署名 CBDB 与版本，并以相同许可发布。

我们改动了什么：只选人名、年份、朝代、籍贯与居住地、葬地和任官的官名、地点、年份；只收在维基百科有词条的人
（排序依据维基数据，CC0）；把 CBDB 的地点按经纬度归到今天的地级市；坐标可疑或范围太大的地点不归城；繁体转简体。
做法见 `build_people.py` 与 `docs/DATA-COLLECTION.md` 第八节。

本站与 CBDB、哈佛大学、中研院、北京大学没有隶属或认可关系。数据按原样提供，不作任何保证（见 CBDB 的免责声明：
https://github.com/cbdb-project/cbdb_sqlite/blob/master/LICENSE.md）。CBDB：https://cbdb.hsites.harvard.edu/

Derived from the China Biographical Database (CBDB), release 2025-10-10, licensed CC BY-NC-SA 4.0; offered under the
same licence, non-commercial use only. Changes: fields selected, people limited to those with a Wikipedia article
(ranked with Wikidata, CC0), places filed under today's prefecture-level cities by their coordinates, suspect or
province-level places left out, traditional characters converted to simplified. No endorsement by CBDB or its partner
institutions is implied. Provided as is, without warranty. The rest of this repository's MIT licence does not apply to
this file.
