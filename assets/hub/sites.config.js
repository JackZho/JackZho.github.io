/* ============================================================================
 *  首页作品配置表（以后增删作品只改这个文件）
 * ============================================================================
 *  新增作品：把 sites 里的某一段 { ... } 复制一份，改好字段，挪到想要的位置。
 *  删掉作品：直接删掉对应的 { ... }。
 *  暂时隐藏：保留配置，加一行 hidden: true 即可。
 *
 *  字段说明
 *  ---------------------------------------------------------------------------
 *  id        必填  唯一标识（仅内部使用，不显示）
 *  title     必填  作品标题
 *  desc      必填  一句话简介（建议 28 字以内，卡片上最多三行）
 *  href      必填  入口地址（相对路径，写完整 index.html 最稳）
 *  tags      选填  标签数组，第一个标签同时作为顶部的分类筛选
 *  icon      选填  卡片图标（任意 emoji / 字符）
 *  accent    选填  卡片主题色（十六进制，如 "#ff8a3d"）
 *  featured  选填  true 时卡片占两格，更醒目
 *  external  选填  true 时在新标签页打开（站外链接用）
 *  hidden    选填  true 时不在首页展示
 * ---------------------------------------------------------------------------
 *  备注：911img、bxysrkl、sorry-hanhan、wybirth、zxjySign 目前不放到首页。
 *       哪一天想放出来，按同样的格式把它们加回下面的数组即可。
 * ========================================================================== */

window.SITE_CONFIG = {
  profile: {
    name: "JavaZhou",
    handle: "@JackZho",
    badge: "创意网页收藏馆",
    titleA: "在代码里",
    titleB: "造一点魔法",
    subtitle:
      "这里收藏了我用 HTML、CSS 和 JavaScript 折腾出来的小作品：会绽放的烟花、会唱歌的生日惊喜、圣诞夜的灯光，也有认真做出来的工具页面。挑一张卡片，推门进去看看。",
    github: "https://github.com/JackZho"
  },

  sites: [
    {
      id: "fireworks",
      title: "送给程梦月的烟花",
      desc: "Canvas 手写烟花秀，点一下夜空就炸开一朵，光点拖着尾巴散落。",
      href: "fireworks/index.html",
      tags: ["互动", "视觉"],
      icon: "🎆",
      accent: "#ff8a3d",
      featured: true
    },
    {
      id: "habir",
      title: "Happy Birthday",
      desc: "拆成登录、蛋糕、回忆和彩蛋的生日互动页，藏着给寿星的小惊喜。",
      href: "habir/index.html",
      tags: ["互动", "生日"],
      icon: "🎂",
      accent: "#f472b6"
    },
    {
      id: "chrimist",
      title: "真夜鹿 · 圣诞节快乐",
      desc: "带音乐和视频的圣诞夜贺卡，把雪、鹿和回忆装进同一页里。",
      href: "chrimist/index.html",
      tags: ["节日", "视觉"],
      icon: "🦌",
      accent: "#34d399"
    },
    {
      id: "teachDay",
      title: "教师节快乐",
      desc: "教师节主题祝福页，把想说的话认真写了下来。",
      href: "teachDay/index.html",
      tags: ["节日", "祝福"],
      icon: "🌷",
      accent: "#38bdf8"
    },
    {
      id: "lanshi",
      title: "揽时 · 揽件运营台",
      desc: "上门揽件时效分析看板：逐月回测、指标拆解、异常追踪。",
      href: "lanshi/index.html",
      tags: ["工具", "数据"],
      icon: "📊",
      accent: "#2dd4bf"
    },
    {
      id: "wanso",
      title: "万搜网",
      desc: "常用搜索引擎聚合导航，一个输入框直达所有想去的搜索。",
      href: "wanso/index.html",
      tags: ["工具", "导航"],
      icon: "🔍",
      accent: "#60a5fa"
    },
    {
      id: "nmExpress",
      title: "牛马快递",
      desc: "仿真实物流官网的多页面站点：查件、寄件、网点、关于我们。",
      href: "nmExpress/app/index.html",
      tags: ["工具", "站点"],
      icon: "📦",
      accent: "#fbbf24"
    },
    {
      id: "Countdown",
      title: "26 考研倒计时",
      desc: "把目标日期挂在每天都会打开的页面上，提醒自己再坚持一下。",
      href: "Countdown/index.html",
      tags: ["工具", "学习"],
      icon: "⏳",
      accent: "#a78bfa"
    }
  ]
};
