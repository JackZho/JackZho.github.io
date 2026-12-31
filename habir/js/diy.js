$(function () {
    const fullpage = $.fn.fullpage;
    let moving = false;
    $('#dowebok').fullpage({
        navigation: true,
        navigationPosition: 'left',
        navigationColor: ['#fff'],
        onLeave: function () { moving = true; },
        afterLoad: function () { moving = false; }
    });

    // fullPage 2.x 同时处理 mousewheel、wheel 和 pointermove，
    // 容易把横向滚动、触控板回弹或鼠标移动当成翻页。
    fullpage.setAllowScrolling(false);

    function turn(delta) {
        if (moving) return;
        if (delta > 0) fullpage.moveSectionDown();
        else fullpage.moveSectionUp();
    }

    // 每次连续滚动最多翻一页，忽略同一手势末尾的惯性和反向抖动。
    let lastWheel = -Infinity;
    let distance = 0;
    let consumed = false;
    document.addEventListener('wheel', function (event) {
        if (event.ctrlKey || Math.abs(event.deltaY) <= Math.abs(event.deltaX)) return;
        const now = performance.now();
        if (now - lastWheel > 180) {
            distance = 0;
            consumed = false;
        }
        lastWheel = now;
        if (consumed || moving) return;
        const unit = event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? innerHeight : 1;
        distance += event.deltaY * unit;
        if (Math.abs(distance) >= 40) {
            consumed = true;
            turn(distance);
        }
    }, { passive: true });

    let start = null;
    document.addEventListener('touchstart', function (event) {
        start = event.touches.length === 1 && !moving ? event.touches[0] : null;
    }, { passive: true });
    document.addEventListener('touchcancel', function () { start = null; });
    document.addEventListener('touchend', function (event) {
        if (!start) return;
        const end = event.changedTouches[0];
        const dy = start.clientY - end.clientY;
        const dx = start.clientX - end.clientX;
        start = null;
        if (Math.abs(dy) >= 40 && Math.abs(dy) > Math.abs(dx)) turn(dy);
    }, { passive: true });
});
