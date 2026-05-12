# wechat-moment 独立项目计划

## Summary

在本地 `moment` 目录新建独立项目，对应远端仓库 `https://github.com/Yolanda-Jie/wechat-moment`。不直接 fork 原 `wechat-cli` 仓库，也不在现有 npm 包装器上改；只复用其必要的本地微信数据库解密、配置、联系人解析思路，新增专门导出朋友圈的 CLI：`wechat-moment`。

第一版支持 macOS 微信 4.x，读取本机 `db_storage/sns/sns.db`，导出朋友圈文本、链接、媒体元数据，给用户后续按任意目标交给 AI 分析。

## Key Changes

- 项目形态
  - 在 `moment` 下创建 Python package：`wechat_moment`。
  - CLI 命令名：`wechat-moment`。
  - 远端仓库：`Yolanda-Jie/wechat-moment`。
  - 保留 Apache-2.0 license，并在 README 写明部分数据库解密思路/代码参考自 `wechat-cli`。

- 复用/改造基础能力
  - 复制并最小化改造 `wechat-cli` 的配置、密钥读取、数据库页级解密、WAL patch、联系人解析逻辑。
  - 默认读取 `~/.wechat-cli/config.json` 和 `~/.wechat-cli/all_keys.json`，避免第一版重做 `init`。
  - 若缺少配置或 `sns/sns.db` 密钥，提示用户先运行现有 `wechat-cli init`。

- 新增导出命令
  - `wechat-moment export`
  - 参数：
    - `--start-time TEXT` / `--end-time TEXT`，默认最近 7 天。
    - `--user TEXT`，可重复，支持昵称、备注、wxid。
    - `--format jsonl|json|markdown`，默认 `jsonl`，用户自主选择。
    - `--output PATH`，不传则 stdout。
    - `--limit INTEGER`
    - `--fetch-links`，可选抓取转发链接网页标题、meta 描述、正文摘录。
    - `--include-ads`，默认不导出广告朋友圈。

- 导出内容
  - 从 `SnsTimeLine(tid, user_name, content, pack_info_buf)` 解析朋友圈。
  - XML 中提取：发表人、时间、文案、转发链接、缩略图 URL、原图 URL、视频 URL、点赞/评论列表。
  - 默认不解本地 `Sns/Img` 封装图片，不下载正文图片。
  - 输出字段包含：`post_id`, `username`, `display_name`, `timestamp`, `time`, `text`, `post_type`, `link`, `media`, `engagement`。

## Test Plan

- 本机验证：
  - `wechat-moment export`
  - `wechat-moment export --format markdown`
  - `wechat-moment export --user "某备注名"`
  - `wechat-moment export --start-time "2026-05-01" --end-time "2026-05-12"`
  - `wechat-moment export --fetch-links --limit 20`

- 单元测试：
  - 朋友圈 XML：纯文本、图片、多图、视频、转发链接、未知类型。
  - 输出格式：JSONL 每行合法 JSON，JSON 完整可解析，Markdown 人类可读。
  - 时间过滤、用户过滤、空结果、缺少密钥、链接抓取失败。
  - 不回归原始微信数据，不写入微信目录，只读本地数据库和缓存。

## Assumptions

- 第一版不 fork 原仓，而是独立仓库加 attribution。
- 第一版依赖用户已经用现有 `wechat-cli init` 提取过密钥。
- 第一版只支持 macOS 微信 4.x。
- 第一版目标是“导出数据”，不内置 AI 推荐逻辑；用户可以把 JSONL/JSON/Markdown 交给任意 AI 工作流分析。
- 图片第一版只导出 URL 和数量等元数据，不做全量图片读取。
