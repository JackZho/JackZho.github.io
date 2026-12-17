/* =========================================================
   给涵涵的一封信 · 交互脚本
   依赖：jQuery / GSAP / particles.js / canvas-confetti
   ========================================================= */

(function ($) {
  "use strict";

  var TOTAL_STEPS = 10;
  var current = 0;
  var animating = false;

  /* ---------------------------------------------------------
     背景粒子
     --------------------------------------------------------- */
  function initParticles() {
    if (!window.particlesJS) return;
    window.particlesJS("particles-js", {
      particles: {
        number: { value: 46, density: { enable: true, value_area: 900 } },
        color: { value: ["#ffd6e7", "#ff9ec7", "#f6d9a0", "#b78cff"] },
        shape: { type: "circle" },
        opacity: {
          value: 0.55,
          random: true,
          anim: { enable: true, speed: 0.5, opacity_min: 0.05, sync: false }
        },
        size: { value: 2.6, random: true, anim: { enable: true, speed: 1.6, size_min: 0.4, sync: false } },
        line_linked: { enable: false },
        move: {
          enable: true,
          speed: 0.7,
          direction: "none",
          random: true,
          straight: false,
          out_mode: "out",
          bounce: false
        }
      },
      interactivity: {
        detect_on: "canvas",
        events: {
          onhover: { enable: false },
          onclick: { enable: false },
          resize: true
        }
      },
      retina_detect: true
    });
  }

  /* ---------------------------------------------------------
     飘落花瓣
     --------------------------------------------------------- */
  function initPetals() {
    var glyphs = ["🌸", "🌸", "🌸", "🌺"];
    var count = window.innerWidth < 420 ? 11 : 16;
    for (var i = 0; i < count; i++) {
      var el = document.createElement("span");
      el.className = "petal";
      el.textContent = glyphs[i % glyphs.length];
      el.style.left = Math.random() * 100 + "vw";
      el.style.fontSize = (10 + Math.random() * 12) + "px";
      el.style.animationDuration = (10 + Math.random() * 10) + "s";
      el.style.animationDelay = (-Math.random() * 18) + "s";
      el.style.opacity = 0.25 + Math.random() * 0.5;
      document.body.appendChild(el);
    }
  }

  /* ---------------------------------------------------------
     点击生花
     --------------------------------------------------------- */
  var heartCount = 0;
  var lastHeart = 0;

  function spawnHeart(x, y) {
    var now = Date.now();
    if (now - lastHeart < 90 || heartCount > 14) return;
    lastHeart = now;
    heartCount++;
    var el = document.createElement("span");
    var glyphs = ["♥", "♡", "✧", "♥"];
    el.className = "tap-heart";
    el.textContent = glyphs[Math.floor(Math.random() * glyphs.length)];
    el.style.left = x + "px";
    el.style.top = y + "px";
    el.style.color = ["#ff9ec7", "#f6d9a0", "#d9b8ff"][Math.floor(Math.random() * 3)];
    document.body.appendChild(el);
    setTimeout(function () {
      if (el.parentNode) el.parentNode.removeChild(el);
      heartCount--;
    }, 1150);
  }

  /* ---------------------------------------------------------
     背景音乐：WebAudio 合成的一小段钢琴
     （无版权风险，不依赖外链音频）
     --------------------------------------------------------- */
  var Music = (function () {
    var ctx = null, master = null, delay = null, feedback = null, wet = null;
    var timer = null, nextTime = 0, step = 0;
    var playing = false;
    var BPM = 62;
    var STEP = 60 / BPM / 2; // 八分音符

    var CHORDS = [
      [220.0, 261.63, 329.63, 440.0],   // Am
      [174.61, 220.0, 261.63, 349.23],  // F
      [130.81, 196.0, 261.63, 329.63],  // C
      [196.0, 246.94, 293.66, 392.0]    // G
    ];
    var MELODY = [659.25, 523.25, 587.33, 493.88];

    function ensureCtx() {
      if (ctx) return ctx;
      var AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;

      ctx = new AC();
      master = ctx.createGain();
      master.gain.value = 0;

      var comp = ctx.createDynamicsCompressor();
      comp.threshold.value = -18;
      comp.ratio.value = 3;
      master.connect(comp);
      comp.connect(ctx.destination);

      var toneFilter = ctx.createBiquadFilter();
      toneFilter.type = "lowpass";
      toneFilter.frequency.value = 3400;
      toneFilter.connect(master);

      delay = ctx.createDelay(1.0);
      delay.delayTime.value = 0.42;
      feedback = ctx.createGain();
      feedback.gain.value = 0.28;
      wet = ctx.createGain();
      wet.gain.value = 0.2;
      delay.connect(feedback);
      feedback.connect(delay);
      delay.connect(wet);
      wet.connect(master);

      ctx._toneFilter = toneFilter;
      return ctx;
    }

    function connectOut(node, pan) {
      var target = ctx._toneFilter;
      if (ctx.createStereoPanner) {
        var p = ctx.createStereoPanner();
        p.pan.value = pan || 0;
        node.connect(p);
        p.connect(target);
        p.connect(delay);
      } else {
        node.connect(target);
        node.connect(delay);
      }
    }

    function note(freq, time, dur, vol, type, pan) {
      var o1 = ctx.createOscillator();
      o1.type = type || "sine";
      o1.frequency.setValueAtTime(freq, time);

      var o2 = ctx.createOscillator();
      o2.type = "sine";
      o2.frequency.setValueAtTime(freq * 2.004, time);

      var g = ctx.createGain();
      g.gain.setValueAtTime(0.0001, time);
      g.gain.linearRampToValueAtTime(vol, time + 0.012);
      g.gain.exponentialRampToValueAtTime(0.0001, time + dur);

      var g2 = ctx.createGain();
      g2.gain.value = 0.2;

      o1.connect(g);
      o2.connect(g2);
      g2.connect(g);
      connectOut(g, pan);

      o1.start(time);
      o2.start(time);
      o1.stop(time + dur + 0.05);
      o2.stop(time + dur + 0.05);
    }

    function pad(freq, time, dur, vol) {
      var o = ctx.createOscillator();
      o.type = "sine";
      o.frequency.setValueAtTime(freq, time);
      var g = ctx.createGain();
      g.gain.setValueAtTime(0.0001, time);
      g.gain.linearRampToValueAtTime(vol, time + 1.4);
      g.gain.linearRampToValueAtTime(vol * 0.75, time + dur * 0.7);
      g.gain.exponentialRampToValueAtTime(0.0001, time + dur);
      o.connect(g);
      g.connect(ctx._toneFilter);
      o.start(time);
      o.stop(time + dur + 0.1);
    }

    function playStep(s, time) {
      var bar = Math.floor(s / 8) % 4;
      var chord = CHORDS[bar];
      var pattern = [0, 1, 2, 3, 2, 1, 2, 3];
      var idx = pattern[s % 8];
      var freq = chord[idx];
      var pan = s % 2 === 0 ? -0.25 : 0.25;

      note(freq, time, 2.4, 0.085, "sine", pan);

      if (s % 8 === 0) {
        for (var i = 0; i < chord.length; i++) {
          pad(chord[i], time, 4.6, 0.012);
        }
      }
      if (s % 8 === 2 ) {
        note(MELODY[bar], time, 3.0, 0.045, "triangle", 0.1);
      }
      if (s % 8 === 6 && bar % 2 === 1) {
        note(MELODY[(bar + 1) % 4] * 1.0, time, 2.6, 0.03, "triangle", -0.1);
      }
    }

    function schedule() {
      if (!ctx) return;
      while (nextTime < ctx.currentTime + 0.7) {
        playStep(step, nextTime);
        step = (step + 1) % 32;
        nextTime += STEP;
      }
    }

    function start() {
      if (!ensureCtx()) return false;
      if (ctx.state === "suspended") ctx.resume();

      if (!timer) {
        nextTime = ctx.currentTime + 0.08;
        timer = setInterval(schedule, 120);
        schedule();
      }
      playing = true;
      master.gain.cancelScheduledValues(ctx.currentTime);
      master.gain.setTargetAtTime(0.7, ctx.currentTime, 0.7);
      $("#musicBtn").addClass("playing").attr("aria-pressed", "true");
      return true;
    }

    function stop() {
      if (!ctx) return;
      playing = false;
      master.gain.cancelScheduledValues(ctx.currentTime);
      master.gain.setTargetAtTime(0.0, ctx.currentTime, 0.25);
      clearInterval(timer);
      timer = null;
      $("#musicBtn").removeClass("playing").attr("aria-pressed", "false");
    }

    function toggle() {
      if (playing) stop();
      else start();
    }

    return {
      start: start,
      stop: stop,
      toggle: toggle,
      isPlaying: function () { return playing; }
    };
  })();

  /* ---------------------------------------------------------
     礼花 / 花瓣雨
     --------------------------------------------------------- */
  var shapeCache = null;

  function getShapes() {
    if (shapeCache) return shapeCache;
    if (!window.confetti || !window.confetti.shapeFromText) {
      shapeCache = ["circle", "square"];
      return shapeCache;
    }
    try {
      shapeCache = [
        window.confetti.shapeFromText({ text: "🌸", scalar: 2.4 }),
        window.confetti.shapeFromText({ text: "💗", scalar: 2.2 }),
        window.confetti.shapeFromText({ text: "✨", scalar: 2.2 })
      ];
    } catch (e) {
      shapeCache = ["circle", "square"];
    }
    return shapeCache;
  }

  function burst(opts) {
    if (!window.confetti) return;
    var o = $.extend({
      particleCount: 30,
      spread: 75,
      startVelocity: 26,
      gravity: 0.75,
      decay: 0.92,
      scalar: 0.95,
      ticks: 220,
      origin: { x: 0.5, y: 0.7 },
      colors: ["#ff9ec7", "#ffd6e7", "#f6d9a0", "#c9a7ff"],
      shapes: getShapes(),
      disableForReducedMotion: true
    }, opts || {});
    window.confetti(o);
  }

  function petalRain(duration) {
    if (!window.confetti) return;
    var end = Date.now() + (duration || 3200);
    (function frame() {
      window.confetti({
        particleCount: 2,
        angle: 270,
        spread: 120,
        startVelocity: 8,
        gravity: 0.5,
        drift: (Math.random() - 0.5) * 0.8,
        ticks: 260,
        origin: { x: Math.random(), y: -0.08 },
        colors: ["#ff9ec7", "#ffd6e7", "#f6d9a0", "#c9a7ff"],
        shapes: getShapes(),
        scalar: 1.05,
        disableForReducedMotion: true
      });
      if (Date.now() < end) requestAnimationFrame(frame);
    })();
  }

  function celebrate() {
    petalRain(5200);
    burst({ particleCount: 70, spread: 100, origin: { x: 0.5, y: 0.62 }, startVelocity: 38 });
    setTimeout(function () {
      burst({ particleCount: 45, spread: 80, origin: { x: 0.2, y: 0.7 }, startVelocity: 30 });
      burst({ particleCount: 45, spread: 80, origin: { x: 0.8, y: 0.7 }, startVelocity: 30 });
    }, 420);
  }

  /* ---------------------------------------------------------
     场景切换
     --------------------------------------------------------- */
  function pad(n) {
    return (n < 10 ? "0" : "") + n;
  }

  function updateHUD(n) {
    var step = Math.min(n, TOTAL_STEPS);
    $("#progressBar").css("width", (step / TOTAL_STEPS) * 100 + "%");
    $("#sceneIndex").text(pad(step) + " / " + TOTAL_STEPS);
  }

  // 当前场景还有内容没露出来时，显示右下角的小箭头
  function updateCue() {
    var el = $(".scene.active")[0];
    if (!el) {
      $("#scrollCue").removeClass("show");
      return;
    }
    var remain = el.scrollHeight - el.scrollTop - el.clientHeight;
    $("#scrollCue").toggleClass("show", remain > 40);
  }

  function animateScene($scene) {
    if (!window.gsap) return;
    var $items = $scene.find(".letter > *, .scene-inner > .eyebrow, .scene-inner > .h2, .scene-inner > .ask-q, .scene-inner > .ask-big, .scene-inner > .ask-buttons");
    if ($items.length) {
      gsap.fromTo($items,
        { y: 22, autoAlpha: 0 },
        { y: 0, autoAlpha: 1, duration: 0.85, stagger: 0.06, delay: 0.08, ease: "power3.out", overwrite: true }
      );
    }
    var $letter = $scene.find(".letter");
    if ($letter.length) {
      gsap.fromTo($letter,
        { y: 26, autoAlpha: 0, scale: 0.98 },
        { y: 0, autoAlpha: 1, scale: 1, duration: 0.95, ease: "power3.out", overwrite: true }
      );
    }
    var $huge = $scene.find(".huge, .final-title, .ask-big");
    if ($huge.length) {
      gsap.fromTo($huge,
        { scale: 0.9, autoAlpha: 0 },
        { scale: 1, autoAlpha: 1, duration: 1.1, ease: "elastic.out(1, 0.75)", delay: 0.14, overwrite: true }
      );
    }
  }

  function goTo(n, opts) {
    n = Math.max(0, Math.min(11, n));
    if (n === current || animating) return;

    var $cur = $('.scene[data-scene="' + current + '"]');
    var $next = $('.scene[data-scene="' + n + '"]');
    if (!$next.length) return;

    animating = true;
    $cur.removeClass("active");
    $next.addClass("active");
    $next.scrollTop(0);
    $("#scrollCue").removeClass("show");
    current = n;
    updateHUD(n);
    animateScene($next);
    onEnter(n);

    setTimeout(function () { animating = false; }, 720);
    setTimeout(updateCue, 500);

    if (n === 11) {
      setTimeout(celebrate, 380);
    }
  }

  function nextScene() {
    if (current === 0) return;
    goTo(current + 1);
  }

  function prevScene() {
    if (current <= 1) return;
    goTo(current - 1);
  }

  /* ---------------------------------------------------------
     各场景的一次性/状态逻辑
     --------------------------------------------------------- */
  var typed = false;

  function typeIntro() {
    if (typed) return;
    typed = true;
    var text = "昨天晚上，我实在是太傻了。";
    var $el = $("#typeLine");
    var i = 0;
    (function tick() {
      $el.text(text.slice(0, ++i));
      if (i < text.length) {
        setTimeout(tick, 88);
      }
    })();
  }

  function onEnter(n) {
    if (n === 1) typeIntro();
    if (n === 5) {
      setTimeout(function () {
        $("#roomHint").addClass("pulse-hint");
      }, 500);
    }
  }

  /* ---------------------------------------------------------
     初始化交互
     --------------------------------------------------------- */
  function bindEvents() {

    // 打开信
    $("#openLetter").on("click", function (e) {
      e.stopPropagation();
      Music.start();
      burst({ particleCount: 46, spread: 90, origin: { x: 0.5, y: 0.62 }, startVelocity: 30 });
      goTo(1);
    });

    // 音乐开关
    $("#musicBtn").on("click", function (e) {
      e.stopPropagation();
      Music.toggle();
    });

    // 下一幕
    $(document).on("click", "[data-next]", function (e) {
      e.stopPropagation();
      if ($(this).hasClass("is-hidden")) return;
      nextScene();
    });

    // 戳梗图
    $(document).on("click", "#meme", function (e) {
      e.stopPropagation();
      var $m = $(this);
      $m.removeClass("shake");
      void this.offsetWidth;
      $m.addClass("shake");
      var html = '<span class="float-plus">后悔 +1</span>';
      var x = e.clientX || window.innerWidth / 2;
      var y = e.clientY || window.innerHeight / 2;
      var $plus = $(html).css({ left: x + "px", top: (y - 10) + "px" });
      $("body").append($plus);
      setTimeout(function () { $plus.remove(); }, 1250);
    });

    $(document).on("keydown", "#meme", function (e) {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        $(this).trigger("click");
      }
    });

    // 撤回删除好友
    $("#undoBtn").on("click", function (e) {
      e.stopPropagation();
      var $btn = $(this);
      if ($btn.hasClass("done")) return;

      $btn.addClass("done").text("已撤回 · 就当没发生过");
      $("#chatBubble").addClass("done").text("「涵涵」已回到你的列表里 ♡");
      $("#afterUndo").addClass("show");
      burst({ particleCount: 22, spread: 55, origin: { x: 0.5, y: 0.6 }, startVelocity: 20, scalar: 0.8 });
    });

    // 点亮空房间
    $("#room").on("click", function () {
      var $room = $(this);
      if ($room.hasClass("lit")) return;
      $room.addClass("lit");
      $("#roomHint").text("灯亮了，可屋子还是空的。");
      $("#roomAfter").addClass("lit");
      $("#roomNext").removeClass("is-hidden");
      setTimeout(updateCue, 120);
      if (window.gsap) {
        gsap.fromTo($("#room"), { scale: 0.97 }, { scale: 1, duration: 1, ease: "power2.out" });
      }
    });

    $("#room").on("keydown", function (e) {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        $(this).trigger("click");
      }
    });

    // 门口的花
    $("#flower").on("click", function (e) {
      e.stopPropagation();
      var $f = $(this);
      if ($f.hasClass("given")) return;
      $f.addClass("given");
      $("#flowerHint").text("花放好啦。我等你，不着急。");
      burst({ particleCount: 20, spread: 50, origin: { x: 0.32, y: 0.55 }, startVelocity: 18, scalar: 0.7 });
    });

    $("#flower").on("keydown", function (e) {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        $(this).trigger("click");
      }
    });

    // 开大
    $("#ultBtn").on("click", function (e) {
      e.stopPropagation();
      var $btn = $(this);
      if ($btn.hasClass("done")) return;

      $btn.addClass("done").text("大招已开 · 不再后退");
      $("#gameCard").addClass("ult");
      $(".scene-game").addClass("ult-shake");
      $('<div class="flash-layer"></div>').appendTo("body").on("animationend", function () { $(this).remove(); });
      setTimeout(function () { $(".scene-game").removeClass("ult-shake"); }, 620);

      var start = null;
      (function count(ts) {
        if (!start) start = ts;
        var p = Math.min((ts - start) / 900, 1);
        $("#courageNum").text(Math.round(100 * (1 - Math.pow(1 - p, 3))));
        if (p < 1) requestAnimationFrame(count);
      })(performance.now());

      $("#afterUlt").addClass("show");
      $("#ultNext").removeClass("is-hidden");
      setTimeout(updateCue, 120);
      burst({ particleCount: 36, spread: 80, origin: { x: 0.5, y: 0.68 }, startVelocity: 32, colors: ["#ffd89b", "#ff9ec7", "#c48cff", "#fff2d8"] });
    });

    // “我还生气” 哄人循环
    var soothe = [
      "那我再哄哄你，好不好？",
      "给你买奶茶，双份珍珠。",
      "抱一下，就一下。",
      "我错了，真的错了。",
      "别气啦，气坏了眼睛我会心疼的。"
    ];
    var angryCount = 0;

    $("#angryBtn").on("click", function (e) {
      e.stopPropagation();
      var msg = soothe[angryCount % soothe.length];
      angryCount++;

      var $t = $("#toast");
      $t.removeClass("show").text(msg);
      void $t[0].offsetWidth;
      $t.addClass("show");

      var shrink = Math.max(0.62, 1 - angryCount * 0.09);
      var grow = Math.min(1.26, 1 + angryCount * 0.07);
      $(this).css("transform", "scale(" + shrink + ")");
      $("#yesBtn").css("transform", "scale(" + grow + ")");

      if (angryCount >= 4) {
        $(this).text("……好啦，不气了");
      }
    });

    // 我愿意
    $("#yesBtn").on("click", function (e) {
      e.stopPropagation();
      $("#toast").removeClass("show");
      goTo(11);
    });

    // 猫猫
    $("#cat").on("click", function (e) {
      e.stopPropagation();
      var $cat = $(this);
      $cat.removeClass("pop");
      void this.offsetWidth;
      $cat.addClass("pop");
      for (var i = 0; i < 7; i++) {
        (function (k) {
          setTimeout(function () {
            var r = $cat[0].getBoundingClientRect();
            spawnHeart(r.left + r.width / 2 + (Math.random() - 0.5) * 110, r.top + 20 + Math.random() * 40);
          }, k * 90);
        })(i);
      }
    });

    $("#cat").on("keydown", function (e) {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        $(this).trigger("click");
      }
    });

    // 再看一遍
    $("#replayBtn").on("click", function () {
      location.reload();
    });

    // 点击生花（按钮、房间、梗图等交互元素上不撒）
    document.addEventListener("pointerdown", function (e) {
      if (e.target.closest("button, .room, .meme, .flower, #cat")) return;
      spawnHeart(e.clientX, e.clientY);
    }, { passive: true });

    // 上滑 / 下滑切换
    var touchStartY = 0;
    var touchX = 0;
    var tracking = false;

    document.addEventListener("touchstart", function (e) {
      if (e.touches.length !== 1) return;
      touchStartY = e.touches[0].clientY;
      touchX = e.touches[0].clientX;
      tracking = true;
    }, { passive: true });

    document.addEventListener("touchend", function (e) {
      if (!tracking) return;
      tracking = false;
      var t = e.changedTouches[0];
      var dy = t.clientY - touchStartY;
      var dx = t.clientX - touchX;
      if (Math.abs(dy) < 70 || Math.abs(dx) > Math.abs(dy) * 1.4) return;
      if (current === 0) return;

      // 页面内容可以滚动时，先把内容滚完再翻页
      var el = document.querySelector(".scene.active");
      if (!el) return;
      var atTop = el.scrollTop <= 0;
      var atBottom = el.scrollTop + el.clientHeight >= el.scrollHeight - 2;
      if (dy < 0) {
        if (atBottom) nextScene();
      } else if (atTop) {
        prevScene();
      }
    }, { passive: true });

    // 键盘（桌面调试）
    $(document).on("keydown", function (e) {
      if ($(e.target).is("button, [role='button'], input, textarea, select, a")) return;
      if (e.key === "ArrowDown" || e.key === "ArrowRight" || e.key === " " || e.key === "Enter") {
        if (current === 0) return;
        e.preventDefault();
        nextScene();
      } else if (e.key === "ArrowUp" || e.key === "ArrowLeft") {
        e.preventDefault();
        prevScene();
      }
    });

    // 很长的场景给一个向下的小箭头
    $(".scene").on("scroll", updateCue);

    $("#scrollCue").on("click", function (e) {
      e.stopPropagation();
      var el = $(".scene.active")[0];
      if (!el) return;
      el.scrollTo({ top: el.scrollTop + el.clientHeight * 0.75, behavior: "smooth" });
    });

    $(window).on("resize orientationchange", function () {
      setTimeout(updateCue, 300);
    });

    // 页面切走时暂停声音，回来时恢复
    var musicWasOn = false;
    document.addEventListener("visibilitychange", function () {
      if (document.hidden) {
        musicWasOn = Music.isPlaying();
        if (musicWasOn) Music.stop();
      } else if (musicWasOn) {
        Music.start();
        musicWasOn = false;
      }
    });
  }

  /* ---------------------------------------------------------
     启动
     --------------------------------------------------------- */
  $(function () {
    initParticles();
    initPetals();
    bindEvents();
    updateHUD(0);
    setTimeout(updateCue, 600);

    // 未开启时给一点视觉提示
    setTimeout(function () {
      if (!Music.isPlaying()) {
        $("#musicBtn").css("border-color", "rgba(246,217,160,.6)");
      }
    }, 2600);

    // 兜底：如果入场动画库失效，场景依然可见
    if (!window.gsap) {
      $(".scene").css({ transition: "opacity .5s ease" });
    }

    // 字体加载完毕后重新判断是否需要滚动提示
    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(function () {
        setTimeout(updateCue, 250);
      });
    }
  });

})(jQuery);
