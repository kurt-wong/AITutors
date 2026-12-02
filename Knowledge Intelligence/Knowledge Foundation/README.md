# Knowledge Foundation — 只读输入适配

Knowledge Foundation 的正式基线仍由 **Preprocessing** 生产与持有：

```text
Preprocessing/knowledge_foundation/v0.1_usable/
  manifest.json  SHA-256 = 56076aee…4598ea
  7,230 nodes / 12,744 contents / 5,056 relations / 3,210 quarantine
```

本目录不存放第二份可独立修改的基线。Knowledge Intelligence 只通过以下方式消费：

1. `manifest.json` 的版本、哈希与计数；
2. 相对路径 + 文件哈希（builder 会逐文件校验）；
3. `Knowledge Intelligence/Knowledge Canonical` 的只读指针（`definition_source`）。

若需新的知识基线，必须由 Preprocessing 产生新版本并在本层登记新的 `asset_version` 与哈希；不得原地修改 `V0.1-usable`。
