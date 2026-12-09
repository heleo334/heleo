# SCAPI Grok 图生视频

- 提交使用 `POST https://api.scapi.net/api/async/video_grok_imagine`。提交前核对服务状态、参数和计费。将密钥放在 `Authorization` 请求头，运行时从环境变量 `SCAPI_KEY` 或本机的密钥配置读取。
- 请求体使用 `prompt`、字符串 `duration: "10"`、`aspect_ratio: "9:16"` 和 `image_urls: ["已选定妆图的 HTTPS 直链"]`。每张定妆图对应一条口播时，单独提交任务。参考图地址应在渲染期间可读取。团队人像优先走项目已授权的存储或短时受控链接。预检图片可读性，必要时生成同画幅的轻量传输副本。
- 任务 ID 从 `data.id` 读取并即时记录。用 `GET https://api.scapi.net/api/async/detail?id=<任务ID>` 轮询，状态 0/1 在处理，2 成功，3 失败。成功后及时下载并验证 `data.result` 中的文件，结果链接可能过期。
- 并发以在途任务数计算。可从已验证的并发数量起步，例如 4 条。文档公布的请求频率与账号渲染并发是两个指标。遇到限流时退避。已有任务 ID 时继续查询这一任务。提交结果不明确时先查调用记录。确认请求未被接受后再补交。

[提交接口文档](https://api.scapi.net/doc/62) · [结果查询文档](https://api.scapi.net/doc/47)
