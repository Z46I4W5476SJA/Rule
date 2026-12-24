# AI 分流规则

日常分流按以下顺序匹配，每行一条规则，不写策略名。

1. [own-reject.list](own-reject.list) 拒绝连接
2. [own-proxy.list](own-proxy.list) 使用 Own 策略组
3. [own-direct.list](own-direct.list) 直接连接

1Password US 已合并到 Own。仓库公开，请勿写入订阅链接、密钥或私人地址。旧版 1PasswordUS.list 仅供历史配置兼容。

AI 规则全部来自下方四个上游。北京时间每天 03:17 排队更新，修改生成脚本或工作流也会触发。可在 Actions 的 Update AI rules 中手动运行。

工作流只写入 Ai.list 和 Ai.yaml。它会去除重复规则，合并选项一致的相邻或重叠 IP 网段。下载失败、来源明显缩减或语音数据过旧时，任务会报错并保留上一版。客户端另有缓存和刷新周期。

## Surge

```ini
RULE-SET,https://raw.githubusercontent.com/Z46I4W5476SJA/Rule/refs/heads/main/Ai.list,Ai
```

## Clash Meta / Mihomo

```yaml
rule-providers:
  Ai:
    type: http
    behavior: classical
    format: yaml
    url: "https://raw.githubusercontent.com/Z46I4W5476SJA/Rule/refs/heads/main/Ai.yaml"
    interval: 86400
rules:
  - RULE-SET,Ai,Ai
```

两端需要已有 Ai 策略组。URL-REGEX 仅生成到 Surge。上游整段 IP-ASN 规则不自动导入，以免需要额外 ASN 数据库。支持的其他类型为 DOMAIN、DOMAIN-SUFFIX、DOMAIN-KEYWORD、IP-CIDR、IP-CIDR6、IP-ASN、PROCESS-NAME。

## 来源与验证

- [inkzuji/Rules](https://github.com/inkzuji/Rules/blob/main/surge/AI.list)
- [SukkaW/Surge](https://github.com/SukkaW/Surge) 的 [AI 域名](https://ruleset.skk.moe/List/non_ip/ai.conf) 和 [AI IP](https://ruleset.skk.moe/List/ip/ai.conf)，按 [AGPL-3.0](https://www.gnu.org/licenses/agpl-3.0.html) 提供。合并、格式转换和去重见 [生成脚本](scripts/merge_ai.py)。
- [OpenAI ChatGPT Voice](https://openai.com/chatgpt-voice.json) 提供语音 IP，并非 Dot 专用地址表。

使用 Python 3 和 curl。在仓库根目录运行 `python3 scripts/test_merge_ai.py` 测试，再运行 `python3 scripts/merge_ai.py` 生成两份文件。
