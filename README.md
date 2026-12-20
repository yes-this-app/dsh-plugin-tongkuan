# 同款 · YesThis for DSH

[![云海之上的鲸 · A whale above the clouds](https://tongkuan.app/assets/54.webp)](https://tongkuan.app/works/54/#piece/54)

**先看作品，再用自己的题材做一版。** Try a project before installing.

[微缩工作室 · Miniature studio](https://tongkuan.app/works/16/#piece/16) · [网页演示 · Slides](https://tongkuan.app/works/20/#piece/20) · [互动星系 · Galaxy](https://tongkuan.app/works/30/#piece/30)

[安装与入门示例 · Quick start](https://tongkuan.app/agents/)

用 tongkuan_prompt 离线查找 [20 个提示词](https://tongkuan.app/examples/)，例如「给我一个周报提示词」。

Use tongkuan_prompt offline to find [20 examples](https://tongkuan.app/en/examples/). Try “Give me a poster prompt.”

使用 tongkuan_find 搜索应用、插件与作品，tongkuan_start 准备任务，tongkuan_make 生成制作说明。返回的 local 字段是 https://tongkuan.app 上的网页链接。插件按需同步已审核的公开目录，断网时使用当前会话缓存或内置目录，不自动安装工具、上传材料或支付。

Search with tongkuan_find, prepare a task with tongkuan_start, or adapt a work with tongkuan_make. Only the public directory is fetched. No search terms are sent. Open the returned local URL on tongkuan.app to continue. Third-party links are references only.

## 安装 · Install

任选一种方式即可。Choose one installation method.

### 官网索引 · DSH plugin manager

在 DSH 插件中启用实验性自定义插件索引。在「发现」里添加下方地址，核对来源和版本，确认安装同款。试试「用同款帮我做一张活动海报」。

Enable experimental custom plugin indexes in DSH Plugins. Under Discover, add the following source, check the package source and version, and confirm installation. Try “Make an event poster with YesThis.”

```text
https://tongkuan.app/dsh/index.json
```

### GitHub · DSH CLI

已安装 DSH 的用户可在终端直接安装。以下命令将版本固定为已验证的 0.7.10。

With DSH installed, run this in a terminal to install the verified 0.7.10 revision.

```sh
dsh plugin --profile web add github:yes-this-app/dsh-plugin-tongkuan#9f6a4e96f8d36aade094275b44caceb9f60196e1 --ignore-scripts
```

### 试一试 · Try it

> 用同款搜索「周末活动海报」，参考第 48 号作品，把主题换成「周日手冲课」。给我制作说明和作品链接。

> Use YesThis to search for “event poster”. Adapt work 48 for a “Sunday coffee workshop”. Give me the brief and the example link.

[查看参考作品](https://tongkuan.app/works/48/) · [View the example](https://tongkuan.app/en/works/48/)

Tested with DSH 0.2.2-alpha.3. The built-in directory works offline. The only network request made by the plugin is a periodic check for reviewed updates on tongkuan.app. Website features depend on the deployed site version.
