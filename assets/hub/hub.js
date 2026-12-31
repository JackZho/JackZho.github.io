/* ============================================================================
 *  JavaZhou · 首页脚本
 *  1) 读取 assets/hub/sites.config.js 渲染作品卡片、分类筛选、随机逛逛
 *  2) 手写 Canvas 粒子引擎：星尘连线 / 指针牵引 / 点击迸发 / 流星
 *  全部逻辑本地运行，不依赖任何第三方库或 CDN
 * ========================================================================== */
(function () {
  'use strict';

  /* ------------------------------------------------------------------ *
   *  基础工具
   * ------------------------------------------------------------------ */
  const $ = (sel, root) => (root || document).querySelector(sel);
  const $$ = (sel, root) =>
    Array.prototype.slice.call((root || document).querySelectorAll(sel));

  const el = (tag, cls, text) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  };

  const hexToRgb = (hex) => {
    let h = String(hex || '').trim().replace('#', '');
    if (h.length === 3) h = h.split('').map((c) => c + c).join('');
    if (!/^[0-9a-fA-F]{6}$/.test(h)) return [139, 123, 255];
    return [
      parseInt(h.slice(0, 2), 16),
      parseInt(h.slice(2, 4), 16),
      parseInt(h.slice(4, 6), 16)
    ];
  };

  const ARROW =
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" ' +
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<path d="M5 12h14M13 6l6 6-6 6"/></svg>';

  const ARROW_UP_RIGHT =
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" ' +
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<path d="M7 17L17 7M9 7h8v8"/></svg>';

  const reduceMotion =
    !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  const finePointer =
    !!(window.matchMedia && window.matchMedia('(hover: hover) and (pointer: fine)').matches);

  /* ------------------------------------------------------------------ *
   *  读取配置
   * ------------------------------------------------------------------ */
  const cfg = window.SITE_CONFIG || {};
  const profile = cfg.profile || {};
  const sites = Array.isArray(cfg.sites)
    ? cfg.sites.filter((s) => s && s.title && s.href && !s.hidden)
    : [];

  const catOf = (site) =>
    (Array.isArray(site.tags) && site.tags[0]) ? String(site.tags[0]) : '其他';

  /* ------------------------------------------------------------------ *
   *  文案 / 链接 / 年份
   * ------------------------------------------------------------------ */
  const setText = (id, text) => {
    const node = document.getElementById(id);
    if (node && text) node.textContent = text;
  };

  setText('brandName', profile.name);
  setText('badge', profile.badge);
  setText('titleA', profile.titleA);
  setText('titleB', profile.titleB);
  setText('subtitle', profile.subtitle);
  setText('statCount', String(sites.length).padStart(2, '0'));
  document.title =
    (profile.name || 'JavaZhou') + ' 的主页' + (profile.badge ? ' · ' + profile.badge : '');

  if (profile.github) {
    $$('[data-github]').forEach((a) => {
      a.href = profile.github;
    });
  }
  setText('year', String(new Date().getFullYear()));

  /* ------------------------------------------------------------------ *
   *  渲染作品卡片
   * ------------------------------------------------------------------ */
  const grid = $('#grid');
  const filtersEl = $('#filters');
  const cells = [];

  function buildCards() {
    if (!grid) return;
    if (!sites.length) {
      grid.appendChild(el('div', 'empty', '还没有作品，去 assets/hub/sites.config.js 里添加吧。'));
      return;
    }

    sites.forEach((site, index) => {
      const rgb = hexToRgb(site.accent);
      const tags = Array.isArray(site.tags) ? site.tags.filter(Boolean) : [];
      const cat = catOf(site);

      const cell = el('div', 'cell' + (site.featured ? ' wide' : ''));
      cell.dataset.cat = cat;

      const card = el('a', 'card');
      card.href = site.href;
      card.style.setProperty('--accent', site.accent || '#8b7bff');
      card.style.setProperty('--accent-rgb', rgb.join(','));
      if (site.external) {
        card.target = '_blank';
        card.rel = 'noopener noreferrer';
      }

      const top = el('div', 'card-top');
      const icon = el('span', 'card-icon', site.icon || '✦');
      icon.setAttribute('aria-hidden', 'true');
      top.appendChild(icon);
      top.appendChild(el('span', 'card-index', String(index + 1).padStart(2, '0')));

      const title = el('h3', 'card-title', site.title);
      const desc = el('p', 'card-desc', site.desc || '');

      const foot = el('div', 'card-foot');
      const tagWrap = el('div', 'card-tags');
      tags.forEach((t) => tagWrap.appendChild(el('span', 'tag', String(t))));

      const go = el('span', 'card-go');
      go.innerHTML = (site.external ? '打开' : '进入') + ARROW + (site.external ? ARROW_UP_RIGHT : '');
      // 外链时只保留一个箭头图标（去掉第一个向右箭头）
      if (site.external) {
        const svgs = go.querySelectorAll('svg');
        if (svgs.length > 1) svgs[0].remove();
      }

      foot.appendChild(tagWrap);
      foot.appendChild(go);

      card.appendChild(top);
      card.appendChild(title);
      card.appendChild(desc);
      card.appendChild(foot);

      cell.appendChild(card);
      grid.appendChild(cell);
      cells.push(cell);
    });
  }

  /* 卡片聚光灯：鼠标在卡片内移动时更新径向渐变中心 */
  function bindCardSpotlight() {
    if (!grid) return;
    let pending = 0;
    let target = null;
    let px = 0;
    let py = 0;

    grid.addEventListener(
      'pointermove',
      (e) => {
        if (e.pointerType === 'touch') return;
        const card = e.target && e.target.closest ? e.target.closest('.card') : null;
        if (!card) return;
        target = card;
        px = e.clientX;
        py = e.clientY;
        if (pending) return;
        pending = requestAnimationFrame(() => {
          pending = 0;
          if (!target) return;
          const rect = target.getBoundingClientRect();
          if (!rect.width || !rect.height) return;
          target.style.setProperty('--mx', (((px - rect.left) / rect.width) * 100).toFixed(1) + '%');
          target.style.setProperty('--my', (((py - rect.top) / rect.height) * 100).toFixed(1) + '%');
        });
      },
      { passive: true }
    );
  }

  /* ------------------------------------------------------------------ *
   *  分类筛选
   * ------------------------------------------------------------------ */
  const CAT_ALL = '全部';
  let chips = [];

  function buildFilters() {
    if (!filtersEl) return;
    const cats = [CAT_ALL];
    sites.forEach((s) => {
      const c = catOf(s);
      if (cats.indexOf(c) === -1) cats.push(c);
    });

    cats.forEach((cat) => {
      const count =
        cat === CAT_ALL ? sites.length : sites.filter((s) => catOf(s) === cat).length;
      const chip = el('button', 'chip');
      chip.type = 'button';
      chip.dataset.cat = cat;
      chip.setAttribute('aria-pressed', String(cat === CAT_ALL));
      chip.appendChild(el('span', '', cat));
      chip.appendChild(el('small', '', String(count)));
      chip.addEventListener('click', () => applyFilter(cat));
      filtersEl.appendChild(chip);
    });
    chips = $$('.chip', filtersEl);
  }

  function applyFilter(cat) {
    chips.forEach((chip) => {
      chip.setAttribute('aria-pressed', String(chip.dataset.cat === cat));
    });

    let order = 0;
    cells.forEach((cell) => {
      const match = cat === CAT_ALL || cell.dataset.cat === cat;
      cell.classList.toggle('hidden', !match);
      if (!match) return;
      if (!reduceMotion) {
        cell.classList.remove('in');
        void cell.offsetWidth; /* 强制回流，让淡入重新播放 */
        cell.style.transitionDelay = Math.min(order, 8) * 45 + 'ms';
        cell.classList.add('in');
      }
      order += 1;
    });
  }

  /* 滚动进入视口时依次淡入 */
  function bindReveal() {
    if (!cells.length) return;
    if (reduceMotion || !('IntersectionObserver' in window)) {
      cells.forEach((c) => c.classList.add('in'));
      return;
    }
    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          entry.target.classList.add('in');
          io.unobserve(entry.target);
        });
      },
      { rootMargin: '0px 0px -6% 0px', threshold: 0.06 }
    );
    cells.forEach((cell, i) => {
      cell.style.transitionDelay = Math.min(i, 9) * 70 + 'ms';
      io.observe(cell);
    });
  }

  /* ------------------------------------------------------------------ *
   *  顶栏滚动态 / 随机逛逛
   * ------------------------------------------------------------------ */
  function bindChrome() {
    const topbar = $('#topbar');
    if (topbar) {
      const onScroll = () => topbar.classList.toggle('scrolled', window.scrollY > 24);
      window.addEventListener('scroll', onScroll, { passive: true });
      onScroll();
    }

    if (finePointer) document.body.classList.add('has-pointer');

    const randomBtn = $('#randomBtn');
    if (randomBtn) {
      if (!sites.length) {
        randomBtn.hidden = true;
      } else {
        randomBtn.addEventListener('click', () => {
          const pick = sites[Math.floor(Math.random() * sites.length)];
          if (pick.external) window.open(pick.href, '_blank', 'noopener');
          else window.location.href = pick.href;
        });
      }
    }
  }

  /* ------------------------------------------------------------------ *
   *  Canvas 粒子引擎
   * ------------------------------------------------------------------ */
  function initMagic() {
    const canvas = document.getElementById('magic');
    if (!canvas || !canvas.getContext) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const COLORS = [
      [125, 211, 252], /* 天蓝 */
      [167, 139, 250], /* 紫 */
      [244, 114, 182], /* 粉 */
      [251, 191, 36],  /* 金 */
      [94, 234, 212],  /* 青 */
      [129, 140, 248]  /* 靛 */
    ];
    const LINE_STROKE = '150,170,255';

    /* 预渲染发光精灵，避免每帧创建渐变 */
    const sprites = COLORS.map((rgb) => {
      const size = 64;
      const s = document.createElement('canvas');
      s.width = s.height = size;
      const c = s.getContext('2d');
      const g = c.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
      const rgbStr = rgb.join(',');
      g.addColorStop(0, 'rgba(255,255,255,0.95)');
      g.addColorStop(0.1, 'rgba(' + rgbStr + ',0.92)');
      g.addColorStop(0.28, 'rgba(' + rgbStr + ',0.38)');
      g.addColorStop(0.62, 'rgba(' + rgbStr + ',0.08)');
      g.addColorStop(1, 'rgba(' + rgbStr + ',0)');
      c.fillStyle = g;
      c.beginPath();
      c.arc(size / 2, size / 2, size / 2, 0, Math.PI * 2);
      c.fill();
      return s;
    });

    const state = {
      W: 0,
      H: 0,
      DPR: 1,
      clock: 0,
      particles: [],
      sparks: [],
      ripples: [],
      shooting: null,
      nextShoot: 1.5,
      raf: 0,
      last: 0
    };

    const pointer = { x: -9999, y: -9999, active: false };
    const spot = { x: 0, y: 0, ready: false };
    const spotlightEl = document.querySelector('.spotlight');

    const makeParticle = () => {
      const angle = Math.random() * Math.PI * 2;
      const speed = 0.05 + Math.random() * 0.2;
      const p = {
        x: Math.random() * state.W,
        y: Math.random() * state.H,
        bvx: Math.cos(angle) * speed,
        bvy: Math.sin(angle) * speed - 0.04,
        vx: 0,
        vy: 0,
        size: 0.85 + Math.random() * 1.75,
        color: Math.floor(Math.random() * COLORS.length),
        phase: Math.random() * Math.PI * 2,
        tw: 0.35 + Math.random() * 1.05,
        depth: 0.45 + Math.random() * 0.85
      };
      p.vx = p.bvx;
      p.vy = p.bvy;
      return p;
    };

    const targetCount = () => {
      const area = state.W * state.H;
      let n = Math.round(area / 14500);
      n = Math.max(46, Math.min(128, n));
      if (state.W < 640) n = Math.min(n, 64);
      return n;
    };

    const resize = () => {
      const w = window.innerWidth;
      const h = window.innerHeight;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      if (w === state.W && h === state.H && dpr === state.DPR) return;

      state.W = w;
      state.H = h;
      state.DPR = dpr;
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

      const target = targetCount();
      const list = state.particles;
      if (!list.length) {
        for (let i = 0; i < target; i += 1) list.push(makeParticle());
      } else if (list.length < target) {
        while (list.length < target) list.push(makeParticle());
      } else if (list.length > target) {
        list.length = target;
      }
      list.forEach((p) => {
        if (p.x > w + 40) p.x = Math.random() * w;
        if (p.y > h + 40) p.y = Math.random() * h;
      });
    };

    const burst = (x, y) => {
      if (reduceMotion) return;
      const count = 16 + Math.floor(Math.random() * 8);
      for (let i = 0; i < count; i += 1) {
        const angle = Math.random() * Math.PI * 2;
        const speed = 1.4 + Math.random() * 4.4;
        state.sparks.push({
          x: x,
          y: y,
          vx: Math.cos(angle) * speed,
          vy: Math.sin(angle) * speed,
          size: 0.7 + Math.random() * 1.9,
          color: Math.floor(Math.random() * COLORS.length),
          life: 1,
          decay: 0.012 + Math.random() * 0.016
        });
      }
      if (state.sparks.length > 240) state.sparks.splice(0, state.sparks.length - 240);
      state.ripples.push({ x: x, y: y, radius: 8, life: 1 });
    };

    const update = (dt) => {
      const { W, H, particles } = state;
      const R = 135;
      const R2 = R * R;

      for (let i = 0; i < particles.length; i += 1) {
        const p = particles[i];
        if (pointer.active) {
          const dx = p.x - pointer.x;
          const dy = p.y - pointer.y;
          const d2 = dx * dx + dy * dy;
          if (d2 < R2 && d2 > 1) {
            const d = Math.sqrt(d2);
            const force = (1 - d / R) * 0.75 * dt;
            p.vx += (dx / d) * force;
            p.vy += (dy / d) * force;
          }
        }
        p.vx += (p.bvx - p.vx) * 0.03 * dt;
        p.vy += (p.bvy - p.vy) * 0.03 * dt;
        p.x += p.vx * dt * p.depth;
        p.y += p.vy * dt * p.depth;
        if (p.x < -40) p.x = W + 40;
        else if (p.x > W + 40) p.x = -40;
        if (p.y < -40) p.y = H + 40;
        else if (p.y > H + 40) p.y = -40;
      }

      for (let i = state.sparks.length - 1; i >= 0; i -= 1) {
        const s = state.sparks[i];
        const drag = Math.pow(0.985, dt);
        s.vx *= drag;
        s.vy *= drag;
        s.vy += 0.018 * dt;
        s.x += s.vx * dt;
        s.y += s.vy * dt;
        s.life -= s.decay * dt;
        if (s.life <= 0) state.sparks.splice(i, 1);
      }

      for (let i = state.ripples.length - 1; i >= 0; i -= 1) {
        const r = state.ripples[i];
        r.radius += (150 - r.radius) * 0.09 * dt;
        r.life -= 0.022 * dt;
        if (r.life <= 0) state.ripples.splice(i, 1);
      }

      const sec = state.clock / 60;
      if (!state.shooting && sec > state.nextShoot) {
        state.shooting = {
          x: W * (0.25 + Math.random() * 0.65),
          y: -20 - Math.random() * H * 0.15,
          vx: -(4.2 + Math.random() * 2.6),
          vy: 2.4 + Math.random() * 1.8,
          life: 1,
          decay: 0.011 + Math.random() * 0.008
        };
        state.nextShoot = sec + 3.5 + Math.random() * 6.5;
      }
      if (state.shooting) {
        const st = state.shooting;
        st.x += st.vx * dt;
        st.y += st.vy * dt;
        st.life -= st.decay * dt;
        if (st.life <= 0 || st.x < -90 || st.y > H + 90) state.shooting = null;
      }
    };

    const draw = () => {
      const { W, H, particles } = state;
      ctx.clearRect(0, 0, W, H);
      ctx.lineCap = 'round';

      /* 1. 星尘之间的连线 */
      const LINK = 128;
      const LINK2 = LINK * LINK;
      ctx.lineWidth = 0.7;
      for (let i = 0; i < particles.length; i += 1) {
        const a = particles[i];
        for (let j = i + 1; j < particles.length; j += 1) {
          const b = particles[j];
          const dx = a.x - b.x;
          const dy = a.y - b.y;
          const d2 = dx * dx + dy * dy;
          if (d2 < LINK2) {
            const alpha = (1 - Math.sqrt(d2) / LINK) * 0.2;
            ctx.strokeStyle = 'rgba(' + LINE_STROKE + ',' + alpha.toFixed(3) + ')';
            ctx.beginPath();
            ctx.moveTo(a.x, a.y);
            ctx.lineTo(b.x, b.y);
            ctx.stroke();
          }
        }
      }

      /* 2. 指针牵引出的彩色连线 */
      if (pointer.active) {
        const PR = 190;
        const PR2 = PR * PR;
        for (let i = 0; i < particles.length; i += 1) {
          const p = particles[i];
          const dx = p.x - pointer.x;
          const dy = p.y - pointer.y;
          const d2 = dx * dx + dy * dy;
          if (d2 < PR2) {
            const c = COLORS[p.color];
            const alpha = (1 - Math.sqrt(d2) / PR) * 0.42;
            ctx.strokeStyle = 'rgba(' + c.join(',') + ',' + alpha.toFixed(3) + ')';
            ctx.beginPath();
            ctx.moveTo(pointer.x, pointer.y);
            ctx.lineTo(p.x, p.y);
            ctx.stroke();
          }
        }
      }

      /* 3. 叠加发光绘制 */
      ctx.globalCompositeOperation = 'lighter';

      for (let i = 0; i < state.ripples.length; i += 1) {
        const r = state.ripples[i];
        ctx.globalAlpha = 1;
        ctx.strokeStyle = 'rgba(170,185,255,' + (r.life * 0.34).toFixed(3) + ')';
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        ctx.arc(r.x, r.y, r.radius, 0, Math.PI * 2);
        ctx.stroke();
      }

      const sec = state.clock / 60;
      for (let i = 0; i < particles.length; i += 1) {
        const p = particles[i];
        const tw = 0.55 + 0.45 * Math.sin(sec * p.tw * 1.5 + p.phase);
        const alpha = 0.28 + tw * 0.5;
        const size = p.size * 9.5;
        ctx.globalAlpha = Math.min(1, alpha);
        ctx.drawImage(sprites[p.color], p.x - size / 2, p.y - size / 2, size, size);
      }

      for (let i = 0; i < state.sparks.length; i += 1) {
        const s = state.sparks[i];
        const life = Math.max(0, s.life);
        const size = s.size * 10 * (0.55 + life * 0.65);
        ctx.globalAlpha = Math.min(1, life * 1.15);
        ctx.drawImage(sprites[s.color], s.x - size / 2, s.y - size / 2, size, size);
      }

      if (state.shooting) {
        const st = state.shooting;
        const tail = 16;
        const tx = st.x - st.vx * tail;
        const ty = st.y - st.vy * tail;
        const grad = ctx.createLinearGradient(st.x, st.y, tx, ty);
        const a = Math.min(1, st.life * 1.3);
        grad.addColorStop(0, 'rgba(255,255,255,' + (0.9 * a).toFixed(3) + ')');
        grad.addColorStop(0.35, 'rgba(170,200,255,' + (0.45 * a).toFixed(3) + ')');
        grad.addColorStop(1, 'rgba(170,200,255,0)');
        ctx.globalAlpha = 1;
        ctx.strokeStyle = grad;
        ctx.lineWidth = 1.8;
        ctx.beginPath();
        ctx.moveTo(st.x, st.y);
        ctx.lineTo(tx, ty);
        ctx.stroke();
      }

      if (pointer.active) {
        const size = 190;
        ctx.globalAlpha = 0.55;
        ctx.drawImage(sprites[5], pointer.x - size / 2, pointer.y - size / 2, size, size);
      }

      ctx.globalAlpha = 1;
      ctx.globalCompositeOperation = 'source-over';
    };

    const frame = (now) => {
      state.raf = requestAnimationFrame(frame);
      if (document.hidden) {
        state.last = now;
        return;
      }
      let dt = (now - state.last) / 16.6667;
      state.last = now;
      if (!isFinite(dt) || dt <= 0) dt = 1;
      dt = Math.min(dt, 2.4);
      state.clock += dt;

      if (pointer.active && spotlightEl) {
        if (!spot.ready) {
          spot.x = pointer.x;
          spot.y = pointer.y;
          spot.ready = true;
        }
        const k = Math.min(1, 0.12 * dt);
        spot.x += (pointer.x - spot.x) * k;
        spot.y += (pointer.y - spot.y) * k;
        spotlightEl.style.setProperty('--sx', spot.x.toFixed(0) + 'px');
        spotlightEl.style.setProperty('--sy', spot.y.toFixed(0) + 'px');
      }

      update(dt);
      draw();
    };

    const start = () => {
      if (state.raf || reduceMotion) return;
      state.last = performance.now();
      state.raf = requestAnimationFrame(frame);
    };

    const stop = () => {
      if (state.raf) cancelAnimationFrame(state.raf);
      state.raf = 0;
    };

    resize();

    /* 降低动效偏好：只画一帧静态星空，不跑循环、不监听指针 */
    if (reduceMotion) {
      draw();
      let timer = 0;
      window.addEventListener('resize', () => {
        clearTimeout(timer);
        timer = setTimeout(() => {
          resize();
          draw();
        }, 180);
      });
      return;
    }

    window.addEventListener(
      'pointermove',
      (e) => {
        pointer.x = e.clientX;
        pointer.y = e.clientY;
        pointer.active = true;
      },
      { passive: true }
    );

    window.addEventListener(
      'pointerdown',
      (e) => {
        pointer.x = e.clientX;
        pointer.y = e.clientY;
        pointer.active = true;
        const target = e.target;
        const onControl =
          target && target.closest
            ? target.closest('a, button, input, textarea, select, label')
            : null;
        if (!onControl) burst(e.clientX, e.clientY);
      },
      { passive: true }
    );

    const releaseTouch = (e) => {
      if (e && e.pointerType === 'touch') pointer.active = false;
    };
    window.addEventListener('pointerup', releaseTouch, { passive: true });
    window.addEventListener('pointercancel', releaseTouch, { passive: true });
    document.addEventListener('mouseleave', () => {
      pointer.active = false;
    });

    let resizeTimer = 0;
    const onResize = () => {
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(resize, 160);
    };
    window.addEventListener('resize', onResize);
    window.addEventListener('orientationchange', onResize);

    document.addEventListener('visibilitychange', () => {
      if (document.hidden) stop();
      else start();
    });

    start();
  }

  /* ------------------------------------------------------------------ *
   *  启动
   * ------------------------------------------------------------------ */
  buildCards();
  buildFilters();
  bindCardSpotlight();
  bindReveal();
  bindChrome();
  initMagic();
})();
