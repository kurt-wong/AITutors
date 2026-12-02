# Manifests

`asset_index.json` 是 Knowledge Intelligence 的资产索引：记录当前可消费版本、输入版本/哈希、
Rulebook/Prompt/模型信息、输出哈希与验证/接受状态。

更新规则：

- 新版本追加，不覆盖旧条目；
- 哈希必须来自实际文件；
- `validation_status` / `acceptance_status` 必须与对应资产的 manifest 一致；
- 未通过程序校验的资产只能标记 `candidate` / `pending`。
