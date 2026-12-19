(function() {
    let gridEl = document.querySelector('.pz-l-grid');
    let textEls = Array.from(document.querySelectorAll('.pz-l-text-given text'));

    function getPathStrings(selector) {
        let res = [];
        document.querySelectorAll(selector).forEach(el => {
            if (el.tagName.toLowerCase() === 'path') {
                res.push(el.getAttribute('d') || '');
            } else {
                el.querySelectorAll('path').forEach(p => res.push(p.getAttribute('d') || ''));
            }
        });
        return res;
    }

    // 1. 从 pz-l-grid 获取所有格子的精确中心坐标
    let rawX = [], rawY = [];
    if (gridEl) {
        let regCell = /[Mm]\s*([\d.-]+)[,\s]+([\d.-]+)\s*h\s*([\d.-]+)\s*v\s*([\d.-]+)/g;
        getPathStrings('.pz-l-grid').forEach(d => {
            let m;
            while ((m = regCell.exec(d)) !== null) {
                let x = parseFloat(m[1]), y = parseFloat(m[2]), w = parseFloat(m[3]), h = parseFloat(m[4]);
                if (w > 15) rawX.push(x + w / 2);
                if (h > 15) rawY.push(y + h / 2);
            }
        });
    }

    function cluster(values) {
        values.sort((a, b) => a - b);
        let res = [];
        values.forEach(v => {
            if (!res.some(existing => Math.abs(existing - v) < 5)) res.push(v);
        });
        return res.sort((a, b) => a - b);
    }

    let colCenters = cluster(rawX);
    let rowCenters = cluster(rawY);
    let size = rowCenters.length;

    function getNearest(val, arr) {
        let bestIdx = 0, minDiff = 999999;
        for (let i = 0; i < arr.length; i++) {
            let diff = Math.abs(val - arr[i]);
            if (diff < minDiff) { minDiff = diff; bestIdx = i; }
        }
        return bestIdx;
    }

    function getMidNearest(val, arr) {
        let bestIdx = 0, minDiff = 999999;
        for (let i = 0; i < arr.length - 1; i++) {
            let mid = (arr[i] + arr[i + 1]) / 2;
            let diff = Math.abs(val - mid);
            if (diff < minDiff) { minDiff = diff; bestIdx = i; }
        }
        return bestIdx;
    }

    // 2. 提取初始数字 (自动转换 A->10, B->11)
    let grid = Array.from({length: size}, () => Array(size).fill(0));
    function parseNum(txt) {
        txt = txt.trim();
        if (/^\d+$/.test(txt)) return parseInt(txt, 10);
        if (/^[A-Za-z]$/.test(txt)) return txt.toUpperCase().charCodeAt(0) - 55;
        return 0;
    }

    textEls.forEach(t => {
        let num = parseNum(t.textContent);
        if (!num) return;
        let x = parseFloat(t.getAttribute('x')), y = parseFloat(t.getAttribute('y'));
        grid[getNearest(y, rowCenters)][getNearest(x, colCenters)] = num;
    });

    // 3. 解析 3 点折线箭头，规范化为 ((big_r, big_c), (small_r, small_c))
    let inequalities = [];
    let regSign = /[Mm]\s*([\d.-]+)[,\s]+([\d.-]+)\s*[Ll]\s*([\d.-]+)[,\s]+([\d.-]+)\s*[Ll]\s*([\d.-]+)[,\s]+([\d.-]+)/g;

    getPathStrings('.pz-l-glyph-given .pz-s-sign').forEach(d => {
        let m;
        while ((m = regSign.exec(d)) !== null) {
            let x1 = parseFloat(m[1]), y1 = parseFloat(m[2]);
            let x2 = parseFloat(m[3]), y2 = parseFloat(m[4]); // 尖端
            let x3 = parseFloat(m[5]), y3 = parseFloat(m[6]);

            let mx = (x1 + x3) / 2, my = (y1 + y3) / 2;
            let dx = x2 - mx, dy = y2 - my;
            let cx = (x2 + mx) / 2, cy = (y2 + my) / 2;

            if (Math.abs(dx) > Math.abs(dy)) {
                let r = getNearest(cy, rowCenters), c = getMidNearest(cx, colCenters);
                if (dx > 0) inequalities.push(`((${r}, ${c}), (${r}, ${c + 1}))`);      // >
                else        inequalities.push(`((${r}, ${c + 1}), (${r}, ${c}))`);      // <
            } else {
                let r = getMidNearest(cy, rowCenters), c = getNearest(cx, colCenters);
                if (dy > 0) inequalities.push(`((${r}, ${c}), (${r + 1}, ${c}))`);      // v
                else        inequalities.push(`((${r + 1}, ${c}), (${r}, ${c}))`);      // ^
            }
        }
    });

    let pyCode = `size = ${size}\n` +
                 `grid = ${JSON.stringify(grid)}\n` +
                 `inequalities = [${inequalities.join(', ')}]`;

    copy(pyCode);
    console.log(`%c✔ 新版不等式提取成功！尺寸: ${size}x${size} | 共 ${inequalities.length} 条不等关系`, "color: green; font-weight: bold;");
})();