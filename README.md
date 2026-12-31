# myWeb
主要存储我的网页项目

https://jackzho.github.io/

## 首页作品列表

首页卡片由 `assets/hub/sites.config.js` 里的列表渲染，改这个文件就能增删作品：

- 新增：复制一条 `{ ... }`，改 `title / desc / href / tags / icon / accent`
- 隐藏：删掉对应条目，或加 `hidden: true`
- 首页暂不展示：`911img`、`bxysrkl`、`sorry-hanhan`、`wybirth`、`zxjySign`

样式与交互在 `assets/hub/hub.css`、`assets/hub/hub.js`，全部本地资源，不依赖外部 CDN。
